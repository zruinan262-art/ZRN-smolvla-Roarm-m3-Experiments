// 仅修改本次记录，不向设备发指令。
const ops=["start","stop","save","discard"];
let busy=false;
function statusM2(s){
 const active=s.phase==="recording",pending=["pending","fault"].includes(s.phase);
 $("gate").textContent=({locked:"等待现场确认及独立授权",ready:"观测源已就绪",recording:"正在记录",pending:"已停止 · 待处理",fault:"记录异常 · 仅供排查",saved:"已保存至 F 盘",discarded:"已放弃"})[s.phase];
 $("tip").textContent=({locked:"当前仅预览 · 请勿卸力或拖动",ready:"记录按钮不会改变扭矩",recording:"记录中 · 最长 5 秒",pending:"请保存或放弃本次记录",fault:s.reason,saved:"仅供离线查看 · 不用于训练",discarded:"本次未纳入示教库"})[s.phase];
 $("start").disabled=busy||!s.ready||ended||performance.now()-lastUpdate>1250||!last;
 $("stop").disabled=busy||!active;
 $("save").disabled=$("discard").disabled=busy||!pending;
 $("review").disabled=$("trajectory").disabled=!s.review;
 $("exit").disabled=active||pending||busy;
 $("queries").textContent=s.count+" / 25";
 $("pairs").textContent=(s.paired??0)+" / 0";
 $("counterName").textContent="记录进度 · "+s.seconds.toFixed(1)+" 秒";
 if(s.hz!=null)$("rxrate").textContent=s.hz.toFixed(2)+" Hz";
}
async function command(op){
 if(busy)return;
 if(op==="discard"&&!confirm("放弃本次未保存的记录？已保存的历史不会受影响。"))return;
 busy=true;
 ops.forEach(i=>$(i).disabled=true);
 try{
   const res=await fetch("/"+op,{method:"POST",headers:{"X-Observe":"M2"}});
   if(!res.ok)throw Error();
   if(op==="exit"){ended=true;clearTimeout(timer);blank("示教台已退出");return}
   const s=await res.json();busy=false;statusM2(s);
 }catch{$("tip").textContent="操作未确认，请核对记录状态";}
 finally{busy=false}
}
async function poll(){
 try{
   const res=await fetch("/status",{headers:{"X-Observe":"M2"},signal:AbortSignal.timeout(2000)});
   statusM2(await res.json());
 }catch{$("start").disabled=true;$("gate").textContent="记录服务不可用"}
 if(!ended)setTimeout(poll,300);
}
ops.concat("exit").forEach(i=>$(i).onclick=()=>command(i));
$("review").onclick=()=>window.open("/review","_blank","noopener");
$("trajectory").onclick=()=>window.open("/review#scene","_blank","noopener");
refresh();poll();
