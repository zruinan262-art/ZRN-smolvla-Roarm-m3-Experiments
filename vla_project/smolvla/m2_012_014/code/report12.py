from audit import *
inv=read('audit/inventory.json');eps=inv['episodes'];ph=read('audit/stages.json')
style=Path('../M2-008/code/view.html').read_text().split('<style>')[1].split('</style>')[0]
Path('../M2-014/theme.css').write_text(style+'''
table{width:100%;border-collapse:collapse;font:inherit}td,th{padding:6px 9px;text-align:left;border-bottom:1px solid #dce7ee}th{background:#edf4f7}a{color:#047c77}header a{color:#80f4da}summary{cursor:pointer}img{max-width:100%}.card{overflow:auto}p{line-height:1.7}.keys{display:grid;grid-template-columns:repeat(6,1fr);gap:4px}.keys img{width:100%}
''')
def table(head,rows):
 return '<table><tr>'+''.join('<th>'+v+'</th>' for v in head.split())+'</tr>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</table>'
def stats(items):
 return [len(items)]+[sum(e[k] for e in items) for k in ['paired','actions','windows']]+[sum(ph[e['ep']]['windows'][k]>0 for e in items) for k in range(1,5)]
head='组别 示教 同步观测 有效动作 完整窗口 抓取 抬升 搬运 释放'
print([(s,stats([e for e in eps if e['split']==s])) for s in splits])
intro='''<!doctype html><meta charset=utf-8><link rel=stylesheet href="../M2-014/theme.css"><title>M2-012 数据审核</title><main><header>M2-012　 /　 HUMAN_ASSISTED　 /　 DERIVED_ACTION<h1>36 条示教 · 2,194 个有效窗口</h1>布局 A 每项多录一次。原定 30 种组合齐全，另有 7 条未成功记录单独隔离。所有动作来自下一帧实测绝对关节位置，单位 rad，夹爪沿用 π−g。<p>原图 1920 × 1080，36 份任务档案均记录 ROI (144,4,1328,1055)，按原采集配置处理。仅主机时间配对。<br>原始报文与配对图像哈希无重复，录制时段互斥，任务编号与英文指令对应。布局隔离仍共享同一桌面与操作者。</p></header>'''
s=intro+'<section class=card><h2>布局、任务与关键阶段</h2>'+table(head,[[l]+stats([e for e in eps if e['layout']==l]) for l in 'ABCDE']+[[l]+stats([e for e in eps if e['split']==l]) for l in splits])
s+=table(head,[[g['tasks'][k]['language']]+stats([e for e in eps if e['code']==k]) for k in sorted(inv['tasks'])])
s+='''<p>最后四列为至少一个完整窗口包含该阶段估计时刻的示教条数。抓取取低位末段夹爪收拢，抬升取离桌后 Z 越过 −50 mm 附近，搬运取抬升与释放之间，释放取远端开度增加时刻。无人工阶段标签，相邻时刻可能重合，不能证明完整动作已学到。</p></section>
<section class=card><h2>8,499 个相邻时隙中排除 3,550 对</h2>8,535 个时隙缺 62 组。按表中顺序归因，每对只计一次，右列允许重叠。固件限幅全部与其他原因重合。'''
s+=table('原因 互斥归因 独立命中',[[label,inv['exclusive'].get(k,0),inv['overlap'][k]] for label,k in zip(['同步缺失','采样异常（相机间隔）','URDF 参考越限','固件限幅','关节跳变超过 0.20 rad','首尾裁除'],['missing','time','urdf','firmware','jump','trim'])])
s+=f'''<p>URDF 命中 {inv['urdf']}，固件命中 {inv['firmware']}。其余原因 0。4,949 条有效标签中 1,333 条处于不足十步的片段。保留 158 个连续片段的 3,616 条标签，窗口允许组内重叠。<a href="audit/edges.csv">逐对审核 CSV</a> · <a href="audit/check.json">独立回读</a> · <a href="train_stats.json">仅 ABC 归一化</a></p></section>'''
aa=[];delta=[];metrics={};imgs=[]
for e in eps:
 name=e['ep'];v=read('cache/'+name+'.json');metrics[name]=np.array([a[1:5] for a in v.values()])
 if e['split']=='train':
  imgs.extend(metrics[name]);q=lines(R/name/'sync.jsonl')
  for i in sorted(set(j for k in e['starts'] for j in range(k,k+10))):
   a=np.degrees(q[i+1]['state']['q']);aa.append(a);delta.append(a-np.degrees(q[i]['state']['q']))
aa=np.array(aa);cut=np.percentile(np.array(imgs)[:,0],5)
s+='<section class=card><h2>ABC 完整片段 · 2,200 个唯一目标（°）</h2>'+table('关节 最小 P05 中位 P95 最大 变化超0.25° 频数分布',[[f'J{k+1}']+np.percentile(aa[:,k],[0,5,50,95,100]).round(2).tolist()+[int((np.abs(np.array(delta)[:,k])>.25).sum()),''.join('▁▂▃▄▅▆▇█'[int(x*7/max(h))] for h in [np.histogram(aa[:,k],16)[0]] for x in h)] for k in range(6)])+'</section>'
s+=f'''<section class=card><h2>关键帧审核 · 36 条</h2>顺序为首帧、估计抓取、抬升、搬运、释放、末帧。点击可查看模型输入。抽查可见三球和双框，手与夹爪常遮挡接触点。按放置前后判断，未发现目标错绑。EP14 放置后取回，EP35 开头重摆，均在完整训练窗口外。<p>低清提示按训练图像拉普拉斯方差最低 5%（&lt;{cut:.1f}）统计，可能受场景纹理影响。极端曝光按均值低于 20 或高于 235 统计。</p>'''
report={}
for e in eps:
 n=e['ep'];m=metrics[n];a=ph[n]
 report[n]=dict(soft=int((m[:,0]<cut).sum()),exposure=int(((m[:,1]<20)|(m[:,1]>235)).sum()),mean_range=[m[:,1].min(),m[:,1].max()])
 s+=f'<h3>{n}　{e["layout"]} · {e["code"]}　{e["lang"]}</h3>窗口 {e["windows"]}　缺失 {len(e["missing"])}　最大主机差 {e["gaps"]:.1f} ms　低清提示 {report[n]["soft"]}　极端曝光 {report[n]["exposure"]}　'+('头部局部遮挡' if int(n[-2:]) in [15,35,39,42,43] else '')+'<div class=keys>'
 for k,j in enumerate(a['slots']):
  src=f'visual/{n}-{k}.jpg';s+=f'<a href="{src}"><img loading=lazy src="{src}">#{j} · {a["windows"][k]} 窗</a>'
 s+='</div>'
dump('audit/visual.json',report);Path('index.html').write_text(s+'</section></main>')
print('extreme',sum(x['exposure'] for x in report.values()))
