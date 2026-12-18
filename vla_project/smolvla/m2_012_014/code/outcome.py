from world import *
from report12 import table
from urllib.parse import quote
T=Path('../M2-013')
records=lines(T/'metrics.jsonl');assert [x['step'] for x in records]==list(range(1,1001))
assert all(math.isfinite(r['grad_norm']+r['loss']+r['max_delta']) and r['max_delta']>0 for r in records)
fin=read(T/'finished.json');sel=read(U/'selection.json');b=sel['best'];d=read(U/'D.json');e=read(U/'E.json');z=read(U/'E18.json')
a=np.array([r['loss'] for r in records]);v0=records[0]['validation_loss'];vf=records[-1]['validation_loss']
def getmae(d,k):return d['metrics'][str(k)]['all']['mae']
def name(k):return {'hold':'保持姿态','velocity':'恒速外推','0':'原始模型'}.get(k,'Step '+str(k))
def cmp(d):
 return table('预测 MAE° RMSE° 运动° 静止° J3° J4° J6° 夹爪方向命中 跳变 越限',[[name(k)]+[f'{x:.3f}' for x in [m['all']['mae'],m['all']['rmse'],m['moving']['mae'],m['still']['mae'],*[m['all']['axis_mae'][j] for j in [2,3,5]]]]+[f'{m["grip_dir"]:.1%}' if m['grip_n'] else '—',m['jump'],m['urdf']] for k,m in d['metrics'].items()])
