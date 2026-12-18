from data15 import *
d=read(B/'phases.json');m=read(B/'metrics.json');z=read(B/'tokens.json');stats=read(U/'summary.json')
def table(head,rows):
 return '<div class=scroll><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in head.split())+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def box(title,html):return '<section><h2>'+title+'</h2>'+html+'</section>'
def note(text):return '<p>'+text+'</p>'
s='''<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>M2-015 · 抓放失败分析</title>
<style>*{box-sizing:border-box}body{background:#edf3f6;color:#18374a;font:16px/1.7 "Microsoft YaHei",sans-serif;margin:0;font-variant-numeric:tabular-nums}main{margin:auto;max-width:1320px;padding:18px}header,section{padding:23px 28px;border-radius:14px;background:white;margin-bottom:16px}header{background:#102f43;color:white}header small{color:#83ddce;letter-spacing:.15em}h1,h2,p{margin:6px 0 13px}h2{font-size:21px}a,b{color:#007166}header a{color:#95e5db}table{font-size:14px;border-collapse:collapse;width:100%;white-space:nowrap;text-align:right}td,th{border-bottom:1px solid #e5ebef;padding:6px 9px}td:first-child,th:first-child{text-align:left}th{background:#e7eff2;position:sticky;top:0}.scroll{overflow:auto;max-height:690px;margin:12px 0}img{max-width:100%}select,summary{font:inherit;padding:6px;cursor:pointer}select{background:white;border:1px solid #abc;border-radius:6px;margin-right:12px}.warn{color:#b4501e;background:#fff0e6}.good{color:#006e5f;background:#dbf3eb}tr:hover{background:#f3f8f9}code{font-size:14px}svg{max-width:100%;height:auto}.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(420px,100%),1fr));gap:16px}summary{font-weight:bold}.muted{color:#56717f}</style><main>
<header><small>M2-015　/　HUMAN_ASSISTED　/　DERIVED_ACTION</small><h1>为什么接近红球，却没有抓住？</h1>
<p>闭环最大开度仅 13.7°，EP38 抓取前约 70°。估计释放边缘大多被跳变和相机时序筛掉。缩短动作块只能救回少数边缘。</p>
<a href="#windows">逐条窗口</a>　<a href="#metrics">分阶段误差</a>　<a href="ROI.png">输入对比</a>　<a href="../M2-014/index.html">三维回放</a>　<a href="phases.csv">明细 CSV</a></header>'''
s+=box('01　从旧口径的 3 条到可辨认张开的 2 条',"""<p>旧算法在放框附近找最大 J6 增量时隙 h，检查起点 s ≤ h &lt; s+10。它覆盖从 h 出发的动作。真正改变开度的是 h−1 → h，本次按 s &lt; h ≤ s+10 计。旧命中 EP02、15、20，分别 1、3、2 个窗口。EP15 最大正变化仅约 0.18°，看不出明确张开。手部遮挡和采样限制使接触时刻无法精确确认。</p>
<p>修正后，24 条的 h−1 → h 有 16 条触发跳变，全部以 J6 变化最大，4 条相机间隔异常，二者重合 2 条。合并排除 18 条。该边没有缺对、关节越限、固件限幅或尾部裁除。释放距结束至少还有 33 个后续时隙，录制末尾截断无法解释本批缺口。</p>
<p>余下 6 条中，EP15、19、23 可见张开幅度不足 5°，保留为低置信时刻。EP03 所在连续段只有 9 步，段两侧存在跳变。最终 <b>EP02 和 EP20 有明确张开且进入完整十步窗，共 5 个重叠窗口</b>。绝对开度与单步变化分别检查，跳变阈值 0.20 rad ≈ 11.46°，本轮未放宽。</p>""")
def plan(split):
 vs=[y for y in d.values() if y['split']==split];rows=[]
 for mode,label in zip(['10','8','5','尾10','段10'],['10 步','8 步','5 步','10 步 · 仅原始末尾掩码','10 步 · 连续段尾掩码']):
  w=[y['stats'][mode] for y in vs]
  def ev(j):
   a=[v['event'][j] for v,y in zip(w,vs) if y['clear'][j]]
   return f'{sum(x>0 for x in a)} / {sum(a)}'
  rows.append([label,sum(v['count'] for v in w),sum(v['unique'] for v in w),ev(0),ev(1),sum(v['close'] for v in w),sum(v['opening'] for v in w),sum(v['pad'] for v in w)])
 return table('方案 窗口 唯一标签 闭合条/窗 张开条/窗 闭合变动步 张开变动步 掩码位',rows)
