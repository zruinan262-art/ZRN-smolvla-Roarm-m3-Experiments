"""输出每轮动态的时序、配对接触、近似承载和门控证据。"""
import json
import math
from pathlib import Path
from statistics import median
import sys

root=Path(sys.argv[1])
for path in sorted(root.glob('*/physical.jsonl')):
    rows=[json.loads(line) for line in path.read_text().splitlines()]
    groups={}
    for r in rows:
        if r.get('event')!='jaw_points':
            continue
        role='moving' if any('::gripper_link::' in key for key in r['pair']) else 'fixed'
        key=(r['phase'],r['t'],role)
        normal=sum(abs(sum(a*b for a,b in zip(n,f))) for n,f in zip(r['normals'],r['wrenches']))
        if key not in groups or normal>groups[key][0]:
            groups[key]=(normal,r)
    contact={}
    for phase in ('close','prehold','lift','hold','release'):
        by_side={side:{t:item for (p,t,s),item in groups.items() if p==phase and s==side} for side in ('fixed','moving')}
        same=sorted(set(by_side['fixed'])&set(by_side['moving']))
        combined=[sum(by_side[side][t][0] for side in by_side) for t in same]
        contact[phase]={
            'same_stamps':len(same),
            'side_samples':{k:len(v) for k,v in by_side.items()},
            'first_raw_message':{k:v[min(v)][1] if v else None for k,v in by_side.items()},
            'median_normal_projection_N':{k:median(x[0] for x in v.values()) if v else None for k,v in by_side.items()},
            'max_model_tangent_bound_N':.2*max(combined) if combined else None,
            'max_depth_m':max((max(r['depths'],default=0) for v in by_side.values() for _,r in v.values()),default=0)}
    target=next((r['slot'] for r in rows if r.get('event')=='jaw_points'),None)
    motion=[r for r in rows if r.get('event')=='ball_twist' and r.get('key')==target]
    ball_angles=[math.hypot(*r['angular']) for r in motion if r.get('phase') in ('close','prehold')]
    ball_slip=[r['table_tangent_m_s'] for r in motion if r.get('phase') in ('close','prehold')]
    result=dict(trial=path.parent.name,status=(path.parent/'status.txt').read_text().strip(),contacts=contact,
        estimated_max_roll_rad_s=max(ball_angles,default=0),estimated_max_on_table_slip_m_s=max(ball_slip,default=0),
        events=[r for r in rows if r.get('event') in ('goal','goal_result','native_motion_violation',
            'prehold_gate','lift_step','hold_pass','hold_fail','release','cancel','error','result')])
    print(json.dumps(result,ensure_ascii=False))
