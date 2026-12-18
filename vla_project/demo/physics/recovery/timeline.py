"""汇总时标，ROS /clock 最近样本与关节自身时标保持分列。"""
import bisect
import json
from pathlib import Path
import re
import sys

caps = [1.,1.,1.,1.,1.,.6]
for trial in sorted(Path(sys.argv[1]).glob('001.4.3-R-*')):
    rows = []
    log = (trial/'launch.log').read_text(errors='replace')
    for line in log.splitlines():
        if 'NATIVE_SAMPLE ' not in line:
            continue
        t,*raw = line.split('NATIVE_SAMPLE ',1)[1].split()
        if len(raw) < 12:
            continue
        qv = list(map(float,raw[:12]))
        rows.append({'sim_s':float(t),'q':qv[::2],'v':qv[1::2],
                     'wall_ns':int(raw[12][8:]) if len(raw)>12 else None})
    trace = [json.loads(line) for line in (trial/'trace.jsonl').read_text().splitlines()]
    joint = [r for r in trace if r['event']=='joint']
    over = [r for r in rows if any(abs(v)>cap for v,cap in zip(r['v'],caps))]
    rlog = [r for r in trace if r['event']=='rosout']
    refs = [r for r in trace if r['event']=='jtc_reference']
    status = [r for r in trace if r['event'] in ('list_controllers','list_hardware_interfaces')]
    stages = []
    clock_rows = [r for r in rows if r['wall_ns']]
    stamps = [r['wall_ns'] for r in clock_rows]
    for line in log.splitlines():
        match = re.search(r'\[(\d+\.\d+)\] \[([^]]+)\]: (.*)',line)
        if not match:
            continue
        wall,name,msg = match.groups()
        if not any(part in msg for part in ('Spawn status','Loading controller','Configured and activated','Loaded gazebo_ros2_control','initialized')):
            continue
        t = int(wall.replace('.',''))
        n = bisect.bisect_left(stamps,t)
        bracket = [clock_rows[n-1]['sim_s'],clock_rows[n]['sim_s']] if 0<n<len(stamps) else None
        stages.append({'wall_s':wall,'node':name,'message':msg,'native_sim_bracket_s':bracket})
    print(json.dumps({'trial':trial.name,'native_first':rows[0] if rows else None,
                      'first_native_violation':over[0] if over else None,'native_samples':len(rows),
                      'ros_first':joint[0] if joint else None,'ros_last':joint[-1] if joint else None,
                      'ros_controller_events':rlog,'controller_status':status,
                      'launch_events':stages,'controller_reference_samples':refs,
                      'first_hardware_write_observed':False,
                      'terminal':trace[-1] if trace else None},ensure_ascii=False))
