"use strict";
const D=JSON.parse(document.getElementById('payload').textContent),V=D.video,C=D.coverage;
const $=id=>document.getElementById(id),all=q=>[...document.querySelectorAll(q)],put=(id,v)=>$(id).textContent=v;
const axes=['J1 底座','J2 肩','J3 肘','J4 腕俯仰','J5 腕旋转','J6 夹爪'],col=['#182f42','#aa5522','#087e69','#6482bf'];
const fmt=(x,n=4)=>Number.isFinite(x)?x.toFixed(n):'—',sum=a=>a.reduce((x,y)=>x+y,0),vec=a=>a.map(v=>fmt(v));
function el(tag,label='',cls=''){const a=document.createElement(tag);a.textContent=label;if(cls)a.className=cls;return a}
function option(sel,v,label){$(sel).add(new Option(label,v))}
function on(id,fn){$(id).addEventListener('click',fn)}
function stats(id,fields){$(id).replaceChildren(...fields.map(([name,n,desc,w])=>{const d=el('div','','num'+(w?' warn':''));d.append(el('span',name),el('b',n),el('small',desc));return d}))}
function six(id,items){$(id).replaceChildren(...items.map(([n,v])=>{const d=el('div');d.append(el('span',n),el('b',v));return d}))}
function table(names,rows,selected=-1){const wrap=el('div','','scroll'),t=el('table'),h=t.createTHead().insertRow(),body=t.createTBody();names.forEach(n=>h.append(el('th',n)));
 rows.forEach((r,i)=>{const tr=body.insertRow();if(i===selected)tr.className='highlight';r.forEach(v=>tr.insertCell().textContent=v)});wrap.append(t);return wrap}