s+=box('02　ABC 可恢复的真实监督',plan('train')+'<details><summary>D 验证与 E 分析分区</summary>D'+plan('validation')+'E'+plan('test')+'</details>'+'''<p>条/窗只计明确关键边所在的示教条数和窗口数。变动步按对应阶段内 J6 单步闭合或张开 ≥3° 去重。窗口越多不代表独立动作越多。8 步比 10 步多 222 窗、186 个唯一标签，回收 EP03。5 步再多 410 窗，未再增加明确张开示教。</p>
<p>每个方案按完整 Episode 内 150～250 ms 的合法相邻边分段，任何无效边都会截断。仅原始自然末尾可掩码时无新增。段尾方案按每个真实连续片段独立结尾，至少保留一步，余位只计屏蔽位置，无伪造目标。它是监督上界，含大量极短上下文。现有 v3 只收录 ≥10 步片段，短片段需从原始候选重建。LeRobot 的 action_is_pad 在损失上排除无效位，但动作后缀注意力仍可能读到占位，需验证屏蔽与损失权重后再采用。本次只计数。</p>''')
s+=box('<span id=windows>03　逐 Episode 七阶段</span>','''<select id=split><option value=train>ABC 训练</option><option value=validation>D 验证</option><option value=test>E 分析</option><option value=all>全部 36 条</option></select><select id=mode><option value=10>10 步</option><option value=8>8 步</option><option value=5>5 步</option><option value=尾10>原始尾掩码</option><option value=段10>分段尾掩码</option></select><select id=type><option value=touch>触及阶段的窗</option><option value=starts>首目标在阶段内</option><option value=inside>全部有效步在阶段内</option><option value=covered>去重动作步</option></select><div id=matrix class=scroll></div>
<p>触及阶段的窗口可重复计入多列。首目标口径可以相加。闭合和张开列为明确关键边的窗口数，问号表示信号不足。最右列为释放边直接命中原因及其连续段长度。缺对、时间异常、越限、跳变和裁边详见 <a href="phases.csv">逐阶段表</a> 与 <a href="../M2-012/audit/edges.csv">逐边记录</a>。</p>
<details><summary>阶段估计规则和关键帧</summary><p>没有人工阶段真值。以最后低位抬起前 45 步内低位 J6 收拢的最后一组显著下降估计闭合中心，找不到时沿用旧中心。前后各两步为闭合，之后至最后低位为保持，随后的抬升以 Z 高于 −55 mm 或 X 达到 307 mm 为界，至框前为搬运。释放从旧开度增量峰前两步至远端保持结束或峰后两步，之后为撤离。其余前段并入接近，包含准备与重复尝试。闭合附近无 ≥3° 下降或释放峰相对先前基线增幅不足 5° 均标为不确定。阈值仅用于诊断，未改动标签。图列依次为闭合 −3、中心、+3，释放 −3、中心、+3、+8，空白表示无配对。</p>'''+''.join(f'<img loading=lazy src="phase{k}.jpg">' for k in range(3))+'</details>')
s+='''<script>const records='''+json.dumps(d,ensure_ascii=False)+''';
const $=k=>document.getElementById(k)
function update(){
 let s='<table><thead><tr>'+['布局·任务','EP','接近','闭合','保持','抬升','搬运','释放','撤离','闭合边','张开边','释放诊断'].map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'
 for(let [n,r] of Object.entries(records)){
 if($('split').value!='all'&&r.split!=$('split').value)continue
 let v=r.stats[$('mode').value],e=r.info[1]
 s+='<tr><td>'+r.layout+' · '+r.code+'</td><td>'+n.slice(-2)+'</td>'+v[$('type').value].map(x=>'<td style="background:rgba(0,138,117,'+Math.min(.32,x/75)+')">'+x+'</td>').join('')+v.event.map((x,i)=>'<td class="'+(r.clear[i]&&x?'good':'warn')+'">'+(r.clear[i]?x:'?')+'</td>').join('')+'<td>#'+e.t+'　'+(e.flags.length?e.flags.join('+'):'有效')+' · '+e.span+' 步</td></tr>'}
 $('matrix').innerHTML=s+'</tbody></table>'
}
for(let k of ['split','mode','type'])$(k).onchange=update
update()</script>'''
s+=box('04　ROI 移动与闭环视觉偏差',"""<a href="ROI.png"><img src="ROI.png"></a>
<p>上排前两张取自同一 EP38 首帧。历史正式框 (560,4,1328,1055) 截去部分底座。M2-011.1 为改善初姿覆盖，将采集框左移 416 px 至 (144,4,1328,1055)，尺寸未变。依据为 m2_002/layout_roi.py、multi_task.py 第 311–313 行和 36 份任务元数据。预检保留旧框校验，原始 JPEG 完整保存。</p>
<p>ABC、D、E 使用同一实际采集框，解码 RGB，等比缩至 256×203 后置入 256 方图，模型再缩放成 512 方图并归一到 [−1,1]。上排历史框为反事实复算。下排取三个分区的合法输入，均经真实 prepare_images。<a href="old.png">EP38 #244 旧框</a> · <a href="current.png">实际框</a> · <a href="visual.json">张量校验</a>。</p>
<p>闭环用 320 方形模拟图，先取第 32 至 287 行再缩到 256×204，最后同样经过 512 预处理。它没有复现实拍的相机外参、背景、人手和球体尺寸。按红色最大连通区粗测，历史、实际、模拟三幅首帧红球中心约为 (134,299)、(295,299)、(255,271)，模拟比实际偏约 49 px。渲染红区约 912 px，实拍约 405 px。仅为视觉差异证据，不能单独解释全部关节错误。</p>""")
def evaluate(tag):
 v=m[tag];rows=[]
 for k,(steps,unique,eps1) in v['coverage'].items():
  get=lambda model:v['scores'][model][k]
  def metric(a):return '—' if not a else f"{a['mae']:.2f} / {a['rmse']:.2f}"
  rows.append([k,len(eps1),f'{steps} / {unique}']+[metric(get(a)) for a in ['hold','velocity','0','1000']])
 return table('阶段 示教数 步/去重 保持 恒速 原始 微调',rows)
