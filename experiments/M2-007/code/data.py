import json,sys,math,hashlib
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parents[1]
R=D.parent/'M2-002/M2-006-R2'
V=Path('/home/robotuser/roarm_ws/vla_project/smolvla')
sys.path[:0]=[str(V/'offline_prep'),str(V/'scripts'),str(V.parent)]
from common import read,sha,records,NAMES,FRONT,STATE
from protocol import physical
from sim_adapter import joint_audit
def dump(name,data):
    (D/name).write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
def crossing(k,dt):
    return k!=1 or not all(150<=n<=250 for n in dt)
assert crossing(2,[200]*3) and crossing(1,[200,251,200]) and crossing(1,[149,200,200])
assert not crossing(1,[150,250,200])
rows=records(R/'sync.jsonl')
valid=[r for r in rows if r['paired_index'] is not None]
obs=R/'lerobot-observation-only'
ver=read(obs/'verified.json')
assert len(valid)==ver['readback']==479 and ver['action_label'] is None
slot=np.array([r['slot'] for r in valid])
times=np.array([[r['tx_ns'],r['rx_ns'],r['camera']['camera_ns']] for r in valid],dtype=np.int64)
dt=np.diff(times,axis=0)/1e6
ok=np.array([not crossing(k,t) for k,t in zip(np.diff(slot),dt)])
q=np.array([r['state']['q'] for r in valid])
delta=np.diff(q,axis=0)
deg=np.degrees(q)
activity=np.max(np.abs(np.degrees(delta)),axis=1)
still=activity<=.25
parts=np.split(np.arange(len(q)),np.flatnonzero(~ok)+1)
groups=[g for g in parts if len(g)>1]
src=np.flatnonzero(ok)
def windows(h):
    return [int(i) for g in groups for i in g[:-h]]
def check():
    assert np.isfinite(q).all() and len(set(slot))==479
    raw=(R/'rx.bin').read_bytes()
    log=read(R/'session.json')
    assert log['closed'] and log['motion_commands']==log['torque_commands']==0
    assert hashlib.sha256(raw).hexdigest()==log['raw_sha256']
    for i,(r,t) in enumerate(zip(valid,ver['timestamps'],strict=True)):
        assert r['status']=='HOST_PAIR' and r['action'] is None and r['slot']==t['slot']
        assert tuple(times[i])==(t['tx_ns'],t['rx_ns'],t['camera_ns'])
        assert 0<=times[i,2]-times[i,1]<=100000000
        w=log['requests'][r['paired_index']]
        assert w['valid'] and w['slot']==r['slot'] and w['rx_ns']==r['rx_ns']
        a=w['rx_offset']; z=json.loads(raw[a:a+w['rx_length']])
        wire=[z[k] for k in 'bsetrg']
        assert z['T']==1051 and wire==r['state']['wire_rad'] and r['state']['torque']==[0]*6
        assert np.array_equal(physical(wire,'wire_rad'),q[i].astype(np.float32))
        assert np.allclose(deg[i],r['state']['q_deg'],rtol=0,atol=1e-9)
    assert np.all(times[src,2]<times[src+1,1])
    assert np.allclose(q[src]+delta[src],q[src+1])
    for h in (1,5,10,50):
        assert all(ok[i:i+h].all() and slot[i+h]-slot[i]==h for i in windows(h))
if __name__=='__main__':
    check()
    print('valid',len(q),'edges',len(src),'episodes',len(groups),'chunks',len(windows(50)))