function list(rows){const a=el('ul','','traceNotes');a.append(...rows.map(r=>el('li',r)));return a}
function linelegend(id,rows){$(id).replaceChildren(...rows.map(([text,color])=>{const d=el('span',text),i=el('i');i.style.backgroundColor=color;d.prepend(i);return d}))}
all('[data-link]').forEach(a=>a.href=D.links[a.dataset.link]);
for(const name of ['historyAxis','traceAxis','cmpJoint']){axes.forEach((a,k)=>option(name,k,a));$(name).value=5}
const SVG='http://www.w3.org/2000/svg';
function tag(name,attrs,text=''){const node=document.createElementNS(SVG,name);for(const [key,value] of Object.entries(attrs))node.setAttribute(key,value);if(text)node.textContent=text;return node}
function plot(id,series,extent,at=null,dots=false,hatch=null){
 const compact=innerWidth<680,W=Math.max(295,$(id).clientWidth||960),H=compact?205:(dots?185:256),l=55,r=13,top=15,b=31,w=W-l-r,h=H-top-b;
 const svg=tag('svg',{viewBox:'0 0 '+W+' '+H,role:'img','aria-label':$(id).getAttribute('aria-label')||'按时间排列的数值'});
 const vals=series.flatMap(s=>s.y).filter(Number.isFinite);
 if(!vals.length){put(id,'暂无实测点');return}
 const mn=Math.min(...vals),mx=Math.max(...vals),pad=Math.max((mx-mn)*.12,.0005);
 const X=t=>l+w*t/Math.max(.000001,extent),Y=q=>top+(mx+pad-q)/(mx-mn+2*pad)*h;
 if(hatch!=null){
  svg.append(tag('rect',{x:X(hatch),y:top,height:h,width:W-r-X(hatch),fill:'#fff3de'}));
  svg.append(tag('text',{x:(X(hatch)+W-r)/2,y:top+18,'text-anchor':'middle'},compact?'缺录':'无连续反馈'));
 }
 for(let n=0;n<=4;n++){const y=top+n*h/4;svg.append(tag('line',{x1:l,y1:y,x2:W-r,y2:y,stroke:'#dee8e6'}));
 svg.append(tag('text',{x:l-8,y:y+4,'text-anchor':'end'},fmt(mx+pad-n*(mx-mn+2*pad)/4,mx-mn>.2?2:3)))}
 let n=compact?3:6;
 for(let i=0;i<=n;i++)svg.append(tag('text',{x:X(extent*i/n),y:top+h+21,'text-anchor':i===0?'start':i===n?'end':'middle'},fmt(extent*i/n,extent>10?0:2)+' s'));
 for(const s of series){
  if(dots||s.y.length===1){const g=tag('g',{fill:s.color,opacity:'.85'});s.y.forEach((v,i)=>g.append(tag('circle',{cx:X(s.x[i]),cy:Y(v),r:dots?1.65:3.5})));svg.append(g)}
  else svg.append(tag('polyline',{points:s.y.map((v,i)=>X(s.x[i])+','+Y(v)).join(' '),fill:'none',stroke:s.color,'stroke-width':s.thin?1.65:2.4,'stroke-linejoin':'round','stroke-linecap':'round','stroke-dasharray':s.dash||'none'}));
 }
 if(at!==null){let line=tag('line',{id:id+'Marker',x1:X(at),x2:X(at),y1:top,y2:top+h,stroke:'#9a421d','stroke-width':1.5,'stroke-dasharray':'4,3'});svg.append(line);
   line.dataset.l=l;line.dataset.factor=w/Math.max(.000001,extent)}
 $(id).replaceChildren(svg);
}
function moveMarker(id,t){const m=$(id+'Marker');if(!m)return;const x=+m.dataset.l+t*m.dataset.factor;m.setAttribute('x1',x);m.setAttribute('x2',x)}
function go(tab){
 if(!$(tab)||!$(tab).classList.contains('page'))tab='review';
 stopAuto();pauseHistory();all('.page').forEach(p=>p.hidden=p.id!==tab);all('[data-tab]').forEach(b=>b.setAttribute('aria-pressed',String(tab===b.dataset.tab)));
 if(tab==='review')drawHistory();if(tab==='trace')drawTrace();if(tab==='compare'&&cmp)drawComparison();
 if(tab==='train')metricsPanel();
}
all('[data-tab]').forEach(b=>b.onclick=()=>{go(b.dataset.tab);location.hash=b.dataset.tab});
addEventListener('hashchange',()=>go(location.hash.slice(1)));
let resizeTimer;addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>{if(!$('review').hidden)drawHistory();if(!$('trace').hidden)drawTrace();if(!$('compare').hidden&&cmp)drawComparison()},100)});
stats('numbers',[['完整示范','0 / 1','主场次可训练回合 0 条',true],['相机记录','10,382 帧','19.40 Hz · 相机时钟'],['六轴反馈','532 组','0.96 Hz · WSL 接收'],['人工结果','用户确认成功','自主成功率未测试']]);
$('coverage').src=D.links.coverage;
const phoneStart=C.phone_start_offset_s,end=phoneStart+V.phone_s;
let time=phoneStart+130,playing=false,lastFrame=0,anim=0;
const cam=$('cam'),phone=$('phone');
let h264=!!V.mp4 && !!cam.canPlayType('video/mp4; codecs="avc1.42E01E"');
let full=h264||!!V.webm;
$('seek').max=end;
$('videoFile').href=V.mp4||D.links.clip;
if(!V.mp4)put('videoFile','旧版特写 MP4');
function fitMovie(m,second,available,msg,force){
 const ok=available&&!m.error;
 $(m.id+'Empty').hidden=ok; m.style.visibility=ok?'visible':'hidden';
 if(!ok){put(m.id+'Empty',available?'此浏览器无法解码，可打开本地视频':msg);if(!m.paused)m.pause();return}
 if(m.readyState>=1&&(force||Math.abs(m.currentTime-second)>.22))m.currentTime=Math.max(0,Math.min(second,m.duration-.01));
 if(playing&&m.paused&&m.readyState>=1){m.playbackRate=+$('rate').value;m.play().catch(()=>{})}
}
function seek(t,force=true){
 time=Math.max(0,Math.min(end,t));$('seek').value=time;
 const ms=Math.round(time*1000)+((13*60+33)*60+58)*1000+907;
 put('wall',new Date(ms).toISOString().slice(11,23));put('relative',fmt(time,2)+' s');
 const active=V.gap_slates.some(g=>time>=g[0]&&time<g[1]);
 const cv=full?time:time-V.clip_start;
 fitMovie(cam,cv,cv>=0&&time<=V.camera_s&&!active,active?'此处缺帧':time>V.camera_s?'相机已停录 · 此处没有画面':'浏览器只支持后段 WebM 剪辑',force);
 fitMovie(phone,time-phoneStart,time>=phoneStart,'手机录屏尚未开始',force);
 const key=V.keys.find(k=>k[0]<=time-phoneStart&&k[1]>=time-phoneStart);
 put('keyText',time<phoneStart?'手机意图未记录':key?'按键 #'+key[2]+'　'+key[3]+'　·　无六轴目标':'此刻无可见按键　·　无六轴目标');
 let n=V.states.length-1;while(n>=0&&V.states[n][0]>time)n--;
 const obs=n>=0&&time<=V.states.at(-1)[0]?V.states[n]:null;
 put('stateText',obs?'反馈 #'+n+'　距光标 '+fmt((time-obs[0])*1000,0)+' ms　·　最近图像接收偏差 '+fmt(obs[2],1)+' ms':'无连续反馈，关节值留空');
 six('qValues',axes.map((a,j)=>[a,obs?fmt(obs[1][j]):'—']));moveMarker('historyPlot',time);
}
function drawHistory(){const j=+$('historyAxis').value;plot('historyPlot',[{x:V.states.map(q=>q[0]),y:V.states.map(q=>q[1][j]),color:col[2]}],end,time,true,V.camera_s)}
function pauseHistory(){playing=false;cancelAnimationFrame(anim);cam.pause();phone.pause();put('play','播放')}
function tick(now){if(!playing)return;if(now-lastFrame>62){seek(time+(now-lastFrame)*.001*(+$('rate').value),false);lastFrame=now}
 if(time>=end){pauseHistory();return}anim=requestAnimationFrame(tick)}
