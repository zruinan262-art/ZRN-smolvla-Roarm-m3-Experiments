"""002.4 离线高频反馈评估。设备时钟经锚点变换，每轴样本号和成功位共同构成新鲜证据。"""
from m2 import *
from protocol import Clock, CFG
from collections import Counter, defaultdict
from math import isfinite, ceil
import random

TRANSPORTS=("USB_SERIAL","HTTP_QUERY_WS_REPLY","WS_PASSIVE")
# 时延是有意选择的测试输入，不是硬件承诺。第二个场景来自早前单次观察的量级。
PARAMS={"USB_SERIAL":dict(packet_bytes=324,bits_per_byte=10,baud=115200,request_ms=4.,jitter_ms=1.2),
        "HTTP_QUERY_WS_REPLY":dict(queue_ms=24.,base_rtt_ms=451.,jitter_ms=6.),
        "WS_PASSIVE":dict(interval_ms=1000.,delivery_ms=8.,jitter_ms=1.8)}


def stats(values):
    if not values:
        return None
    x=sorted(values)
    def pick(p):
        f=(len(x)-1)*p
        i=int(f)
        return round(x[i]+(x[min(i+1,len(x)-1)]-x[i])*(f-i),5)
    return dict(n=len(values),p50=pick(.5),p95=pick(.95),p99=pick(.99),maximum=pick(1.))


def evaluate_feedback(rows, anchors, fps, slots):
    """rows 按到达顺序，所有 *_ns 的时基在协议中定义。不以相同角度判断缓存重放。"""
    check(fps in (10,20) and type(slots) is int and slots>=2,"RATE")
    sync=Clock.fit(anchors)
    period=NS//fps
    fresh=[]; unique=set(); arrivals=set(); rejected=Counter(); q=defaultdict(list)
    issues=[]; last_seq=-1; last_axis=[-1]*6; last_stamp=[-1]*6; last_rx=-1
    for r in rows:
        seq=r["sequence"]
        check(type(seq) is int and 0<=seq<slots,"INVALID_SEQUENCE")
        arrivals.add(seq)
        rx=r["host_rx_ns"]
        reason=None
        if seq in unique:
            reason="DUPLICATE"
        elif seq<=last_seq or rx<=last_rx:
            reason="OUT_OF_ORDER"
        unique.add(seq)
        last_seq=max(last_seq,seq)
        last_rx=max(last_rx,rx)
        if not reason:
            if r.get("alarm") is not False:
                reason="ALARM_OR_UNKNOWN"
            elif r.get("msg") not in ("sample","mock_sample"):
                reason="NO_READ_PROOF"
            elif not all(isinstance(r.get(k),list) and len(r[k])==6 for k in
                         ["axis_ok","axis_seq","axis_ns","state_rad"]):
                reason="NO_AXIS_PROOF"
            elif not all(v is True for v in r["axis_ok"]):
                reason="AXIS_FAILED"
            elif not all(type(x) in (int,float) and isfinite(x) for x in r["state_rad"]):
                reason="INVALID_VALUE"
            elif any(type(x) is not int or x<=old for k,last in (("axis_seq",last_axis),("axis_ns",last_stamp))
                     for x,old in zip(r[k],last)):
                reason="STALE_AXIS"
            else:
                ts=[sync.map(x) for x in r["axis_ns"]]
                earliest,latest=min(ts),max(ts)
                dec=r["decision_ns"]
                skew=max(abs(earliest-r["camera_host_ns"]),abs(latest-r["camera_host_ns"]))
                q["source_to_rx_ms"].append((rx-earliest)/MS)
                q["oldest_axis_age_ms"].append((dec-earliest)/MS)
                q["inter_axis_ms"].append((latest-earliest)/MS)
                q["camera_state_skew_ms"].append(skew/MS)
                if r.get("request_ns") is not None:
                    q["request_to_feedback_ms"].append((rx-r["request_ns"])/MS)
                if r.get("queued_ns") is not None:
                    q["queue_only_ms"].append((r["queued_ns"]-r["request_ns"])/MS)
                if latest+sync.bound_ns>rx or rx>dec or r["camera_host_ns"]>dec:
                    reason="NON_CAUSAL"
                elif dec-earliest+sync.bound_ns>CFG["max_age_fraction"]*period:
                    reason="STALE_PACKET"
                elif skew+sync.bound_ns+r["camera_bound_ns"]>CFG["max_pair_skew_fraction"]*period:
                    reason="SYNC_SKEW"
                elif (dec-r["camera_host_ns"]+r["camera_bound_ns"]>CFG["max_age_fraction"]*period):
                    reason="STALE_IMAGE"
                else:
                    last_stamp=r["axis_ns"]
                    last_axis=r["axis_seq"]
                    fresh.append((seq,earliest,rx))
        if reason:
            rejected[reason]+=1
            if len(issues)<10:
                issues.append([seq,reason])
    for a,b in zip(fresh,fresh[1:]):
        q["source_jitter_ms"].append(abs((b[1]-a[1])-period)/MS)
        q["rx_jitter_ms"].append(abs((b[2]-a[2])-period)/MS)
    count=len(fresh)
    duration=slots/fps
    lost=slots-len(arrivals)
    return dict(requested_hz=fps,duration_s=duration,nominal_slots=slots,received=len(rows),
          message_hz=round(len(rows)/duration,5),fresh_frames=count,fresh_hz=round(count/duration,5),
          per_axis_proof_required=True,slots_without_packet=lost,gap_fraction=round(lost/slots,6),
          fresh_fraction=round(count/slots,6),rejected=dict(rejected),examples=issues,clock=sync.summary(),
          timing={k:stats(x) for k,x in q.items()},uniform_usable=count==slots and not rejected
            and max(q["source_jitter_ms"],default=0)<=CFG["grid_tolerance_fraction"]*period/MS,
          real_robot_verified=False)


