"""合并手机主动导出的按键记录。只读本地文件，绝不发送按键。"""
import argparse
from bisect import bisect_left
import json
from pathlib import Path
import re

LABELS = set(('B L|B R|S D|S U|E D|E U|W+ DG|W- UG|R+ DG|R- UG|G+ DG|G- UG|'
              'X +|X -|Y +|Y -|Z +|Z -|T +|T -|R +|R -|G +|G -|INIT|Torque OFF|'
              'Torque ON|DEFA OFF|DEFA ON|LED OFF|LED ON|HORIZONTAL DRAG|VERTICAL DRAG|'
              'SEND|INPUT|MOVING CTRL|SET WIFI|PLANE|SLIDER|OTHER').split('|'))


def index(rows, stamp):
    times = [stamp(r) for r in rows]
    if any(type(t) is not int or t<0 for t in times) or any(b<=a for a,b in zip(times,times[1:])):
        raise ValueError('clock discontinuity')
    def nearest(ns, bound_ms):
        i=bisect_left(times,ns)
        idx=min(range(max(0,i-1),min(i+1,len(times))),key=lambda j:abs(times[j]-ns),default=None)
        if idx is None or abs(times[idx]-ns)>bound_ms*1e6:
            return None,None
        return rows[idx],round((times[idx]-ns)/1e6,3)
    return nearest


def count_presses(events,short_ms=500):
    """每一对按下和抬起计一次。请求、取消和残缺记录都不能充当短按。"""
    if type(short_ms) is not int or short_ms<=0:
        raise ValueError('positive short threshold required')
    pending, counts, presses, incomplete = {}, {}, [], []
    for ix,e in enumerate(events):
        key,kind=e['label'],e['kind']
        if kind=='request' or key in ('OTHER','PLANE','SLIDER'):
            continue
        token=(key,e.get('press'))
        if kind=='down':
            pending.setdefault(token,[]).append(ix)
            continue
        stack=pending.get(token,[])
        if len(stack)!=1:
            incomplete.extend([*stack,ix])
            pending.pop(token,None)
            continue
        start=pending.pop(token)[0]
        if kind=='cancel':
            incomplete.extend([start,ix])
            continue
        duration=e['phone_ms']-events[start]['phone_ms']
        short=duration<=short_ms
        c=counts.setdefault(key,dict(total=0,short=0,long=0))
        c['total']+=1
        c['short' if short else 'long']+=1
        presses.append(dict(key=key,start_event=start,end_event=ix,
                            duration_ms=duration,short=short))
    for stack in pending.values():
        incomplete.extend(stack)
    return dict(short_max_ms=short_ms,by_button=counts,presses=presses,
                excluded_event_indexes=sorted(incomplete))


def anchor_states(frames,states):
    """只按同一主机接收钟配图，避开 WSL 日历时钟回拨。无有效图像时保留空缺。"""
    if not frames or not states:
        return []
    by_rx=index(frames,lambda r:r['host_rx_ns'])
    associations=[]
    for row in states:
        frame,dt=by_rx(row['received_monotonic_ns'],50)
        if frame is not None:
            associations.append(dict(received_monotonic_ns=row['received_monotonic_ns'],
                                      camera_ns=frame['camera']['wall_ns'],
                                      sample_sequence=frame['camera']['sample_sequence'],
                                      camera_minus_state_rx_ms=dt))
    return associations


def merge(log,frames,states,offset_ms,short_ms=500):
    if (log.get('schema')!='M3S-PHONE-001/v1' or log['page'] not in ('/','/horiDrag','/vertDrag')
            or type(log['start_ms']) is not int or type(log['end_ms']) is not int
            or log['end_ms']<log['start_ms']):
        raise ValueError('unknown phone log')
    # 安卓、Windows 相机与 WSL 到达时间的时钟不同，只给近似关联和时差。
    frame_at=index(frames,lambda r:r['camera']['wall_ns'])
    # 同一帧附近可能收到多条状态，只选接收相差最小的那条，原始记录保留。
    anchors=anchor_states(frames,states)
    by_stamp={}
    for a in anchors:
        k=a['camera_ns']
        if k not in by_stamp or abs(a['camera_minus_state_rx_ms'])<abs(by_stamp[k]['camera_minus_state_rx_ms']):
            by_stamp[k]=a
    state_at=index(list(by_stamp.values()),lambda r:r['camera_ns'])
    result = []
    previous = log['start_ms']
    for e in log['events']:
        ms,what,code=e['ms'],e['what'],e['code']
        valid=(what in ('down','up','cancel') and code in LABELS or
               what=='request' and re.fullmatch(r'T-?[0-9]{1,5}|UNKNOWN',code))
        press=e.get('press')
        if press is not None and (type(press) is not int or press<=0):
            raise ValueError('unknown press identifier')
        if not valid or type(ms) is not int or not previous<=ms<=log['end_ms']:
            raise ValueError('unexpected phone event or timing')
        previous=ms
        ns=(ms+offset_ms)*1_000_000
        frame,im_delta=frame_at(ns,100)
        state,s_delta=state_at(ns,550)
        result.append(dict(phone_ms=ms,kind=what,label=code,press=press,
                           sample_sequence=frame['camera']['sample_sequence'] if frame else None,
                           frame_delta_ms=im_delta,state_rx_ns=state['received_monotonic_ns'] if state else None,
                           state_delta_ms=s_delta))
    return dict(page=log['page'],wall_clock_correction_ms=offset_ms,events=result,
                touches=count_presses(result,short_ms),
                state_clock='NEAREST_CAMERA_WALL_VIA_HOST_MONOTONIC',
                states_without_anchor=len(states)-len(anchors),
                precision='APPROXIMATE_WALL_CLOCK_ONLY',unmatched_frames=sum(
                    r['sample_sequence'] is None for r in result),
                command_execution_verified=False,action_adapter='LOCKED',actuator_commands=0)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('session',type=Path)
    ap.add_argument('phone_json',type=Path)
    ap.add_argument('--offset-ms',type=int,default=0,help='电脑时间减手机时间，毫秒')
    ap.add_argument('--short-ms',type=int,default=500,help='按下到松开不超过该毫秒数算短按')
    args=ap.parse_args()
    s=args.session
    if json.loads((s/'session.json').read_text())['kind']!='PHONE_OBSERVATION':
        raise ValueError('select a phone observation session')
    if not json.loads((s/'summary.json').read_text())['sta_matched']:
        raise ValueError('no verified feedback source')
    def lines(name):
        return [json.loads(row) for row in (s/name).read_text().splitlines()]
    phone=json.loads(args.phone_json.read_text())
    data=merge(phone,lines('frames.jsonl'),lines('states.jsonl'),args.offset_ms,args.short_ms)
    output=s/f"buttons-{phone['start_ms']}-{args.offset_ms}-{args.short_ms}.json"
    with output.open('x') as f:
        json.dump(data,f,indent=2,allow_nan=False)
    print(output,len(data['events']),data['unmatched_frames'])
    print(json.dumps(data['touches']['by_button'],ensure_ascii=False))


if __name__=='__main__':
    main()