on('play',()=>{if(playing){pauseHistory();return}if(time>=end)time=0;playing=true;lastFrame=performance.now();put('play','暂停');seek(time);anim=requestAnimationFrame(tick)});
$('seek').oninput=()=>{pauseHistory();seek(+$('seek').value)};
$('rate').onchange=()=>{cam.playbackRate=phone.playbackRate=+$('rate').value};
$('historyAxis').onchange=drawHistory;
all('[data-seek]').forEach(b=>b.onclick=()=>{pauseHistory();seek({start:0,observed:phoneStart+130,cut:V.camera_s+.01,grip:C.estimated_key_105_128_s[0]+.14,release:C.estimated_key_105_128_s[1]+.14}[b.dataset.seek])});
for(const m of [cam,phone]){m.onloadedmetadata=()=>seek(time);m.onerror=()=>{if(m===cam&&h264&&V.webm){h264=false;cam.src=V.webm}else if(m===cam&&full){full=false;cam.src=V.clip}else seek(time)}}
cam.src=h264?V.mp4:full?V.webm:V.clip;
phone.src=phone.canPlayType('video/webm; codecs="vp9"')?V.keys_webm:V.keys_mp4;
seek(time);

const steps=['指令原文','分词与掩码','图像与状态','动作块','反归一化','安全检查','锁定记录'];
let trace=D.traces[0],stage=0,autoplay=null,busy=false;
put('mode',D.serving?'REPLAY · 本机离线推理':'仅浏览历史记录');
$('instruction').value=D.task;option('version','history','第三方迁移基线 · 历史帧');
if(D.run)for(const n of D.run.checkpoints)option('version',String(n),'step '+n+' · 验证集');
function hint(){
 const text=$('instruction').value.trim(),historical=$('version').value==='history';
 const changed=!trace||text!==trace.task;
 $('infer').disabled=!D.serving||busy||!text||!!(historical&&D.run);
 put('traceHint',busy?'正在读取本地权重并生成预测。输入与日志均保存在本机。':
 historical&&D.run?'仅浏览历史记录。当前重算范围仅限已选择的验证集与训练版本。':
 !D.serving?(changed?'仅浏览历史记录。输入已变更，下方仍为原指令的历史输出，未重新推理。':'仅浏览历史记录。5 组真实观测使用本地第三方权重重新预检，未进行微调。'):
 changed?'请按「重新推理」取得所选文本和版本的结果。':'本页只读本地模型与存档，不连接设备。');
}
function choose(){
 stopAuto();
 trace=$('version').value==='history'?D.traces.find(t=>t.sample_id===$('sample').value):null;
 stage=0;$('horizon').value=0;hint();drawTrace();
}
function sampleOptions(){
 $('sample').replaceChildren();
 if($('version').value==='history')D.traces.forEach(r=>option('sample',r.sample_id,r.time+' · #'+r.sample_id));
 else D.run.samples.forEach(r=>option('sample',r.id,r.label));
 choose();
}
$('instruction').oninput=hint;$('sample').onchange=choose;$('version').onchange=sampleOptions;
on('infer',async()=>{
 if(!D.serving||busy||$('infer').disabled)return;
 stopAuto();busy=true;
 for(const n of ['instruction','sample','version'])$(n).disabled=true;
 hint();
 try{
  const resp=await fetch('/infer',{method:'POST',headers:{'Content-Type':'application/json','X-Replay':'local'},
   body:JSON.stringify({sample:$('sample').value,step:$('version').value==='history'?null:+$('version').value,task:$('instruction').value.trim()})});
  if(!resp.ok)throw Error('推理未完成，检查完整本地权重和已通过验收的验证数据。');
  const r=await resp.json();if(r.action_adapter!=='LOCKED'||r.dispatch!=='NOT_SENT'||r.actuator_commands!==0)throw Error('日志来源未通过核验');
  trace=r;stage=0;drawTrace();
 }catch(e){trace=null;drawTrace();put('traceHint','本地推理不可用，请查看历史记录。'+e.message)}
 finally{busy=false;for(const n of ['instruction','sample','version'])$(n).disabled=false;if(trace)hint();else $('infer').disabled=false}
});
steps.forEach((s,i)=>{const b=el('button');b.append(el('small','0'+(i+1)),el('span',s));b.onclick=()=>{stopAuto();stage=i;stepBody()};$('steps').append(b)});
function stopAuto(){clearInterval(autoplay);autoplay=null;put('auto','自动回放')}
on('previous',()=>{stopAuto();stage=Math.max(stage-1,0);stepBody()});
on('next',()=>{stopAuto();stage=Math.min(stage+1,6);stepBody()});
on('auto',()=>{if(autoplay){stopAuto();return}if(stage===6)stage=0;put('auto','暂停回放');stepBody();
 autoplay=setInterval(()=>{if(stage<6)stage++;stepBody();if(stage===6)stopAuto()},2300)});