def contrast(v):
 pred=np.array(v['pred']);points=np.array([c.tcp(q) for q in pred.reshape(-1,6)]).reshape(3,6,10,3)*1000
 # average pairwise Euclidean distance at matched forecast horizons
 def distance(a,b):return float(np.linalg.norm(a-b,axis=-1).mean())
 rng=np.mean([distance(points[i],points[j]) for i,j in itertools.combinations(range(3),2)])
 colors=np.mean([distance(points[:,i:i+2],points[:,j:j+2]) for i,j in itertools.combinations([0,2,4],2)])
 side=distance(points[:,::2],points[:,1::2])
 goals=np.array([balls[k//2] if mode=='approach' else baskets[k%2] for k in range(6)])*1000
 p0=c.tcp(v['q'])*1000
 dst=np.linalg.norm(points[:,:,-1,:2]-goals[:,:2],axis=-1)
 dy=points[:,:,-1,1]-p0[1];correct=np.sign(dy)==np.sign(goals[:,1]-p0[1])
 assigned=np.argmin(np.linalg.norm(points[:,:,-1,None,:2]-goals[None,None,::2 if mode=='approach' else 1,:2],axis=-1),axis=-1)
 if mode=='carry':assigned%=2
 return dict(relative_Y_mm=dy.tolist(),initial_mm=p0.tolist(),mean_endpoint_mm=points[:,:,-1,:].mean(0).tolist(),seed_mm=rng,color_mm=colors,side_mm=side,direction_correct=int(correct.sum()),nearer=int((dst<np.linalg.norm(p0[:2]-goals[:,:2],axis=-1)).sum()),nearest_correct=int((assigned==(np.arange(6)//2 if mode=='approach' else np.arange(6)%2)).sum()))
lang={}
for mode,v in read(U/'language.json').items():lang[mode]=contrast(v)
sim=read(U/'sim-full.json');series=np.array([sim['rows'][0]['q']]+[q for r in sim['rows'] for q in r['pred'][:2]])
pos=np.array([c.tcp(q) for q in series]);dist=np.linalg.norm(pos-balls[0],axis=1)*1000
sim_stats=dict(initial=dist[0],minimum=dist.min(),last=dist[-1],nearest_index=int(dist.argmin()),min_z=pos[:,2].min()*1000,jumps=int((abs(np.diff(series,axis=0)).max(1)>.2).sum()),urdf=int(((series[1:]<lim[:,0])|(series[1:]>lim[:,1])).any(1).sum()),grip_range=np.degrees([series[:,5].min(),series[:,5].max()]).tolist(),tcp_mm=(pos*1000).tolist())
from contact import geometry
geo=geometry(series);sim_stats['geometry']=geo
loss=dict(first100=a[:100].mean(),last100=a[-100:].mean(),reduction=1-a[-100:].mean()/a[:100].mean(),fixed0=v0,fixed1000=vf,fixed_reduction=1-vf/v0)
video=read(U/'distances.json')
result=dict(seconds=fin['seconds'],step=np.mean([r['seconds'] for r in records]),loss=loss,tasks=Counter(r['task'] for r in records),best=b,E={k:m['all']['mae'] for k,m in e['metrics'].items()},language=lang,sim=sim_stats,video=video)
dump(U/'summary.json',result)
s=f"""<h2>1,000 步动作专家更新 · 独立重载</h2><p>CPU 总计 {fin['seconds']/60:.1f} 分钟，优化平均 {result['step']:.2f} 秒/步。种子 8013，Batch 1，AdamW 余弦退火 2×10⁻⁵ → 2×10⁻⁶。98,245,840 个可训练参数。每轮打乱六任务，任务内均匀抽示教，优先运动窗口。</p>
<p>首末各 100 步平均 Loss {loss['first100']:.4f} → {loss['last100']:.4f}，下降 {loss['reduction']:.1%}。固定 D 六窗口 Loss {v0:.4f} → {vf:.4f}。冻结参数版本未变，逐步确认梯度和抽查参数更新。</p>
<h2>D · 固定 18 窗选择 Step {b}</h2>每任务按时间排序取 1/6、1/2、5/6 三个位置，以六轴十步平均绝对误差选择微调检查点。推理种子 7014。{cmp(d)}
<h2>E · 全部 352 窗</h2>{cmp(e)}<p>固定同一输入和种子。静止按该步实测最大关节变化 ≤0.25°。夹爪方向仅统计相对初态变化超过 1° 的目标。跳变为相邻预测超过 0.2 rad 的步数，越限采用参考 URDF。恒速在 {e['cv_fallback']} 个片段起点回退为保持姿态。重叠窗口相关，无法由此推断独立抓取成功率。</p>
<details><summary>E · 同一 18 窗逐检查点比较</summary>{cmp(z)}</details>"""
s+=table('任务 保持° 恒速° 原始° 最佳微调° 最终°',[[t]+[round(e['metrics'][str(k)]['tasks'][t]['mae'],3) for k in ['hold','velocity',0,b,1000]] for t in sorted(g['tasks'])])
s+=table('E推理 单次预处理ms 动作块ms 后处理ms 总ms',[[name(k)]+[round(x*1000,2) for x in v+[sum(v)]] for k,v in e['timing'].items()])
s+='<details><summary>十步 MAE 与六轴误差 · 单位 °</summary>'+table('检查点 '+' '.join(str(i) for i in range(1,11)),[[name(k)]+[round(a['mae'],3) for a in v['horizon']] for k,v in e['metrics'].items()])+table('方法 J1 J2 J3 J4 J5 J6',[[name(k)+' '+key]+[round(y,3) for y in v['all']['axis_'+key]] for k,v in e['metrics'].items() for key in ['mae','rmse']])+'</details>'
s+='<h2>语言对照 · 同图同姿态</h2>'+table('阶段 换颜色mm 换左右mm 换种子mm 最终最近目标命中 横向方向符合',[[l]+[round(v[k],2) for k in ['color_mm','side_mm','seed_mm']]+[str(v[k])+'/18' for k in ['nearest_correct','direction_correct']] for l,v in zip(['接近','搬运'],lang.values())])
s+='<p>固定 EP38 两个时刻，各测六条指令、三个种子。比较十步末端点对应距离均值，换颜色固定框，换左右固定颜色。最近目标按第十步水平距离判断。接近方向取目标球，搬运方向取框。单场景不足以确认语义泛化。</p>'
s+=f"""<h2>红球左框 · 运动学闭环</h2><p>实测初态后仅使用模拟相机与模型输出，每 2 步更新场景，共 189 次推理。TCP 到估计红球中心 {dist[0]:.1f} → 最近 {min(dist):.1f} → 末尾 {dist[-1]:.1f} mm。出现 {sim_stats['jumps']} 次跳变、{sim_stats['urdf']} 步越限。理想关节跟随，没有物体接触动力学，不能判为抓取成功。</p>
<p>实拍条件下每个动作块重新输入真实图像和关节，人工、原始、微调三条轨迹最近距离分别为 {video['human']['min_m']*1000:.1f}、{video['base']['min_m']*1000:.1f}、{video['tuned']['min_m']*1000:.1f} mm。此项含非评分时段。不能把外部真实观测带来的接近归因于自主控制。</p>
<p>优先补录低遮挡、连续的开合和释放，训练布局仅 3/24 条在估计释放点有完整窗口。增加固定初态、多指令的配对示教。禁止根据离线结果直接控制实机。</p>"""
s+=f"""<h2>为什么接近红球仍未抓住</h2>
<p>最近时刻为 {geo['closest']['t']:.1f} 秒，夹爪角度 {geo['closest']['j6']:.1f}°。以桌面高度 0、球半径估计 22 mm 检查末端两件网格。共 {geo['below_steps']} 帧有顶点低于桌面，最低 {geo['min_z_mm']:.1f} mm。共 {geo['sphere_steps']} 帧顶点进入静态球体内部。仅为离散时刻的几何诊断，缺乏接触约束、摩擦与相机外参标定。穿透不代表夹持。</p>
<p>颜色变化的作用远小于换种子。搬运时同色同种子下左框指令的横向终点比右框更靠左，但两个指令均指向同一侧，未稳定选对框。需在更多独立初态验证。</p>
<p><a href="D.json">D 评分</a>　<a href="E.json">E 全量评分与动作范围</a>　<a href="summary.json">结果汇总</a>　<a href="geometry.json">逐步几何诊断</a>　<a href="sim-full.json">模拟反馈与全部原始动作块</a>　<a href="language.json">语言对照原始输出</a></p>"""
files=sorted(V.name for V in (U/'video').glob('*.mp4'))
videos='<h2>同步视频 · 本地 MP4</h2>'+''.join(f'<a href="video/{x}">{x[:-4]}</a>' for x in files)+'<video controls preload="metadata" src="video/'+files[3]+'"></video>'
(U/'results.js').write_text("$('report').innerHTML="+json.dumps(s,ensure_ascii=False)+"; $('video').innerHTML="+json.dumps(videos,ensure_ascii=False)+";")
(U/'report.html').write_text('<!doctype html><meta charset=utf-8><title>M2-014 验收报告</title><link rel=stylesheet href=theme.css><main><section class=card>'+s+videos+'</section></main>')