v=m['E']['scores']['1000']
s+=box('<span id=metrics>05　逐目标步误差 · MAE / RMSE（°）</span>',note('E 全量 352 窗。按真实目标时隙归阶段，六轴等权。静止为该步实测最大变化 ≤0.25°，与阶段重叠。抓取合并闭合及保持。恒速仅用同连续段的前一步，段首回退为保持。')+evaluate('E')+note('释放只有 9 个唯一动作步，其中可能仅为开合前后状态。不能据此估计完整释放成功率。D 的固定小样本没有释放步。')+'<details><summary>D 原有 18 个验证窗口</summary>'+evaluate('D')+'</details><h3>微调模型 · MAE / 有符号偏差（预测减实测，°）</h3>'+table('阶段 J3 J4 J6',[[k]+[f"{v[k]['axis_mae'][j]:.2f} / {v[k]['bias'][j]:+.2f}" for j in [2,3,5]] for k in m['E']['coverage']])+note('搬运时 J3 误差 8.01°，释放附近 J4 正偏 8.89°。闭合时 J6 偏大 7.17°，释放偏小 5.05°。E 完整窗口中，原始模型最大单步变化 J4 +43.04°，微调为 J2 −17.50°；微调 J3、J4、J6 各自最大绝对变化 13.73°、13.39°、8.69°。'))
def chart(start,y):
 t=f'<svg viewBox="0 0 490 245"><text x="18" y="23" fill="#17415e">EP38　#{start} 起始 · J6 开度（°）</text>'
 for i in range(0,81,20):
  py=210-2*i;t+=f'<path d="M40 {py}H470" stroke="#ddd"/><text x="9" y="{py+5}" font-size="13">{i}</text>'
 for i in range(0,11,2):t+=f'<text x="{27+42*i}" y="234" font-size="13">{start+i}</text>'
 for k,c in [('truth','#00806c'),('0','#c16721'),('1000','#315cc8')]:
  pts=' '.join(f'{40+i*42},{210-x*2}' for i,x in enumerate(y[k]))
  t+=f'<polyline points="{pts}" stroke="{c}" stroke-width="3" fill="none"/>'
 return t+'</svg>'