function stepBody(){
 const t=trace,body=$('traceBody');body.replaceChildren();
 $('previous').disabled=!t||stage===0;$('next').disabled=!t||stage===6;$('auto').disabled=!t;
 [...$('steps').children].forEach((b,i)=>{b.disabled=!t;b.className=i<stage?'past':'';b.setAttribute('aria-pressed',String(i===stage))});
 if(!t){put('stageTitle','等待所选版本的离线预测');put('traceFoot','');put('stageTime','');return}
 const a=t.timing,chk=t.checks,real=t.mode==='VALIDATION_ONLY';
 const times=[a.text_ms,a.tokenize_and_normalize_ms,a.observation_ms+a.check_images_ms,a.model_ms,a.unnormalize_ms,a.checks_ms,null];
 put('stageTitle',steps[stage]);put('stageTime',stage===6?'记录写盘耗时未计入':fmt(times[stage],3)+' ms');
 put('traceFoot',t.sample_id+'　·　'+t.time+'　·　'+(real?'验证集 step '+t.training_step:'迁移基线 '+t.checkpoint.slice(0,9))+'　·　图像 SHA256 '+t.image_sha256.slice(0,16)+'…');
 if(stage===0){
  body.append(el('div',t.task,'quote'),el('p','上述文字与这一次预测绑定。单任务的左筐示范不能证明模型理解左右选择。'));
 }else if(stage===1){
  const tokens=el('div','','tokenGrid');
  t.tokens.forEach((s,i)=>{let b=el('div',s,t.attention_mask[i]?'':'pad');b.append(el('small',t.instruction_token_ids[i]+' · '+t.attention_mask[i]));tokens.append(b)});
  body.append(el('p','实际 token ID · 注意力掩码　1 × '+t.tokens.length+'　有效 '+sum(t.attention_mask)+' 项。本步计时包含数据归一化。','hint'),tokens);
 }else if(stage===2){
  const box=el('div','','picture');
  for(const [caption,url] of [['CAM-001 · 全幅 1920 × 1080',t.archive],['前视 ROI · RGB 256 × 256',t.processed]]){
   const f=el('figure'),im=el('img');im.alt=caption;im.src=url;f.append(im,el('figcaption',caption));box.append(f)}
  body.append(box,el('p',t.input_shape.join(' × ')+' → '+t.model_image_shape.join(' × ')+'　·　只提供 camera1，掩码 '+JSON.stringify(t.camera_masks)+'　·　无腕部相机。'),
   table(['状态',...axes],[['wire · rad',...vec(t.raw_state)],['S · rad',...vec(t.state)],['归一化',...vec(t.normalized_state)]]),
   el('div','J6 开度取 π − g，仅转换一次。图像与反馈接收差或年龄 '+fmt(t.image_age_at_last_input_ms,2)+' / '+fmt(t.state_age_at_last_input_ms,2)+' ms。'+t.state_age_basis,'footnote'));
 }else if(stage===3||stage===4){
  const norm=stage===3,y=norm?t.normalized_chunk:t.dataset_chunk;
  body.append(el('p',(norm?'模型输出 · 归一化值':'反归一化 · '+t.physical_domain)+'　'+t.output_shape.join(' × ')),
    el('div','初始噪声 '+t.noise_shape.join(' × ')+'　·　种子 '+t.seed+'　·　去噪 '+t.denoising_steps+' 次　·　噪声 SHA256 '+t.noise_sha256.slice(0,16)+'…','footnote'),
    table(['k',...axes],y.map((r,i)=>[String(i),...vec(r)]),+$('horizon').value));
 }else if(stage===5){
  body.append(el('div','拒绝输出到实机 · '+chk.decision+'  ·  数值未剪裁','note'),
   list(['动作映射　'+t.physical_domain,'碰撞　'+chk.collision,'停止条件　'+chk.stop,'时效　'+chk.freshness+'。推送未发生。']),
   table(['数值假设筛查',...axes],[['超 URDF 范围点数',...chk.urdf_numeric_hypothesis_outside],['最大相邻变化率',...vec(chk.speed_numeric_hypothesis_max)],['高于 0.1 的区间',...chk.speed_above_0_1_count]]),
   el('p','变化率仅按名义频率换算。0.1 为诊断参考值，未经现场认证。跨型号物理含义未核实，数值在范围内也不能作为放行依据。','footnote'));
 }else{
  body.append(el('div','已拒绝　·　Action Adapter 锁定　·　实际发送 0 次','note'),
   list(['仅存档模型输出和检查结果，未接入控制链。','推送耗时无实测。未获得回执，未评估实机自主成功率。','状态与图像来自既有记录，不能用于实时运动。']),
   el('div','日志记录时间 '+t.wall_clock_utc,'footnote'));
 }
}
function drawTrace(){
 stepBody();$('traceChart').parentElement.hidden=!trace;
 if(!trace)return;
 const t=trace,j=+$('traceAxis').value,k=+$('horizon').value;
 put('axisUnits',t.physical_domain);
 const y=t.dataset_chunk.map(p=>p[j]),x=y.map((_,i)=>i/t.fps);
 plot('traceChart',[{x,y,color:col[2]}],x.at(-1),x[k]);
 put('kLabel','k = '+k);put('future','+'+fmt(x[k],2)+' 秒');
 $('actionTable').replaceChildren(table(['k = '+k,...axes],[['归一化',...vec(t.normalized_chunk[k])],['反归一化',...vec(t.dataset_chunk[k])]]));
 const dt=t.timing.end_to_end_ms/1000,budget=t.n_action_steps/t.fps;
 put('traceBudget','推理 '+fmt(t.timing.model_ms/1000,3)+' 秒　·　端到端 '+fmt(dt,3)+' 秒　·　名义预算 '+t.n_action_steps+' ÷ '+t.fps+' = '+fmt(budget,2)+' 秒。'+(dt>budget?'已超出可用时间。':'不具备控制许可。')+' 实际推送 0 次。');
 $('traceRaw').hidden=t.log.startsWith('/mnt/');if(!$('traceRaw').hidden)$('traceRaw').href=t.log;
 if($('traceRaw').hidden)put('traceFoot',$('traceFoot').textContent+'　·　'+t.log)
}
$('horizon').oninput=drawTrace;$('traceAxis').onchange=drawTrace;
sampleOptions();

