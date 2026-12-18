from data import *
import csv
check()
for m in (R/'SHA256SUMS').read_text().splitlines():
    digest,name=m.split('  ')
    assert sha(R/name)==digest
kind='DERIVED_ACTION'
meta=joint_audit()
assert [r['dataset_field'] for r in meta]==NAMES
lim=np.array([r['limits_rad'] for r in meta])
# Ignore only numerical noise below 1e-8 rad near zero. No clipping or wrapping.
out=(q<lim[:,0]-1e-8)|(q>lim[:,1]+1e-8)
step=math.tau/4096
rawq=np.array([r['state']['wire_rad'] for r in valid])
pos=np.array([2048,2048,1024,2048,2048,0])+rawq*np.array([-1,1,1,1,-1,1])/step
assert abs(pos-pos.round()).max()<1e-5
fw=(pos.round()<np.array([0,1024,1024,1024,0,700]))|(pos.round()>[4096,3072,3071,3072,4096,3396])
jump=np.max(np.abs(delta),axis=1)>.20
def flags(i):
    return dict(urdf_out_axes=(np.flatnonzero(out[i])+1).tolist(),firmware_clip_axes=(np.flatnonzero(fw[i])+1).tolist())
def line(f,x):f.write(json.dumps(x,ensure_ascii=False,allow_nan=False)+'\n')
ts=(times[:,1]-read(R/'summary.json')['start_ns'])/1e9
def edge(i):
    if i==len(q)-1:return '末帧'
    if not ok[i]:return '缺槽' if slot[i+1]!=slot[i]+1 else '间隔异常'
    return '近静止' if still[i] else '运动'
segments=[]
for i in range(len(q)-1):
    label=edge(i)
    if not segments or label!=segments[-1][0]:segments.append([label,i,i+1])
    else:segments[-1][-1]=i+1
with (D/'intervals.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['起槽','止槽','类型','请求间隔ms','应答间隔ms','图像间隔ms','最大轴变化度','可建标签'])
    for i,d in enumerate(dt):w.writerow([slot[i],slot[i+1],edge(i),*d,activity[i] if ok[i] else '',int(ok[i])])
with (D/'segments.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['类型','起槽','止槽','起始秒','结束秒','持续秒','边数'])
    for a,b,c in segments:w.writerow([a,slot[b],slot[c],ts[b],ts[c],ts[c]-ts[b],c-b])
with (D/'actions.jsonl').open('w') as f:
    j=0
    for ep,g in enumerate(groups):
        for i in g[:-1]:
            line(f,dict(kind=kind,index=j,episode=ep,obs_index=int(i),slot=int(slot[i]),to_slot=int(slot[i+1]),q_rad=q[i].tolist(),
                A_rad=q[i+1].tolist(),C_rad=delta[i].tolist(),time_ns=times[i].tolist(),target_time_ns=times[i+1].tolist(),
                still=bool(still[i]),target_checks=flags(i+1),jump_gt_0_2_rad=bool(jump[i]),commanded=False))
            j+=1
with (D/'blocks.jsonl').open('w') as f:
    for h in (5,10,50):
        for i in windows(h):
            line(f,dict(kind=kind,horizon=h,index=int(np.searchsorted(src,i)),slot=int(slot[i]),target_slots=slot[i+1:i+h+1].tolist(),
                B_rad=q[i+1:i+h+1].tolist(),duration_s=ts[i+h]-ts[i],commanded=False))
axes=[]
for j,n in enumerate(NAMES):
    axes.append(dict(name=n,min_deg=deg[:,j].min(),max_deg=deg[:,j].max(),step_p95_deg=np.percentile(abs(np.degrees(delta[src,j])),95),
        negative=int((delta[src,j]<-1e-8).sum()),positive=int((delta[src,j]>1e-8).sum()),
        urdf_limits_rad=lim[j].tolist(),urdf_out=int(out[:,j].sum()),urdf_out_targets=int(out[src+1,j].sum()),firmware_out_targets=int(fw[src+1,j].sum())))
def blockstats(h):
    ids=np.array(windows(h))
    dur=ts[ids+h]-ts[ids]
    return dict(count=len(ids),source_segments=sum(len(g)>h for g in groups),duration_range_s=[dur.min(),dur.max()],
      fully_within_reference_limits=sum(int(not (out[i:i+h+1].any() or fw[i:i+h+1].any() or jump[i:i+h].any())) for i in ids))
report=dict(id='M2-007',source=str(R),kind=kind,real_commands=False,training_eligible=False,adapter='LOCKED',unit='rad',time_columns=['tx','rx','camera'],
 n_obs=len(q),n_edges=len(src),episodes=len(groups),missing=read(R/'summary.json')['missing'],excluded_slot_breaks=int(sum(np.diff(slot)>1)),
 excluded_dt=int(sum(~ok & (np.diff(slot)==1))),window_ms=[150,250],axes=axes,threshold_deg=.25,
 movement={lab:dict(segments=sum(a==lab for a,b,c in segments),steps=sum(c-b for a,b,c in segments if a==lab),
    seconds=sum(ts[c]-ts[b] for a,b,c in segments if a==lab)) for lab in ('近静止','运动')},
 blocks={str(h):blockstats(h) for h in (1,5,10,50)},jump_gt_0_2=int(jump[src].sum()),urdf_out_targets=int(out[src+1].any(1).sum()),
 firmware_out_targets=int(fw[src+1].any(1).sum()),delta_max_deg=activity[ok].max(),max_host_gap_ms=max(r['host_gap_ms'] for r in valid),
 duration_s=read(R/'summary.json')['duration_s'],n_50_nonoverlap=sum((len(g)-1)//50 for g in groups),
 input_sha256={k:sha(R/k) for k in ['sync.jsonl','rx.bin','session.json','SHA256SUMS','lerobot-observation-only/verified.json']})
dump('analysis.json',report)
print(report['movement'],report['blocks'],report['urdf_out_targets'])
