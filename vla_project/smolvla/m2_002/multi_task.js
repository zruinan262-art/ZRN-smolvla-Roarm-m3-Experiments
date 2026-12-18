let currentLayout='',currentTake='',currentCode='',taskBusy=false;
async function changeTask(fields){
 if(taskBusy||busy||!currentTake)return;
 taskBusy=true;version++;
 $('start').disabled=true;
 try{
  const r=await fetch('/task',{method:'POST',headers:{'X-M2-Static':staticToken,'X-Observe':'M2','Content-Type':'application/json'},body:JSON.stringify({take:currentTake,...fields})});
  $('markMsg').textContent=r.ok?'':'操作未保存，请核对本条编号与状态';
 }catch{$('markMsg').textContent='请求未确认，请先核对状态'}
 finally{taskBusy=false;version++}
}
// Only a visible, live workbench can retire an older tab. Never POST /exit.
const panelId="__PANEL_ID__";
const peers=typeof BroadcastChannel==="function"?new BroadcastChannel("M2-011.workbench"):null;
let successor=null;
if(peers)peers.onmessage=({data})=>{
 if(data?.opened>performance.timeOrigin)successor={...data,seen:performance.now()};
};
function handover(s){
 if(!peers||busy||taskBusy||pendingOff||s.off?.active||!["ready","saved"].includes(s.phase))return;
 const now=performance.now();
 if(successor?.id===s.panel_id&&now-successor.seen<2500){
   closedPanel=ended=true;
   clearTimeout(timer);
   peers.close();
   document.body.inert=true;
   for(const child of document.body.children)child.style.display="none";
   document.body.append("新版示教台已就绪，本页已停用，可关闭。");
   window.close();
   return;
 }
 if(!document.hidden&&!ended&&s.panel_id===panelId&&lastUpdate>0&&now-lastUpdate<1200&&$("waiting").hidden)
   peers.postMessage({id:panelId,opened:performance.timeOrigin});
}
function multiStatus(s){
 const t=s.task,ready=s.phase==='ready',saved=s.phase==='saved',live=['connecting','recording'].includes(s.phase);
 // Resume only the image loop after eight fetch failures. Never resume recording.
 if(ended&&failures>=8&&!closedPanel&&!document.hidden&&!live&&s.phase!=='saving'&&s.panel_id===panelId){
   ended=false;failures=0;lastUpdate=0;refresh();
 }
 const freshPreview=s.panel_id===panelId&&!document.hidden&&!ended&&!failures&&lastUpdate>0&&performance.now()-lastUpdate<1200&&$('waiting').hidden;
 currentLayout=t.layout;
 if(!taskBusy)$('layout').value=currentLayout;
 $('layout').disabled=busy||taskBusy||!(ready||s.can_prepare||(saved&&t.outcome));
 $('matrix').textContent=Object.entries(s.progress).map(([k,v])=>k+' '+v+'/6').join('　');
 currentTake=t.take;currentCode=t.code||'';
 $('session').dataset.state=s.phase;
 $('armPanel').hidden=true;
 $('assessment').hidden=!saved||!!t.outcome;
 $('review').hidden=$('trajectory').hidden=!s.review;
 $('start').hidden=!ready;
 $('start').disabled=busy||taskBusy||!ready||!currentCode||!s.released||!freshPreview;
 $('stop').hidden=!live&&s.phase!=='saving';
 const total=Object.values(s.progress).reduce((a,b)=>a+b,0);
 for(const el of document.querySelectorAll('[data-code]')){
   const k=el.dataset.code,n=s.success[k]||0;

   el.disabled=taskBusy||busy||!(ready||s.can_prepare||(saved&&t.outcome));
   el.setAttribute('aria-pressed',String(k===currentCode));
   el.querySelector('b').textContent=n;
 }
 for(const el of document.querySelectorAll('[data-result]')){
   el.disabled=taskBusy||!saved||!!t.outcome||(el.dataset.result==='成功'&&(!s.paired||!s.report.motion_span));
 }
 const chosen=document.querySelector('[data-code][aria-pressed="true"]');
 $('selectedName').textContent=chosen?chosen.dataset.name:'六选一';
 $('totals').textContent='布局 '+currentLayout+' · 已完成 '+total+'/30';
 $('instruction').textContent=t.language||'请选择任务 · 画面上方为左篮，下方为右篮';
 $('take').textContent=t.take;
 $('score').textContent=saved?s.paired+' 对 · '+s.report.actions+' 个标签 · '+s.report.windows10+' 个十步窗':'';
 if(ready)$('tip').textContent=currentCode?'确认仍处于卸力状态后点②，等待计数增加再示教':'选颜色与目标篮，数字为本布局成功数';
 if(ready&&s.released&&!freshPreview)$('tip').textContent='等待前台实时画面恢复，暂不能开始记录';
 if(ready&&!s.released){
   $('gate').textContent='仅预览';
   $('tip').textContent=s.reason||'开始新录制前需重新核验六轴状态';
 }
 if(s.phase==='connecting')$('tip').textContent='预检中 · 暂勿拖动，手留在画面外，等待采集计数增加';
 if(s.phase==='recording')$('tip').textContent=s.count>=2?'录制中 · 保持页面可见，结束点③':'等待采集计数增加 · 暂勿拖动';
 if(s.phase==='fault'&&s.reason==='VISUAL_CHANGE'&&s.opened&&s.closed)
   $('tip').textContent='画面变化，记录已中止 · 串口已关闭，本次连接不可重试';
 if(s.phase==='saving')$('tip').textContent='正在保存原片、生成回放和质量报告…';
 if(saved)$('tip').textContent='串口已关闭 · '+(t.outcome?'本条'+t.outcome+'，选择任务开始下一条':'请标记本条结果');
 if(saved&&s.reason==='PAGE_LOST'){
   $('gate').textContent='页面失联 · 已保存';
   $('tip').textContent='串口已关闭 · '+(t.outcome?'已标记'+t.outcome+'，可选下一任务':'请回看后标记本条结果');
 }
 handover(s);
 if(s.can_prepare)$('tip').textContent=(s.reason==='VISUAL_CHANGE'?'预检画面变化':'预览或页面中断')+'，未打开串口。等画面恢复并确认静止后重新选择任务。';
}
for(const el of document.querySelectorAll('[data-code]'))el.onclick=()=>changeTask({layout:$('layout').value,code:el.dataset.code});
for(const el of document.querySelectorAll('[data-result]'))el.onclick=()=>changeTask({outcome:el.dataset.result});

// A status refresh must never undo a manual fold.
for(const panel of document.querySelectorAll('details.fold')){
 const key='M2-011.ui.'+panel.id;
 try{const value=localStorage.getItem(key);if(value!==null)panel.open=value==='open'}catch{}
 panel.addEventListener('toggle',()=>{
   try{localStorage.setItem(key,panel.open?'open':'closed')}catch{}
   if(panel.id==='poseFold'&&panel.open)requestAnimationFrame(drawSignals);
 });
}

$('layout').onchange=()=>changeTask({layout:$('layout').value});
