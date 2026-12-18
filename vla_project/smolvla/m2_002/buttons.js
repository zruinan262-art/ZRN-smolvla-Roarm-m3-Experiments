let initMode=false;
const tabId=crypto.randomUUID();
let dragMode=false, off=null, pendingOff=false, submitted=false, lastOff=0;
function disarm(){
 $("clearArea").checked=false;
 $("ackArea").hidden=true;
 $("release").disabled=$("prepareOff").disabled=true;
 if($("init"))$("init").disabled=true;
 off=null;
}
function offStatus(s){
 if(s.episode){
   if(initMode!==s.released){disarm();submitted=false;initMode=s.released}
   $("prepareOff").textContent=initMode?"⑤ INIT 连接并预检":"① 折叠卸力 · 连接并预检";
 }
 if(off?.nonce!==s.off.nonce)$("clearArea").checked=false;
 off=s.off;
 lastOff=performance.now();
 const waiting=!!(off.remaining>0&&off.mine&&off.nonce&&off.active&&off.available&&!pendingOff&&!submitted&&!document.hidden);
 $("ackArea").hidden=!waiting;
 const ready=waiting&&$("clearArea").checked;
 $("release").disabled=initMode||!ready;
 if(s.episode)$("init").disabled=!initMode||!ready;
 $("prepareOff").disabled=!off.available||off.active||off.used||pendingOff||document.hidden;
 $("prepareOff").hidden=off.used;
 $("cancelOff").hidden=!off.mine||submitted;
 $("offResult").textContent=(off.text||"未连接。预检只查询状态。")+(waiting?" · 剩余 "+off.remaining+" 秒":"")+(ready?(initMode?" · ⑤ INIT 已就绪":" · ① 已就绪，单击后直接复核执行"):"");
}
async function submitOff(op,ev){
 if(!ev.isTrusted||!navigator.userActivation.isActive||!off||pendingOff||submitted||document.hidden||performance.now()-lastOff>1100)return;
 if(op==="commit"){
   if(!off.mine||!off.nonce||!$("clearArea").checked||$(initMode?"init":"release").disabled||!document.hasFocus())return;
   submitted=true;
 }

 const nonce=off.nonce||"";
 pendingOff=true;
 disarm();
 try{
   const r=await fetch((initMode?"/init/":"/onsite/")+op,{method:"POST",headers:{"X-M2-Static":staticToken,"X-Tab":tabId,"X-Nonce":nonce,"X-Onsite":op==="commit"?"checked":""}});
   if(!r.ok)throw Error();
 }catch{
   $("offResult").textContent="操作未确认，保持承托，等待状态更新，请勿重试。";
 }finally{pendingOff=false}
}
$("clearArea").onchange=e=>{
 if(!e.isTrusted||!off?.nonce||document.hidden||performance.now()-lastOff>1100){disarm();return}
 if(!$("clearArea").checked)$(initMode?"init":"release").disabled=true;
};
window.addEventListener("blur",disarm);
$("release").onclick=e=>{if(!initMode)submitOff("commit",e)};
if(document.getElementById("init")&&document.getElementById("release"))$("init").onclick=e=>{if(initMode)submitOff("commit",e)};
$("prepareOff").onclick=e=>submitOff("prepare",e);
$("cancelOff").onclick=e=>submitOff("cancel",e);
document.addEventListener("visibilitychange",disarm);
setInterval(()=>{if(performance.now()-lastOff>1100)disarm()},250);
const ops=["start","stop","save","discard"];
let closedPanel=false,busy=false,version=0;
function statusM2(s){
 if(s.sync){
   dragMode=!!s.drag;
   if(s.off)offStatus(s);
   const active=["connecting","recording"].includes(s.phase);
   $("gate").textContent=({ready:"静态同步待机",connecting:"核对设备及首次反馈",recording:"5 Hz 同步采集中",saving:"停止中 · 等待保存",saved:"已停止并保存",fault:"异常停止",locked:"禁止重连"})[s.phase];
   $("tip").textContent=[s.reason,s.ready?"② 仅静态采集 · 5 Hz · 最长 20 秒 · 保持空载静止":active?"请保持页面可见，禁止拖动 · "+s.link:s.closed?"串口已关闭 · 反馈已停止":s.opened?"关闭未确认，请现场检查":"未打开串口",s.folder?"F 盘 / runs / M2-002 / "+s.folder:""].filter(Boolean).join("　");
   if(s.drag){
     if(s.ready)$("gate").textContent="拖动记录待机";
     $("tip").textContent=[s.reason,s.ready?"② 启动后等待六轴全零回报，现场确认卸力及防坠后再拖动":s.phase==="recording"?"仅空载慢速短距 · 页面保持可见 · ③ 停止保存":active?"请保持静止，等候检查":s.closed?"串口已关闭，反馈停止":"请核对现场状态",s.folder].filter(Boolean).join(" · ");
   }
   $("start").disabled=busy||!s.ready||!!s.off?.active;
   if(s.episode){
     $("review").disabled=$("trajectory").disabled=!s.review;
     if(!s.released){
       $("start").disabled=true;
       if(s.ready)$("tip").textContent="等待①现场操作和卸力回读。开串口可能复位，先清空运动范围。";
     }
   }
   $("stop").disabled=busy||!active;
   $("exit").disabled=busy||active||s.phase==="saving"||!!s.off?.active;
   $("queries").textContent=s.queries+(s.episode?" 次":" / 101");
   $("pairs").textContent=s.count+" 组";
   $("counterName").textContent="同步 "+s.seconds.toFixed(1)+" 秒";
   $("count").textContent=s.count+" 组";
   if(s.off?.active){
     $("gate").textContent=s.episode&&!initMode?"① 折叠卸力预检与操作":s.drag?"⑤ INIT 预检与操作":"M2-004 · 现场会话";
     $("tip").textContent="COM4 · 状态见下方 · 记录暂停";
   }else if(s.off?.used&&!s.ready&&!s.drag){
     $("gate").textContent="现场会话结束";
     $("tip").textContent="请核对下方回读结果，不自动重连";
   }
   $("meter").hidden=true;
   return;
 }
 const active=s.phase==="recording",cam=s.camera_only;
 $("gate").textContent=({ready:"可开始记录",recording:"正在记录",saved:"已自动保存",fault:"采集异常",locked:"等待观测源",pending:"待保存"})[s.phase];
 $("tip").textContent=[cam?"仅相机 · 六轴串口未接入，不能生成同步示教":"六轴观测",s.reason,s.folder?"F 盘 / runs / M2-002 / camera_only / "+s.folder:""].filter(Boolean).join("　");
 $("start").disabled=busy||!s.ready||!!s.off?.active;
 $("stop").disabled=busy||!active;
 $("save").hidden=$("discard").hidden=!!cam;
 $("save").disabled=$("discard").disabled=busy||s.phase!=="pending";
 $("review").disabled=$("trajectory").disabled=!s.review;
 $("exit").disabled=active||busy;
 $("queries").textContent=cam?"未接入":s.count+" / 25";
 $("pairs").textContent=(s.paired??0)+" / 0";
 $("counterName").textContent="记录时长 "+s.seconds.toFixed(1)+" 秒";
 if(cam){$("count").textContent=s.count+" 帧";$("meter").hidden=true}
}
const staticToken="__STATIC_TOKEN__".startsWith("_")?"":"__STATIC_TOKEN__";
async function command(op){
 if(busy)return;
 if(op==="start"&&staticToken&&!confirm(dragMode?"仅查询 5 Hz，最长 20 秒。打开 COM4 可能复位，请确认运动范围清空、独立防坠和急停就绪。全零回报不能证明实际卸力，现场核对后才可拖动。确认开始？":"请现场确认已上电、空载静止、独立承托、防坠及急停就绪。打开 COM4 可能触发板端复位。仅查询 T105，5 Hz 最长 20 秒，不卸力、不恢复、不拖动。确认开始？"))return;
 busy=true;version++;
 ops.forEach(i=>$(i).disabled=true);
 try{
   if(op==="start"&&staticToken){
     // 模态确认会暂停浏览器轮询。确认后先核对新画面，再提交用户的这一次点击。
     if(document.hidden||!document.hasFocus())throw Error();
     const frame=await fetch("/frame?shown=0&visible=1",{headers:{"X-Observe":"M1"},cache:"no-store",signal:AbortSignal.timeout(1500)});
     const meta=JSON.parse(frame.headers.get("X-M1"));
     if(frame.status!==200||meta.stage!=="PREVIEW"||!(meta.age<300)||String(meta.roi)!=="560,4,1328,1055")throw Error();
     const image=await createImageBitmap(await frame.blob());
     const ok=image.width===1920&&image.height===1080;
     image.close();
     if(!ok||document.hidden||!document.hasFocus())throw Error();
   }
   const res=await fetch("/"+op,{method:"POST",headers:{"X-Observe":"M2","X-M2-Static":staticToken}});
   if(!res.ok)throw Error();
   if(op==="exit"){closedPanel=ended=true;clearTimeout(timer);blank("示教台已退出");return}
   const s=await res.json();busy=false;statusM2(s);
 }catch{$("tip").textContent="操作未确认，请检查本机服务和保存目录。"}
 finally{busy=false;version++}
}
async function poll(){
 const v=version;
 try{
   const res=await fetch("/status",{headers:{"X-Observe":"M2","X-Tab":tabId,"X-Visible":document.hidden?"0":"1"},signal:AbortSignal.timeout(2000)});
   const s=await res.json();
   if(!busy&&v===version)statusM2(s);
 }catch{disarm();$("start").disabled=true;$("gate").textContent="记录服务不可用，无法确认保存结果"}
 if(!closedPanel)setTimeout(poll,300);
}
ops.concat("exit").forEach(i=>$(i).onclick=()=>command(i));
$("review").onclick=()=>window.open("/review","_blank","noopener");
$("trajectory").onclick=()=>window.open("/review#scene","_blank","noopener");
refresh();poll();
