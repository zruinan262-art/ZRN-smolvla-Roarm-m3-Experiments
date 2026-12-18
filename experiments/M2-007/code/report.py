from data import *
import base64
a=read(D/'analysis.json')
v=read(D/'verified.json')
p=read(D/'processor.json')
assert v['readback']==407 and p['slot_starts']==slot[windows(50)].tolist()
assert a['n_edges']==407 and a['urdf_out_targets']==45 and a['firmware_out_targets']==4
limits=np.array([j['urdf_limits_rad'] for j in a['axes']])
outside=((q<limits[:,0]-1e-8)|(q>limits[:,1]+1e-8)).any(axis=1)
alert=outside|(q[:,2]<-1e-8)
allowed={}
for h in (1,5,10,50):
    allowed[str(h)]=[dict(index=int(np.searchsorted(src,i)),slot=int(slot[i]),within_reference=bool(not alert[i:i+h+1].any() and abs(delta[i:i+h]).max()<=.2)) for i in windows(h)]
    assert sum(x['within_reference'] for x in allowed[str(h)])==a['blocks'][str(h)]['fully_within_reference_limits']
dump('window_index.json',dict(kind='DERIVED_ACTION',index='zero-based LeRobot row',horizons=allowed,hardware_approved=False))
dump('DERIVED_ACTION/provenance.json',dict(source=str(R),source_sha256=a['input_sha256'],kind='DERIVED_ACTION',action_source='next measured position q(t+1), not a commanded target',units='radians',axes=NAMES,gripper='opening = pi - wire.g',training_eligible=False,hardware_approved=False,adapter='LOCKED',time_reference='../actions.jsonl',windows='../window_index.json',time_filter_ms=[150,250],review='../index.html'))
names=['底座','肩部','肘部','腕俯仰','腕旋转','夹爪开度']
table=''.join(f"""<tr><th>J{i+1}　{names[i]}</th><td>{x['min_deg']:.3f} ～ {x['max_deg']:.3f}</td><td>{x['positive']} / {x['negative']}</td><td>{x['step_p95_deg']:.3f}</td><td>{x['urdf_out_targets']}</td><td>{x['firmware_out_targets']}</td></tr>""" for i,x in enumerate(a['axes']))
brief="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>M2-007 · 六轴候选动作验证</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f2f6fa;color:#152e47;font:16px/1.7 'Microsoft YaHei',sans-serif;font-variant-numeric:tabular-nums}main{width:min(1180px,96%);margin:24px auto}header,section{padding:24px 30px;margin-bottom:16px;background:white;border-radius:14px}header{background:#12334a;color:white}small{letter-spacing:1px;color:#80e4ce}h1,h2,p{margin:.32em 0}h1{font-size:clamp(24px,3.2vw,36px)}h2{font-size:21px}b{color:#007568}a{color:#085f94}img{width:100%;display:block}table{width:100%;border-collapse:collapse;white-space:nowrap;font-size:15px}td,th{padding:7px;text-align:right;border-bottom:1px solid #dfe8ed}th:first-child,td:first-child{text-align:left}thead{background:#edf5f6}section{overflow:auto}nav{display:flex;gap:20px;flex-wrap:wrap;margin-top:10px}button,select{font:inherit;border:1px solid #bbd2dc;background:#f5fafb;border-radius:6px;color:#164365;padding:3px 9px}input{width:100%;accent-color:#007568}#pos{font-weight:bold}#status{color:#86511a}.quiet{color:#48647a;font-size:14px}.warn{border-left:5px solid #d98742}.chart{padding:0;overflow:hidden}@media(max-width:700px){section,header{padding:14px}table{font-size:13px}}@media print{section,header{break-inside:avoid}nav,button,input{display:none}}
</style><main>
<header><small>M2-007　 /　 DERIVED_ACTION　 /　 M2-006-R2</small>
<h1>六轴绝对位置可用于训练接口验证</h1>
<p>479 组空载观测生成 407 行候选数据，分为 34 段。8 个完整的 50 步窗口通过 CPU 预处理，只来自两段轨迹。数据不具备抓取策略训练资格。</p></header>
<section class="chart"><img alt="六轴观测、下一步位置、第五步位置和相邻增量对比曲线" src="data:image/png;base64,@PNG"></section>
<section><h2>逐点核对六轴变化</h2><div class="quiet">拖动滑块查看一个观测时刻。B 列只在整个未来窗口连续时显示，表中单位为度。图中的绿线固定展示第 5 步。</div>
<nav><button id="back">上一组</button><button id="next">下一组</button><select id="h"><option>5</option><option>10</option><option>50</option></select><span>步后</span><button id="long">看完整 50 步窗口</button><button id="gap">看缺槽</button><button id="clip">看肘部限幅</button></nav>
<input id="seek" type="range" min="0" max="478" value="18" aria-label="观测序号"><div id="pos"></div><div id="status"></div>
<table><thead><tr><th>关节</th><th>实测 q</th><th>A 下一步</th><th id="bhead"></th><th>C 增量</th></tr></thead><tbody id="body"></tbody></table></section>
<section><h2>标签如何进入 SmolVLA</h2>
<p><b>A　下一步绝对位置</b>　把图像和 q(t) 配到 q(t+1)，写入 LeRobot 的六维 action。逐行核对图像、状态和动作，407 行一致。A 是由后续实测位置推导的候选值，不能证明当时存在相同的控制目标。</p>
<p><b>B　多步绝对位置</b>　沿 A 的行索引取未来序列，从 q(t+1) 到 q(t+H)。不跨片段，不用补齐值。已有配置按索引 0～49 读取，单行仍保留六维。下表按 5 Hz 名义频率换算。</p>
<table><thead><tr><th>步数</th><th>名义时长</th><th>完整窗口数</th><th>满足参考筛查</th></tr></thead><tbody>@BLOCK</tbody></table>
<p class="quiet">50 步的实际跨度为 9.9999～10.0080 秒。8 个窗口相互重叠，最多只取 2 个不重叠窗口。满足参考筛查的 3 个窗口从原槽 19、20、21 开始，同属一个片段。建议以槽 19 做单批次接口检查。5 步适合短时分析，改动模型块长需单独验证。</p>
<p><b>C　相邻增量</b>　Δq = q(t+1) − q(t)，单位 rad/步。407 对均可用当前状态加增量还原。C 适合分析运动幅度。作为绝对目标使用会改变物理含义，连续累加还会传播误差。当前模型配置未开启增量动作。</p>
<p>本地 RoArm SmolVLA 的 CPU 预处理使用候选集均值和标准差。前视图转为 camera1，形状为 1×3×256×256，状态为 1×6，动作为 1×50×6，补齐掩码全假。未加载策略权重，未执行模型前向、反向或优化器更新。</p></section>
<section><h2>间隔与运动分段</h2>
<p>96.91 秒内有 485 个时段。槽 9、155、156、424、466 缺查询，484 缺配对图像。479 组有效观测的最大主机配对差为 83.24 ms，物理曝光同步精度未知。</p>
<p>相邻观测有 478 对。先排除 4 处跨缺槽连接，末端缺帧不产生新连接。再排除 67 处相机间隔异常。要求槽号连续，且发送、接收、图像三个时间差均为 150～250 ms。该窗口按名义 200 ms 上下 25% 选取。保留 407 对，孤立观测仍留在原数据中。</p>
<p>六轴中最大单步变化不超过 0.25° 计近静止，约为 3 个编码器步距。共 41 段、103 步、20.60 秒。其余运动共 50 段、304 步、60.81 秒。异常间隔单列，未插值。LeRobot 内部采用规则 5 Hz 索引，原始纳秒时间另存。</p></section>
<section><h2>角度与方向核对</h2>
<table><thead><tr><th>关节</th><th>实测范围 °</th><th>正 / 负步数</th><th>绝对增量 P95 °</th><th>目标超 URDF</th><th>固件限幅</th></tr></thead><tbody>@AXES</tbody></table>
<p>479 组原始报文按 b、s、e、t、r、g 排列，存储单位 rad。J1～J5 沿用固件关节角正向。相对编码器计数，底座和腕旋转取反，肩部主舵机、肘部和腕俯仰同向。J6 仅转换一次，开度 = π − g，值增大表示张开。按归档源码和实测记录核对，未做实机方向标定。</p>
<p class="quiet">参考 RoArm-M3_module.h 的 calculateRadByFeedback 和关节控制函数、项目 protocol.physical 及 joint_audit。正负步数不含零变化。J5 实测跨度仅 0.35°，不能据此推断大范围腕旋转能力。</p></section>
<section class="warn"><h2>候选值不能直接控制机械臂</h2>
<p>45 个目标超出项目 URDF 参考范围，其中肘部高于 2.95 rad 有 39 个，夹爪开度低于 0 有 6 个。另有 4 个肘部负角目标会在归档固件中被限幅。仅有角度映射不代表可执行。55 步的最大轴变化超过项目先导阈值 0.20 rad。表中参考筛查要求起止状态都符合 URDF 和固件范围，且每步不超过该阈值；仅供离线分析。</p>
<p>单条空载轨迹缺少抓取、接触、成功判据和独立验证集。所有标签均为 DERIVED_ACTION，未裁剪，未作为设备下发记录。Action Adapter 保持 LOCKED。</p></section>
<section><h2>结果文件</h2><nav><a href="six_axes.png">六轴大图</a><a href="intervals.csv">间隔明细</a><a href="segments.csv">分段清单</a><a href="actions.jsonl">A 与 C</a><a href="blocks.jsonl">B 序列</a><a href="window_index.json">可用窗口</a><a href="DERIVED_ACTION/provenance.json">数据来源</a><a href="verified.json">回读校验</a><a href="processor.json">预处理结果</a></nav></section></main>
<script>
const rows=@DATA,names=@NAMES,el=id=>document.getElementById(id),seek=el("seek"),h=el("h");
function show(){
 const i=+seek.value,k=+h.value,r=rows[i],a=r.n>0?rows[i+1]:null,b=r.n>=k?rows[i+k]:null;
 el("pos").textContent="第 "+(i+1)+" / 479 组　原槽 "+r.s+"　"+r.t.toFixed(3)+" 秒　"+r.label;
 el("status").textContent=(r.warn||"")+(b?"":"　连续后续步数为 "+r.n+"，所选窗口不足");
 el("bhead").textContent="B 第 "+k+" 步";
 const num=x=>x==null?"—":(Math.abs(x)<.0005?0:x).toFixed(3);
 el("body").innerHTML=names.map((name,j)=>"<tr><th>J"+(j+1)+"　"+name+"</th>"+[r.q[j],a&&a.q[j],b&&b.q[j],a&&a.q[j]-r.q[j]].map(x=>"<td>"+num(x)+"</td>").join("")+"</tr>").join("");
}
function jump(s){seek.value=rows.findIndex(r=>r.s===s);show()}
el("long").onclick=()=>{h.value=50;jump(19)};el("gap").onclick=()=>jump(8);el("clip").onclick=()=>jump(346);
el("back").onclick=()=>{seek.stepDown();show()};el("next").onclick=()=>{seek.stepUp();show()};seek.oninput=h.onchange=show;show()
</script></html>"""
n=np.zeros(len(q),int)
for g in groups:n[g]=g[-1]-g
data=[]
for i in range(len(q)):
    warn=[]
    if n[i]:
        if outside[i+1]:warn.append('下一步超出 URDF 范围')
        if q[i+1,2]<-1e-8:warn.append('下一步肘部角将被固件限幅')
        if abs(delta[i]).max()>.20:warn.append('增量超过 0.20 rad')
    data.append(dict(s=int(slot[i]),q=deg[i].tolist(),t=(times[i,1]-read(R/'summary.json')['start_ns'])/1e9,n=int(n[i]),warn='　'.join(warn),
       label=('近静止' if still[i] else '运动') if n[i] else ('末帧' if i==len(q)-1 else '跨缺槽' if slot[i+1]!=slot[i]+1 else '间隔异常')))
block=''.join(f"<tr><th>{k}</th><td>{int(k)/5:g} 秒</td><td>{s['count']}</td><td>{s['fully_within_reference_limits']}</td></tr>" for k,s in a['blocks'].items())
html=brief.replace('@BLOCK',block).replace('@AXES',table).replace('@NAMES',json.dumps(names,ensure_ascii=False)).replace('@DATA',json.dumps(data,ensure_ascii=False)).replace('@PNG',base64.b64encode((D/'six_axes.png').read_bytes()).decode())
(D/'index.html').write_text(html)
