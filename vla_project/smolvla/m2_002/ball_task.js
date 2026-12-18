async function ballMark(name,value){
 try{
  const r=await fetch('/task',{method:'POST',headers:{'X-M2-Static':staticToken,'X-Observe':'M2','Content-Type':'application/json'},body:JSON.stringify(name==='outcome'&&$('grasp')?{outcome:value,grasp:$('grasp').value}:{[name]:value})});
  $('markMsg').textContent=r.ok?'已记录':'未保存，请检查录制状态和输入';
 }catch{$('markMsg').textContent='未确认，请核对记录'}
}
function ballStatus(s){
 const t=s.task;
 const assisted=t.mode==="HUMAN_ASSISTED";
 if(assisted){
   const saved=s.phase==='saved',recording=s.phase==='recording';
   $('session').dataset.state=s.phase;
   $('originInput').hidden=!s.ready;
   $('armPanel').hidden=!s.off?.active&&(s.released||saved);
   $('assessment').hidden=!s.paired||!!t.outcome||!['saved','fault'].includes(s.phase);
   $('optionalMarks').hidden=!recording;
   $('review').hidden=$('trajectory').hidden=!s.review;
   $('start').hidden=saved||recording||s.phase==='saving';
   $('stop').hidden=!['recording','connecting','saving'].includes(s.phase);
   $('rearm').hidden=$('rearm').disabled=!s.can_prepare;
   $('rearm').onclick=()=>ballMark('prepare',t.take);
   for(const b of document.querySelectorAll('[data-assist]'))b.disabled=s.phase!=='recording';
   $('grasp').disabled=!!t.outcome||!s.paired||!['saved','fault'].includes(s.phase);
   if(t.grasp)$('grasp').value=t.grasp;
   $('init').disabled=true;
   if(s.released){$('prepareOff').hidden=true;$('release').disabled=true}
 }
 $('ballInfo').textContent=[t.initial||'请先填写红球初始位置',t.events.map(x=>x.stage).join(' → '),assisted?'HUMAN_ASSISTED · '+(t.assistance.at(-1)?.event||'待审核'):'',t.grasp,t.outcome||'停止后标记结果'].filter(Boolean).join(' · ');
 $('ballSet').disabled=$('ballPos').disabled=s.phase!=='ready';
 for(const b of document.querySelectorAll('[data-stage]'))b.disabled=s.phase!=='recording';
 for(const b of document.querySelectorAll('[data-result]'))b.disabled=!!t.outcome||!s.paired||!['saved','fault'].includes(s.phase)||(assisted&&(!$('grasp').value||($('grasp').value==='抓取失败'&&b.dataset.result==='成功')));
 $('start').disabled ||= !t.initial;
 if(assisted){
   const marks=[t.events.at(-1)?.stage,t.assistance.at(-1)?.event];
   $('ballInfo').textContent=[t.initial||'请登记起点',...(s.phase==='recording'?marks:[]),t.grasp,t.outcome].filter(Boolean).join(' · ');
 }
 if(assisted&&s.phase==='saved')$('tip').textContent=s.paired+' 对 · '+s.seconds.toFixed(1)+' 秒 · 串口已关闭';
 else if(!assisted)$('tip').textContent=s.reason||'准备模式 · 无设备操作';
 else if(s.phase==='ready'&&s.released)$('tip').textContent=t.initial?(t.take?t.take+' · ② 后保持画面静止，采集计数增加前请勿拖动。':'② 将复核六轴全零，确认后方可示教'):'登记红球起点后可点②';
 else if(s.phase==='recording')$('tip').textContent='仅记录 · 页面保持可见 · ③ 停止并保存';
 else if(s.can_prepare)$('tip').textContent='预检画面变化，未开串口。确认现场安全、画面静止后点“重新准备”，再点②。';
 else if(s.phase==='connecting')$('tip').textContent='正在核验 · 请保持静止、不要遮挡画面，等待采集计数增加';
 else if(s.phase==='locked')$('tip').textContent=s.reason;
}
$('ballSet').onclick=()=>ballMark('initial',$('ballPos').value);
for(const b of document.querySelectorAll('[data-stage]'))b.onclick=()=>ballMark('stage',b.dataset.stage);
for(const b of document.querySelectorAll('[data-result]'))b.onclick=()=>ballMark('outcome',b.dataset.result);

for(const b of document.querySelectorAll('[data-assist]'))b.onclick=()=>ballMark('assist',b.dataset.assist);
