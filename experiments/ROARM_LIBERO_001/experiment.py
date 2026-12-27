from adapter import *
from scipy.optimize import least_squares
import time,json

def pose(env,z,yaw,grip):
    # Solve arm FK on scratch data only. Keep the hand pointing straight down.
    d=mj.MjData(env.m)
    def error(x):
        s,e=x
        d.qpos[env.ids]=[0,s,e,np.pi-s-e,0,grip]
        mj.mj_forward(env.m,d)
        return d.body('robot0_link5').xpos[[0,2]]-[PICK[0]+.009,z]
    s,e=least_squares(error,[.68,1.6]).x
    assert np.linalg.norm(error([s,e]))<.00001
    return np.array([yaw,s,e,np.pi-s-e,0,grip])

def trajectory(env,grip=.426):
    start=HOME
    for phase,z,yaw,g,n,hold in [
        ('approach',.16,0,.94,25,6),('lower',.121,0,.94,22,16),
        ('pinch',.121,0,grip,19,12),('lift',.215,0,grip,35,12),
        ('carry',.215,ANGLE,grip,54,15),('lower_box',.154,ANGLE,grip,26,10),
        ('release',.154,ANGLE,.96,16,8),('retreat',.22,ANGLE,.96,24,18)]:
        end=pose(env,z,yaw,g)
        for i in range(1,n+hold+1):
            t=min(1.,i/n)
            yield phase,start+(end-start)*t*t*(3-2*t)
        start=end

from wrist import prepare,preprocess
from contextlib import nullcontext

def episode(w,negative=False,video=False):
    e=w.env
    initial=e.reset()
    assert not w.check_success()
    render=draw(e.m) if video else None
    log=[]
    started=time.perf_counter()
    with movie(OUT/'grasp_demo.mp4') if video else nullcontext() as write:
        for phase,a in trajectory(e,.94 if negative else .426):
            obs,r,_,_=w.step(a)
            contacts=sorted(e.contacts())
            log.append(dict(step=len(log)+1,phase=phase,target=a.tolist(),q=obs['joints'].tolist(),
                cube_xyz_m=obs['cube'][:3].tolist(),contacts=contacts,flags=e.flags,reward=float(r),
                speed_m_s=float(np.linalg.norm(obs['velocity'][:3])),
                spin_rad_s=float(np.linalg.norm(obs['velocity'][3:])),success=bool(w.check_success())))
            if video:
                write(render(e.d,camera(112,-41,.72,(.17,.066,.14))))
    elapsed=time.perf_counter()-started
    label='open' if negative else 'grasp'
    if not video:
        (OUT/(label+'_steps.jsonl')).write_text(''.join(json.dumps(x)+'\n' for x in log))
    z0=initial['cube'][2]
    held=[x for x in log if {'robot0_fixed','robot0_moving'}<=set(x['contacts'])
          and 'table' not in x['contacts'] and x['cube_xyz_m'][2]>z0+.02]
    return dict(steps=len(log),seconds=round(elapsed,4),sim_seconds=e.d.time,
        reward=log[-1]['reward'],total_reward=sum(x['reward'] for x in log),
        success=bool(w.check_success()),first_success=next((x['step'] for x in log if x['success']),None),
        peak_lift_mm=round(max(0.,1000*(max(x['cube_xyz_m'][2] for x in log)-z0)),3),
        airborne_two_pad_steps=len(held),stable_seconds=e.streak/e.control_freq,
        flags=e.flags,final_xyz_m=log[-1]['cube_xyz_m'],warnings=e.d.warning.number.tolist())

def snapshots(w):
    e=w.env
    e.reset()
    render=draw(e.m)
    for name,cam in [('front_camera','front'),('scene',camera(125,-31,.78,(.17,.057,.161)))]:
        Image.fromarray(render(e.d,cam)).save(OUT/(name+'.png'))
    wrist=prepare(e.m)(e.d)
    Image.fromarray(wrist).save(OUT/'wrist_camera.png')
    Image.fromarray(preprocess(wrist)).save(OUT/'wrist_input.png')

def joints(w):
    e=w.env
    e.reset()
    render=draw(e.m)
    spans={}
    with movie(OUT/'joint_test.mp4') as write:
        for i,delta in enumerate([.6,-.32,-.36,-.62,1.2,-.84]):
            values=[]
            for k in range(45):
                a=HOME.copy()
                a[i]+=delta*np.sin(np.pi*(k+1)/45)**2
                obs,*_=w.step(a)
                values.append(obs['joints'][i])
                write(render(e.d,camera(114,-25,.88,(.16,.04,.195))))
            spans[e.robots[0].joints[i]]=float(np.ptp(values))
            assert spans[e.robots[0].joints[i]]>.15
    return spans

def run(mode):
    w=environment()
    try:
        e=w.env
        if mode in ('preview','all'):
            snapshots(w)
        if mode in ('evaluate','all'):
            result=dict(task=w.problem_name,instruction=w.language_instruction,robot=type(e.robots[0]).__name__,
                joints=e.robots[0].joints,limits_rad=e.action_spec.T.tolist(),hz=e.control_freq,
                goal=e.parsed_problem['goal_state'],A=episode(w),B=episode(w,negative=True))
            print(json.dumps(result,indent=2),flush=True)
            (OUT/'evaluation.json').write_text(json.dumps(result,indent=2))
        if mode in ('video','all'):
            spans=joints(w)
            recorded=episode(w,video=True)
            (OUT/'video_checks.json').write_text(json.dumps(dict(spans_rad=spans,grasp=recorded),indent=2))
            print(recorded)
    finally:
        w.close()

if __name__=='__main__':
    import sys
    run(sys.argv[1] if len(sys.argv)>1 else 'all')