s+=box('06　夹爪时机与几何有效性','''<b>实测</b>　<span style="color:#c16721">原始</span>　<span style="color:#315cc8">微调</span>　独立动作块，含非评分时段，仅用于观察时机。<div class=pair>'''+''.join(chart(int(k),y) for k,y in m['events'].items())+'''</div>
<p>EP38 #268→269 实测开度从 62.1° 收至 51.3°，模型仅到 61.5°，未来十步都没有收至实测保持水平。#308 开始的块中，实测 #313 张至 57.8°，#316 降至 1.4°，微调预测分别为 53.1°、51.7°。开度峰值不足，也漏掉了随后的迅速闭合。实拍条件给定真实起点，闭环会累积偏差。</p>
<p><b>最近 11.3 mm 不构成有效抓取姿态。</b>闭环第 97 步（19.4 秒），J6 仅 6.53°。参考固定侧和活动侧网格最近顶点距估计球心仅 2.21、10.51 mm，均小于估计半径 22 mm。此时末端网格最低点尚高于桌面 13.33 mm，不能把后来穿桌当作这一刻失败的原因。</p>
<p>第 71 步（14.2 秒）首次出现顶点进入估计球体，第 135 步（27.0 秒）首次出现末端网格穿桌，第 137 步 TCP 低于桌面。共 29 帧末端网格低于桌面，最低 −23.76 mm。闭环最大单步变化为第 5 步 J2 +27.67°。J6 预测范围 −6.61° 至 13.69°，含不合法负开度。初始实测姿态本身也超出部分参考关节限位。</p>
<p>关节沿用 J1～J5 原顺序和 J6 = π−g。EP38 各配对时刻参考 FK 减固件 XYZ 的中位差约 (−2.74,−0.27,+123.68) mm；去中位差后残差中位数 0.55 mm、P95 3.93 mm。存在坐标原点差，不能直接混用，未发现足以证明轴序颠倒的证据。实测闭合附近 #268–275 的参考 TCP 中位点与估计球心水平差约 18.6 mm，且该 TCP 高度约 −9.2 mm。TCP 不能直接当作夹爪接触中心。网格穿透为估计场景下的诊断，未标定实际球心或物理夹持。</p>''')
s+=box('07　语言条件确实进入模型',table('任务 英文指令 色词ID 方向ID 训练次数',[[t['key'],t['language'],t['ids'][2],t['ids'][6],stats['tasks'][t['key']]] for t in z[:6]])+'''<p>独立重载 Step 1000，在 EP38 #244 同图、同姿态、同种子 7014 下，按 01～06 再回到 01 逐次无梯度推理。实际批次为 1×48，10 个有效 token。六组有效序列和词嵌入哈希不同，首尾 01 一致，全部预测与历史记录最大差为 0。没有发现本次路径上的串用或覆盖。<a href="tokens.json">完整 token 与嵌入核验</a></p>
<p>SmolVLA 将语言嵌入同图像、状态一起编码，动作专家能够读取这些条件。训练前向 past_key_values=None、use_cache=False；推理逐例 reset。冻结视觉语言模型及投影层，只有动作专家可适应，不能保证语言成为主要依据。历史训练未保存逐步隐藏层，无法逐步回溯。</p>
<p>复用 M2-014 的三种子对照。接近时换色的平均轨迹差仅 1.86 mm，换种子 17.57 mm。搬运换左右为 23.64 mm，换种子 57.04 mm。出现相对偏移但未可靠指向目标。现有实验未隔离视觉、姿态与人手线索的因果贡献。</p>''')
s+=box('08　建议的下一轮',"""<ol><li><b>先补开合监督。</b>保留现有数据。先用原始时隙离线试算 8 步，保持 10 步对照。5 步只剩 1 秒，没有多恢复明确释放示教。暂不直接追加至 3000 步。</li>
<li><b>改善视觉和状态分布。</b>建议试补 12 条成功示教，01～06 各 2 条。A 做 01/02 和 03/04，B 做 03/04 和 05/06，C 做 05/06 和 01/02。同一颜色左右成对，尽量匹配初始布置和姿态，减少手遮挡。优先原来无明确十步释放覆盖的 02、03、05、06。每条核对真实 J6 收拢、保持、张开，并检查关键边确实被连续窗口覆盖。先检查相机时序和快速开合采样，不能用停顿替代缺失开合。</li>
<li><b>校准夹爪与接触环境。</b>先对齐相机、球径、桌高和指尖中心，再引入最小接触、摩擦、关节限位与桌面约束。首要验证能否排除穿透和抓空。保留 ABC 训练、D 验证、E 既有分析，F 未见布局另留至少 6 条，每任务 1 条用于全新最终评估，不参与选择。以上为建议，未启动采集。</li></ol>
<a href="metrics.json">分阶段与几何数据</a>　<a href="phases.json">逐条判定</a>　<a href="../M2-014/geometry.json">连续几何记录</a>""")
(B/'index.html').write_text(s+'</main></html>')