let cmp=null;
function cmpCheck(d){
 const valid=(x)=>typeof x==='number'&&Number.isFinite(x)&&Math.abs(x)<1e8;
 const row=r=>Array.isArray(r)&&r.length===6&&r.every(valid);
 if(d?.schema!=='m3s.compare.v1'||!['OFFLINE_PREDICTION','SYNTHETIC_TEST'].includes(d.source))throw Error('未知来源或格式');
 if(![d.sample_id,d.task,d.phase].every(s=>typeof s==='string'&&s.trim()&&s.length<1501)||!valid(d.fps)||d.fps<.001||d.fps>10000||!Array.isArray(d.units)||d.units.length!==6||!d.units.every(u=>typeof u==='string'&&u.trim()&&u.length<32))throw Error('缺少样本、任务、相位、单位或频率');
 const n=d.target?.length,mat=x=>Array.isArray(x)&&x.length===n&&x.every(row);
 if(!n||n>5000||!mat(d.target)||('state' in d&&!row(d.state))||('feedback' in d&&!mat(d.feedback)))throw Error('请核对实测数据的长度、六轴和有限值');
 if(!Array.isArray(d.checkpoints)||d.checkpoints.length<2||d.checkpoints[0]?.step!==0||!d.checkpoints.every((x,i)=>Number.isSafeInteger(x.step)&&(!i||x.step>d.checkpoints[i-1].step)&&mat(x.pred)))throw Error('训练步数须从 0 递增，预测与示教形状须相同');
 if('dt_s' in d&&(!Array.isArray(d.dt_s)||d.dt_s.length!==n||d.dt_s[0]!==0||!d.dt_s.every((x,i)=>valid(x)&&(!i||x>d.dt_s[i-1]))))throw Error('实测时间有误');
}
function setCmp(d,example=null){
 cmpCheck(d);cmp=d;
 const synth=d.source==='SYNTHETIC_TEST';
 $('plotArea').hidden=false;$('emptyCompare').hidden=true;$('resetCompare').hidden=false;
 $('exampleFile').hidden=example===null;$('phases').hidden=example===null;
 if(example!==null)$('exampleFile').href=D.demos[example].file;
 put('source',synth?'SYNTHETIC_TEST · 未训练':'OFFLINE_PREDICTION · 文件声明');
 $('source').className='tag'+(synth?' amber':'');
 put('compareStatus',(synth?'合成曲线仅用于交互验收，不代表训练效果。':'外部导入，仅检验数据结构与数值。请另核原图、基座和噪声哈希。')+'　'+d.task);
 put('cmpTitle',d.phase+'　·　'+d.target.length+' 个有效步');
 all('#phases button').forEach((b,i)=>b.setAttribute('aria-pressed',String(example===i)));
 $('cmpVersion').replaceChildren();d.checkpoints.slice(1).forEach((v,i)=>option('cmpVersion',String(i+1),'step '+v.step));
 $('cmpFuture').max=d.target.length-1;$('cmpFuture').value=0;drawComparison();
}
function drawComparison(){
 if(!cmp)return;
 const d=cmp,v=+$('cmpVersion').value,j=+$('cmpJoint').value,k=+$('cmpFuture').value;
 const pred=d.checkpoints[v].pred,init=d.checkpoints[0].pred;
 const x=d.dt_s||d.target.map((_,i)=>i/d.fps);
 const data=[d.target,init,pred],names=['示教目标','step 0','step '+d.checkpoints[v].step];
 if(d.feedback){data.push(d.feedback);names.push('实测反馈')}
 const series=data.map((a,i)=>({x,y:a.map(r=>r[j]),color:col[i],dash:i===1?'8 6':i===3?'3 3':'none',thin:i===3}));
 plot('compareChart',series,x.at(-1),x[k]);linelegend('legend',names.map((s,i)=>[s,col[i]]));
 put('cmpK','k = '+k);put('cmpTime','+'+fmt(x[k],3)+' s');
 const values=names.map((s,i)=>[s,fmt(series[i].y[k])]);
 values.push(['当前绝对误差',fmt(Math.abs(d.target[k][j]-pred[k][j]))],['本轴单位',d.units[j]]);
 six('cmpValues',values);
 const rows=axes.map((axis,i)=>{
   const diff=p=>p.map((q,a)=>Math.abs(q[i]-d.target[a][i])),mean=y=>sum(y)/y.length;
   const e=diff(pred),y=pred.map(q=>q[i]);
   return [axis+' · '+d.units[i],fmt(mean(diff(init))),fmt(mean(e)),fmt(Math.sqrt(mean(e.map(t=>t*t)))),fmt(e.at(-1)),fmt(Math.min(...y))+' … '+fmt(Math.max(...y)),'0']
 });
 $('errors').replaceChildren(table(['关节','基线 MAE','所选 MAE','RMSE','端点误差','预测范围','非有限值'],rows,j));
 function event(a,close){return a.findIndex((r,i)=>i>0&&((a[i-1][5]>.5)===close)&&((r[5]>.5)!==close))}
 function offset(close){const a=event(d.target,close),b=event(pred,close);if(a<0)return b<0?'无目标事件':'额外预测事件';return b<0?'漏检':fmt((x[b]-x[a])*1000,1)+' ms'}
 const gripper=d.units[5]==='rad'&&d.dt_s?'闭合偏差 '+offset(true)+'　·　释放偏差 '+offset(false):'缺实测时间或弧度单位，不估计夹爪时差';
 put('events','J6 开度代理　'+gripper+'　·　'+(d.dt_s?'使用实测 dt':'按名义频率绘图')+'　·　'+d.sample_id);
}
function resetCmp(){cmp=null;$('plotArea').hidden=true;$('emptyCompare').hidden=false;$('resetCompare').hidden=true;
 put('source','等待真实训练结果');$('source').className='tag';put('compareStatus','当前没有正式训练对照。可导入一条本地 JSON 或切换到合成示例。')}
