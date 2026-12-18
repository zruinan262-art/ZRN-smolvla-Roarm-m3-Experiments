"""校验意外中断的只读记录。只读原始文件，写缺失的索引和摘要，不重连硬件。"""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
from m3s.phone_timeline import anchor_states


def load_rows(file):
    rows=[]
    with file.open('rb') as stream:
        for line in stream:
            if not line.endswith(b'\n'):
                raise ValueError('incomplete line')
            rows.append(json.loads(line))
    return rows


def recover(folder,*,ready):
    meta=json.loads((folder/'session.json').read_text())
    if (meta['kind']!='PHONE_OBSERVATION' or meta['action_adapter']!='LOCKED'
            or meta['actuator_commands']!=0 or meta['diagnostic_budget']!=0
            or (folder/'summary.json').exists() or (folder/'matches.json').exists()):
        raise ValueError('requires interrupted, zero-budget observation')
    frames,states,replies=[load_rows(folder/f'{s}.jsonl') for s in ['frames','states','web-replies']]
    prev=None
    gaps=0
    with (folder/'frames.mjpg').open('rb') as video:
        for f in frames:
            seq=f['camera']['sample_sequence']
            missed=0 if prev is None else seq-prev-1
            if (missed<0 or missed!=f['skipped_before'] or video.tell()!=f['offset']
                    or hashlib.sha256(video.read(f['length'])).hexdigest()!=f['sha256']):
                raise ValueError('frame index mismatch')
            prev=seq
            gaps+=missed
        if video.read(1):
            raise ValueError('extra bytes after last JPEG')
    anchors=anchor_states(frames,states) if ready else []
    matches=[dict(state_ns=a['received_monotonic_ns'],sample_sequence=a['sample_sequence'],
                  state_minus_frame_rx_ns=-a['camera_minus_state_rx_ms']*1_000_000) for a in anchors]
    # 匹配表保留整数纳秒，避免由于展示毫秒舍入丢精度。
    rx={f['camera']['sample_sequence']:f['host_rx_ns'] for f in frames}
    for pair in matches:
        pair['state_minus_frame_rx_ns']=pair['state_ns']-rx[pair['sample_sequence']]
    dt=[(s2['received_monotonic_ns']-s1['received_monotonic_ns'])/1e6 for s1,s2 in zip(states,states[1:])]
    if any(t<=0 for t in dt):
        raise ValueError('nonmonotonic feedback')
    info=dict(reason='INTERRUPTED_PROCESS_EXIT_143',recovered_from_recorded_files=True,
              sta_matched=ready,sta_evidence='PASSIVE_FEEDBACK_READY' if ready else None,
              frames=len(frames),camera_sample_gaps=gaps,checked_all_individual_hashes=True,
              first_camera_ns=frames[0]['camera']['wall_ns'],last_camera_ns=frames[-1]['camera']['wall_ns'],
              states=len(states),matched_states=len(matches),maximum_state_interval_ms=max(dt,default=None),
              median_state_interval_ms=median(dt) if dt else None,other_web_replies=len(replies),
              alarm_rows=sum(bool(s['overcurrent'] or s['overtemperature'] or s['voltage_alarm']) for s in states),
              untyped_messages=None,button_log='NEEDS_PHONE_LOG',shadow_jobs=[],submitted=0,
              action_adapter='LOCKED',actuator_commands=0,capture_sync_verified=False,
              hardware_approved=False,training_approved=False)
    for file,data in [('matches.json',matches),('summary.json',info)]:
        with (folder/file).open('x') as out:
            json.dump(data,out,indent=2,allow_nan=False)
    print(json.dumps(info))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('--passive-ready-seen',action='store_true',help='仅当现场日志已出现设备地址确认标记时使用')
    args=ap.parse_args()
    recover(args.folder,ready=args.passive_ready_seen)
