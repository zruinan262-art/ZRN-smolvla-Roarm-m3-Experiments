"""压缩原生六轴、ROS 状态、控制器事件和结果供逐次复核。"""
import bisect
import json
import math
from pathlib import Path
import re
import sys


def read_json(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []


for directory in sorted(Path(sys.argv[1]).glob('001*')):
    log=(directory/'launch.log').read_text(errors='replace').splitlines()
    rows=[]
    for line in log:
        if 'NATIVE_SAMPLE ' not in line:
            continue
        stamp,*fields=line.split('NATIVE_SAMPLE ',1)[1].split()
        if len(fields)<15:
            continue
        qv=list(map(float,fields[:12]))
        base=[float(x) for x in fields[12].split('=')[1].split(',')]
        rows.append({'sim_s':float(stamp),'q':qv[::2],'v':qv[1::2],
                     'base_m':base,'wall_ns':int(fields[-1].split('=')[1])})
    if not rows:
        continue
    # 内部硬件写入不可见。使用原生时间序列对外部日志的 wall time 定界。
    walls=[r['wall_ns'] for r in rows]
    boundaries=[]
    for line in log:
        match=re.search(r'\[(\d+\.\d+)\] \[([^]]+)\]: (.*)',line)
        if not match:
            continue
        when,who,message=match.groups()
        if not any(key in message for key in ('Spawn status','Loading controller','activated',
            'Loaded gazebo_ros2_control','initialized','SEED ')):
            continue
        t=int(when.replace('.',''))
        n=bisect.bisect_left(walls,t)
        bracket=[rows[n-1]['sim_s'],rows[n]['sim_s']] if 0<n<len(rows) else None
        boundaries.append({'node':who,'message':message,'native_time_bracket_s':bracket})
    trace=read_json(directory/'trace.jsonl')
    positions=[r for r in trace if r['event']=='joint']
    caps=[1.]*5+[.6]
    differences=[]
    for left,right in zip(rows,rows[1:]):
        dt=right['sim_s']-left['sim_s']
        if dt>0:
            diff=[(b-a)/dt for a,b in zip(left['q'],right['q'])]
            differences.append((right['sim_s'],diff))
    max_diff=[max(abs(v[i]) for _,v in differences) for i in range(6)]
    native_max=[max(abs(r['v'][i]) for r in rows) for i in range(6)]
    steady=[r for r in trace if r['event']=='startup_observation']
    print(json.dumps(dict(trial=directory.name,native_first=rows[0],native_count=len(rows),
        base_drift_m=max(math.dist(r['base_m'],rows[0]['base_m']) for r in rows),
        max_native_rad_s=native_max,max_native_difference_rad_s=max_diff,
        first_native_difference_violation=next((r for r in differences if any(abs(x)>m+1e-6 for x,m in zip(r[1],caps))),None),
        launch_events=boundaries,ros_first=positions[0] if positions else None,
        ros_last=positions[-1] if positions else None,
        first_reference=next((r for r in trace if r['event']=='jtc_reference'),None),
        claims=[r for r in trace if r['event'] in ('list_controllers','list_hardware_interfaces')],
        startup=steady, terminal=trace[-1] if trace else None,
        action=[r for r in trace if r['event'] in ('goal','goal_result','cancel_request','cancel_result','action_pass')],
        physical=[r for r in read_json(directory/'physical.jsonl') if r.get('event') in ('result','error','goal','prehold','cancel')],
        ode_error=any('ODE Message' in line or 'ODE INTERNAL ERROR' in line for line in log),
        position_setter_invocation_measured=False),ensure_ascii=False))