D.demos.forEach((entry,i)=>{const b=el('button',entry.doc.phase);b.onclick=()=>setCmp(entry.doc,i);$('phases').append(b)});
on('example',()=>setCmp(D.demos[1].doc,1));on('resetCompare',resetCmp);
$('cmpJoint').onchange=drawComparison;$('cmpVersion').onchange=drawComparison;$('cmpFuture').oninput=drawComparison;
$('import').onchange=async e=>{
 const f=e.target.files[0];if(!f)return;
 try{if(f.size>16000000)throw Error('文件超过 16 MB，请按单条样本拆分');setCmp(JSON.parse(await f.text()))}
 catch(err){resetCmp();put('compareStatus','拒绝导入。'+err.message)}
 finally{e.target.value=''}
};
const params=D.profile.parameters;
function metricsPanel(){
 const rows=D.run?.metrics||[],active=rows.filter(r=>Number.isFinite(r.loss)),time=D.summary.latency_ms.end_to_end_ms;
 stats('trainingStats',[['真实训练更新',active.length?active.at(-1).step:'0',active.length?D.run.name:'仅有零更新预检'],
 ['动作专家参数','9,825 万','实测 '+params.expert_only.trainable.toLocaleString('en-US')],['CPU 端到端 P50 / P95',fmt(time.p50/1000,2)+' / '+fmt(time.p95/1000,2)+' s','历史帧 5 组，不含冷启动',true],['名义可用预算','2.50 s','50 步 · 20 Hz']]);
 if(rows.length){
  put('monitorStatus','已记录 '+rows.length+' 个采样点');
  const sel=el('select');sel.id='metric';sel.setAttribute('aria-label','训练指标');
  const target=el('div','','chart');target.id='trainGraph';$('metricPlot').replaceChildren(sel,target);
  for(const [k,v] of Object.entries({loss:'训练损失',validation_mae:'验证 MAE · rad',learning_rate:'学习率',gradient_norm:'梯度范数',vram_mib:'显存峰值 · MiB',samples_per_second:'吞吐 · 样本/秒',step_seconds:'每步时间 · 秒',saved_step:'保存版本',micro_step:'微步数'}))option('metric',k,v);
  sel.onchange=()=>{const pts=rows.filter(r=>Number.isFinite(r[sel.value]));plot('trainGraph',[{x:pts.map(r=>r.step),y:pts.map(r=>r[sel.value]),color:col[2]}],rows.at(-1).step);all('#trainGraph text').forEach(x=>x.textContent=x.textContent.replace(' s',' 步'))};
  sel.onchange();
 }else{
  $('metricPlot').replaceChildren(el('p','等待真实的 metrics.jsonl。合成事件文件单独保存，不在此处展示训练曲线。','hint'));
 }
 put('metricNote','每次优化记录未平滑指标，验证与保存仅在保存点采样。TensorBoard 适配器已用独立合成日志核对 9 个标签。CPU 运行不填报显存。');
 $('memory').replaceChildren(...[['全参数',params.full],['默认可训练层',params.defaults],['仅动作专家',params.expert_only]].map(([name,value])=>{
  const n=value.fp32_static_mib,b=el('div','','memory'),m=el('div','','meter'),i=el('i','',n>4096?'bad':'');i.style.width=Math.min(100,n/40.96)+'%';m.append(i);b.append(el('span',name),el('b',fmt(n,0)+' / 4,096 MiB'),m);return b
 }));
}
go(location.hash.slice(1));