def simulate(mode,fps,faults=False):
    """注入时延、乱序、丢帧和缓存。单调序号与六轴独立时刻必须同时前进。"""
    rng=random.Random(20261217+fps)
    period=NS//fps
    slots=30*fps
    def device(t):
        return round(t*1.000013)+8*NS
    anchors=[[device(i*NS),i*NS-250000,i*NS+250000] for i in (1,17,35)]
    profile=PARAMS[mode]
    rows=[]
    for i in range(slots):
        if mode=="WS_PASSIVE" and i%fps:
            continue
        if faults and i in (18,51,222):
            continue
        dec=3*NS+i*period
        jitter=round(rng.uniform(-1,1)*profile["jitter_ms"]*MS)
        # 每次测量均给出独立生成的轴采样时刻，WS 默认缺逐轴成功证明。
        rx=dec-2*MS
        request=queue=None
        if mode=="USB_SERIAL":
            serialization=round(profile["packet_bytes"]*profile["bits_per_byte"]*NS/profile["baud"])
            measured=rx-serialization-4*MS+jitter
            request=measured-4*MS
        elif mode=="HTTP_QUERY_WS_REPLY":
            request=rx-451*MS+jitter
            queue=request+round(rng.uniform(20,32)*MS)
            measured=request+26*MS
        else:
            measured=rx-8*MS+jitter
        data=dict(kind=K,msg="mock_sample",sequence=i,axis_seq=[i]*6,axis_ok=[True]*6,
                  axis_ns=[device(measured+k*500000) for k in range(6)],state_rad=[.1,.2,1.71,.12,.08,.52],
                  request_ns=request,queued_ns=queue,host_rx_ns=rx,decision_ns=dec,alarm=False,
                  camera_host_ns=dec-18*MS,camera_bound_ns=250000)
        if mode=="WS_PASSIVE":
            data.update(msg="untagged_cache",axis_ok=None,axis_seq=None,axis_ns=None)
        if faults:
            if i==10:
                data["axis_ok"][4]=False
            if i==16:
                for key in ("axis_seq","axis_ns"):
                    data[key][5]=rows[-1][key][5]
            if i==31:
                data["axis_ns"]=[t-20*MS for t in data["axis_ns"]]
            if i==49:
                data["camera_host_ns"]=dec-2*MS
            if i==65:
                data["host_rx_ns"]+=3*MS
            if i==82:
                data["alarm"]=True
            if i==129:
                data["host_rx_ns"]+=period+MS
            if i==150:
                data["msg"]="queue_response"
            if i==162:
                data["axis_ns"]=None
            if i==205:
                data["axis_ns"]=[x-6*MS for x in data["axis_ns"]]
                data["host_rx_ns"]-=MS
        rows.append(data)
        if faults and i==7:
            rows.append(dict(data,host_rx_ns=rx+300000))
    rows.sort(key=lambda x:x["host_rx_ns"])
    return rows,anchors,slots


def main():
    results={}
    for fps in (20,10):
        for plan in (*TRANSPORTS,"USB_FAULTS"):
            mode=TRANSPORTS[0] if plan=="USB_FAULTS" else plan
            data,anchors,n=simulate(mode,fps,plan=="USB_FAULTS")
            item=evaluate_feedback(data,anchors,fps,n)
            # 缺预定观测的格子不是实测网络丢包。只有人为删包的场景才拥有真实的删包计数。
            item.update(simulated_dropped_packets=3 if plan=="USB_FAULTS" else 0,
                        simulated_duplicate_packets=int(plan=="USB_FAULTS"),scheduling=plan)
            results[f"{plan}-{fps}"]=item
            if plan=="USB_SERIAL":
                check(item["uniform_usable"] and item["fresh_hz"]==fps,"USB_MODEL")
            elif plan=="WS_PASSIVE":
                check(item["message_hz"]==1 and item["fresh_hz"]==0,"CACHE")
            elif plan=="USB_FAULTS":
                check(item["slots_without_packet"]==3 and {"STALE_AXIS","DUPLICATE","OUT_OF_ORDER","AXIS_FAILED",
                      "NON_CAUSAL","NO_AXIS_PROOF","NO_READ_PROOF"}.issubset(item["rejected"]),"FAULTS")
            else:
                check(item["fresh_frames"]==0 and item["rejected"]["STALE_PACKET"]==n,"DELAY")
            print(plan,fps,item["fresh_hz"],item["rejected"],flush=True)
    fresh(OUT/"sampling.json",dict(id=ID+".4",**FLAGS,parameters=PARAMS,results=results,
          note="模拟到达场景。HTTP 的采样相位、USB 包长与延迟、WS 年龄均为测试输入，未验证任何实机链路。",
          bounds=dict(age_fraction=CFG["max_age_fraction"],pair_fraction=CFG["max_pair_skew_fraction"],
              clock_ms=CFG["max_clock_uncertainty_ms"],grid_tolerance=CFG["grid_tolerance_fraction"])))


if __name__=="__main__":
    main()
