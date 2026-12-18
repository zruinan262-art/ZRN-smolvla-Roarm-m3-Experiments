"use strict";
// 浏览器只绘制指定数据。录像模式由后台采样，界面的刷新节奏不参与时间戳计算。
const $=id=>document.getElementById(id),D=JSON.parse($("input").textContent),rows=D.points,n=rows.length;
const video=$("cam"),fps=D.fps,axes=["底座","肩部","肘部","腕俯仰","腕旋转","夹爪"];
const colors=["#3473b0","#087f74","#8558b0","#5573aa","#317b94","#c45245"];
const local=location.protocol==="http:"&&location.hostname==="127.0.0.1";
const canvas=$("scene"),graphs=[],val=[],ref=[],chapters=[],toMM=p=>p.skeleton_mm.at(-1);
const steps=[[0,"起始"],[24,"接近"],[133,"合爪"],[175,"夹住球"],[209,"抬离桌面"],[272,"搬运"],[380,"到筐上方"],[431,"释放"],[435,"落筐"],[461,"撤离"]];
let current=0,limit=n,overlay=false,yaw=-.53,elev=.46,rot=null;
let observed=null,recording=false,partial=false,loading=false,rendered=-1,edits=[],windows=[],seen="",done="",want=null;
const cap=(x,a,b)=>Math.max(a,Math.min(b,x)),fmt=x=>x==null?"—":x.toFixed(2)+" Hz";
const phaseEvents={175:"夹住球",209:"抬离桌面",431:"释放",435:"落入左筐"};
const note=x=>{$("notice").hidden=!x;$("notice").textContent=x};
const showHelp=on=>{$("help").hidden=!on;$("how").setAttribute("aria-expanded",String(on))};
$("how").onclick=()=>showHelp($("help").hidden);
$("hideHelp").onclick=()=>showHelp(false);
$("old").hidden=local;
if(local)$("local").href=$("local").textContent=location.origin+"/";
for(let j=0;j<6;j++){
 const row=document.createElement("div");row.className="axis";
 const title=document.createElement("span"),em=document.createElement("em");em.style.color=colors[j];em.textContent="J"+(j+1);title.append(em,axes[j]);
 const plot=document.createElement("canvas");plot.setAttribute("aria-label","J"+(j+1)+" 角度曲线");
 const v=document.createElement("b"),w=document.createElement("small");v.className="num";
 row.append(title,plot,v,w);$("axes").append(row);graphs.push(plot);val.push(v);ref.push(w);
 plot.onclick=e=>{if(!recording)jump(Math.round((e.clientX-plot.getBoundingClientRect().left)/plot.clientWidth*(limit-1)))};
}
for(const [key,name] of steps){
 const b=document.createElement("button");b.dataset.index=key;b.setAttribute("aria-pressed","false");
 const k=document.createElement("span");k.className="num";k.textContent=(key/fps).toFixed(1);b.append(k,name);
 b.onclick=()=>jump(key);$("chapters").append(b);chapters.push(b);
}
function ctx(el){
 const w=el.clientWidth,h=el.clientHeight,dpr=Math.min(devicePixelRatio||1,2);
 if(!w||!h)return null;
 if(el.width!==Math.round(w*dpr)||el.height!==Math.round(h*dpr)){el.width=Math.round(w*dpr);el.height=Math.round(h*dpr)}
 const c=el.getContext("2d");c.setTransform(dpr,0,0,dpr,0,0);c.clearRect(0,0,w,h);c.lineCap="round";c.lineJoin="round";
 return [c,w,h];
}
function stroke(c,pts,color,width,dash=[]){
 if(pts.length<2)return;
 c.strokeStyle=color;c.lineWidth=width;c.setLineDash(dash);c.beginPath();
 pts.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.stroke();c.setLineDash([]);
}
function dot(c,p,r,color,edge="transparent",sw=1){
 c.fillStyle=color;c.strokeStyle=edge;c.lineWidth=sw;
 c.beginPath();c.arc(p[0],p[1],r,0,Math.PI*2);c.fill();c.stroke();
}
const extent=axes.map((_,j)=>{
 const sample=rows.map(p=>p.q[j]).concat(D.control.map(v=>v[j]));
 let lo=Math.min(...sample),hi=Math.max(...sample);if(hi-lo<.02){lo-=.01;hi+=.01}return [lo,hi]
});
function curve(j){
 const state=ctx(graphs[j]);if(!state)return;
 const [c,w,h]=state,[lo,hi]=extent[j],end=recording?current+1:limit;
 const x=i=>4+i*(w-8)/Math.max(1,limit-1),y=q=>h-6-(h-12)*(q-lo)/(hi-lo);
 for(const [a,b] of windows){c.fillStyle="#fff0df";c.fillRect(x(a),0,Math.max(2,x(Math.min(end-1,b))-x(a)),h)}
 const pts=[];for(let i=0;i<end;i++)pts.push([x(i),y(rows[i].q[j])]);
 c.beginPath();c.moveTo(x(0),h-2);for(const p of pts)c.lineTo(...p);
 c.lineTo(x(end-1),h-2);c.closePath();c.fillStyle=colors[j]+"10";c.fill();
 stroke(c,pts,colors[j],1.55);
 if(overlay)stroke(c,D.control.slice(0,end).map((v,i)=>[x(i),y(v[j])]),"#c67621",1.6,[4,3]);
 stroke(c,[[x(current),1],[x(current),h-1]],"#7892a2",1);
 dot(c,pts[current],3.5,colors[j],"white",1.2);
}
function scene(){
 const sc=ctx(canvas);if(!sc)return;
 const [c,w,h]=sc,p=rows[current],sn=Math.sin(yaw),cs=Math.cos(yaw),ce=Math.cos(elev),se=Math.sin(elev);
 const depth=([x,y,z])=>(sn*(x-172)+cs*y)*ce-(z-142)*se;
 const coords=([x,y,z])=>[cs*(x-172)-sn*y,-(sn*(x-172)+cs*y)*se-(z-142)*ce];
 const corners=[[-58,-163,0],[427,-163,0],[427,163,0],[-58,163,0]];
 const bounds=[...corners,[0,0,0],[0,0,160],[70,0,360],[190,0,360],...p.skeleton_mm].map(coords);
 const ext=i=>[Math.min(...bounds.map(v=>v[i])),Math.max(...bounds.map(v=>v[i]))];
 const [x0,x1]=ext(0),[y0,y1]=ext(1);
 const sca=Math.min((w-30)/(x1-x0),(h-89)/(y1-y0));
 function project(pt){const [x,y]=coords(pt);return [w/2+(x-(x1+x0)/2)*sca,h/2+(y-(y1+y0)/2)*sca-4]}
 const line3=(pts,cl,l,d=[])=>stroke(c,pts.map(project),cl,l,d);
 const polygon=(pts,fill,edge)=>{c.beginPath();pts.map(project).forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.closePath();c.fillStyle=fill;c.fill();if(edge){c.lineWidth=1;c.strokeStyle=edge;c.stroke()}};
 polygon(corners,"#e8f0f3","#c6d9e0");
 for(let a=-50;a<427;a+=50)line3([[a,-163,0],[a,163,0]],"#cfdfe6",.75);
 for(let a=-150;a<163;a+=50)line3([[-58,a,0],[427,a,0]],"#cfdfe6",.75);
 const [bx,by,bz]=D.basket_mm;
 const box=[[-50,-42],[50,-42],[50,42],[-50,42]].map(([x,y])=>[x+bx,y+by,bz]);
 polygon(box,"#b9dbe5","#64a7bc");
 const rim=box.map(([x,y,z])=>[x,y,z+44]);line3([...rim,rim[0]],"#65aabd",2);
 for(let j=0;j<4;j++)line3([box[j],rim[j]],"#92b9c3",1);
 const path=rows.slice(0,limit).map(toMM);
 if(!recording)line3(path,"#7896a7",1.7,[4,4]);
 line3(path.slice(0,current+1),"#048875",3);
 const arm=[[0,0,0],...p.skeleton_mm.slice(1)];
 const segments=arm.slice(1).map((v,i)=>[arm[i],v,i]).sort((a,b)=>depth(b[1])-depth(a[1]));
 const ball=project(p.ball_mm),br=22*sca;
 function drawBall(){
  const g=c.createRadialGradient(ball[0]-br*.3,ball[1]-br*.35,0,ball[0],ball[1],br);
  g.addColorStop(0,"#ff9887");g.addColorStop(.58,"#e64d41");g.addColorStop(1,"#b53028");dot(c,ball,Math.max(4,br),g);
 }
 const behind=depth(p.ball_mm)>depth(arm.at(-1));if(behind)drawBall();
 for(const [a,b,i] of segments){
   const radius=cap((i===0?16:i<4?9:i<6?6:3)*sca,2,16);
   line3([a,b],"#203d57",radius*1.8);
   line3([a,b],i<6?"#52778f":"#14ad9b",radius*.83);
   if(i<segments.length-1)dot(c,project(b),radius*.84,"#f8fcfd","#264660",Math.max(2,radius*.38))
 }
 if(!behind)drawBall();
 dot(c,project(toMM(p)),5,"#0c9f8c","white",2);
 const mark=[w-40,h-37],center=coords([0,0,0]);c.font="bold 11px monospace";
 for(const [i,key,col] of [[0,"X","#b44839"],[1,"Y","#008671"],[2,"Z","#3677b1"]]){
   const s=[0,0,0];s[i]=21;
   const pt=coords(s),dir=pt.map((x,j)=>x-center[j]);
   if(Math.hypot(...dir)<3)continue;
   stroke(c,[mark,dir.map((x,j)=>x+mark[j])],col,1.8);c.fillStyle=col;c.fillText(key,mark[0]+dir[0]*1.24-3,mark[1]+dir[1]*1.24+4)
 }
 $("tcp").textContent=toMM(p).map((x,i)=>"XYZ"[i]+" "+x.toFixed(1)).join("　");
}
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);rot=[e.clientX,e.clientY,yaw,elev]};
canvas.onpointermove=e=>{if(!rot)return;yaw=rot[2]+(e.clientX-rot[0])*.012;elev=cap(rot[3]+(e.clientY-rot[1])*.009,.045,Math.PI/2);scene()};
canvas.onpointerup=canvas.onlostpointercapture=canvas.onpointercancel=()=>rot=null;
canvas.onkeydown=e=>{if(e.key.startsWith("Arrow")){e.preventDefault();e.stopPropagation();yaw+=e.key==="ArrowLeft"?-.14:e.key==="ArrowRight"?.14:0;elev=cap(elev+(e.key==="ArrowUp"?.1:e.key==="ArrowDown"?-.1:0),.045,Math.PI/2);scene()}};
$("top").onclick=()=>{yaw=0;elev=Math.PI/2;scene()};
$("reset").onclick=()=>{yaw=-.53;elev=.46;scene()};
function scale(){
 $("seek").max=limit-1;
 $("ticks").replaceChildren();$("scale").replaceChildren();
 for(let i=0;i<=5;i++){const t=document.createElement("span");t.textContent=(limit*i/fps/5).toFixed(1)+"s";$("scale").append(t)}
 function tick(i,cl="",end=null){const item=document.createElement("i");item.className=cl;item.style.left=i*100/Math.max(1,limit-1)+"%";if(end!=null)item.style.width=(end-i)*100/Math.max(1,limit-1)+"%";$("ticks").append(item)}
 for(const [i] of steps)if(i<limit)tick(i);
 windows=[];let last=null;
 for(const ev of edits){tick(ev.frame,"user");if(ev.code==="HIDDEN")last=ev.frame;if(ev.code==="VISIBLE"&&last!=null){windows.push([last,ev.frame]);last=null}}
 if(last!=null)windows.push([last,recording?Math.max(current,last):limit-1]);
 for(const [a,b] of windows)tick(a,"mask",b);
 for(const b of chapters)b.disabled=recording||+b.dataset.index>=limit;
}
function draw(i,force=false){
 i=cap(i,0,limit-1);if(current===i&&!force)return;
 current=i;const p=rows[i];$("seek").value=i;
 $("frame").textContent="#"+String(i).padStart(3,"0");$("phase").textContent=phaseEvents[i]||D.names[p.phase];
 $("time").textContent=p.t.toFixed(2)+" / "+(limit/fps).toFixed(2)+" s";
 $("camHz").textContent=fmt(p.cam_hz);$("hz").textContent=fmt(p.hz);
 $("skew").textContent=p.skew_ms.toFixed(2)+" ms";
 $("hz").title="相邻反馈图像配对中，最早一轴的瞬时间隔换算。整段虚拟源为 20 Hz";
 $("skew").title="同一帧图像与六个轴采样时刻的最大绝对时间差";
 let active=steps.filter(([key])=>key<=i).at(-1)[0];
 for(const b of chapters)b.setAttribute("aria-pressed",String(+b.dataset.index===active));
 for(let j=0;j<6;j++){
   val[j].textContent=p.q[j].toFixed(4);
   ref[j].textContent=overlay?D.control[i][j].toFixed(4):"";
   curve(j)
 }
 scene();
}
function useCompare(on){
 overlay=on&&!recording&&!partial;
 $("axes").classList.toggle("both",overlay);
 $("action").textContent=overlay?"独立模拟目标":"无发送目标";
 $("action").className=overlay?"red":"";
 $("compare").setAttribute("aria-pressed",String(overlay));
 $("compare").textContent=overlay?"隐藏模拟目标":"叠加模拟目标";
 $("lineKey").innerHTML=overlay?'<i class="ref"></i>模拟对照':"仅观测";
 $("q6").textContent=overlay?"虚线为独立内存写入":"J6 数值越大，夹爪越开";
 $("safety").textContent=overlay?"虚线来自独立合成对照组，拖动文件没有动作标签。":"仅合成测试。记录不改变扭矩，停止记录不表示机械臂已制动。";
 draw(current,true)
}
$("compare").onclick=()=>useCompare(!overlay);
function jump(i){
 if(recording)return;video.pause();i=cap(i,0,limit-1);want=i;
 video.currentTime=(i+.16)/fps;draw(i,true);
}
function update(){
 if(recording||video.seeking)return;
 let k=Math.floor(video.currentTime*fps+1e-5);
 if(k>=limit){video.pause();if(limit<n){jump(limit-1);return}}
 draw(Math.min(limit-1,k))
}
function frameLoop(){
 if(video.paused||recording)return;
 if(!video.requestVideoFrameCallback)update();
 if(partial&&video.currentTime>=(limit-1)/fps){video.pause();jump(limit-1);return}
 requestAnimationFrame(frameLoop)
}
if(video.requestVideoFrameCallback){
 const onframe=(ts,meta)=>{
   if(!recording&&!video.paused&&!video.seeking&&want===null){
     const k=Math.round(meta.mediaTime*fps);
     if(k>=limit){video.pause();jump(limit-1)}
     else draw(k)
   }
   video.requestVideoFrameCallback(onframe)
 };video.requestVideoFrameCallback(onframe)
}
video.onplay=()=>{$("play").textContent="Ⅱ 暂停";frameLoop()};
video.onpause=()=>{$("play").textContent="▶ 播放";if(!recording&&want===null)update()};
video.onseeked=()=>{if(!recording){want=null;update()}};
video.onended=()=>draw(limit-1);
video.onerror=()=>note("预览视频无法读取，请保留页面与 replay 目录的相对位置。");
$("play").onclick=async()=>{if(recording)return;if(!video.paused)return video.pause();if(current===limit-1)jump(0);try{await video.play()}catch(err){if(err.name!=="AbortError")note("当前浏览器无法解码视频。")}};
$("prev").onclick=()=>jump(current-1);$("next").onclick=()=>jump(current+1);
$("seek").oninput=e=>jump(Number(e.target.value));$("speed").onchange=e=>video.playbackRate=Number(e.target.value);
document.addEventListener("keydown",e=>{
 if(recording||e.altKey||e.ctrlKey||e.metaKey||["INPUT","BUTTON","SELECT","A"].includes(e.target.tagName))return;
 if(e.key===" "||e.key==="ArrowLeft"||e.key==="ArrowRight"){e.preventDefault();e.key===" "?$("play").click():jump(current+(e.key==="ArrowLeft"?-1:1))}
});
new ResizeObserver(()=>draw(current,true)).observe($("axes"));
new ResizeObserver(()=>scene()).observe(canvas);
// 后台与显示分离。操作员标记使用已解码的帧号。没有本机服务时永不发起网络请求。
const client=Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,"0")).join("");
const marks=[...document.querySelectorAll("button[data-mark]")];
let seq=0,pending=false,lastPing=0,polling=false,refreshEpoch=0,stillEpoch=0;
function controls(busy){
 recording=busy;
 for(const id of ["play","prev","next","seek","speed"])$(id).disabled=busy;
 $("compare").disabled=busy||partial;
 $("later").hidden=busy;
 $("hint").textContent=busy?"显示已录帧，后台按模拟时间保存":"空格播放或暂停 · ← → 逐帧";
 if(busy){video.pause();$("still").hidden=false;video.hidden=true}
 else{video.hidden=false;$("still").hidden=true;stillEpoch++;loading=false}
}
function full(){
 done=observed?.episode||"";
 partial=false;seen="";edits=[];windows=[];limit=n;
 controls(false);$("logging").hidden=true;$("whole").hidden=true;
 $("episode").textContent=D.episode;$("state").textContent=local?"模拟待机":"离线回看";
 $("state").className="tag";$("count").textContent=n+" / "+n;
 $("pairLabel").textContent="已核对图像 / 反馈";scale();current=0;useCompare(false);
 if(video.readyState>=1)jump(0);
}
function liveImage(st){
 if(!st.recorded||loading||rendered===st.recorded-1)return;
 loading=true;const ix=st.recorded-1,epoch=++stillEpoch;
 const image=new Image();image.alt="当前虚拟记录帧";
 image.onload=()=>{
   if(epoch!==stillEpoch)return;
   loading=false;
   if(!recording||st.episode!==seen)return;
   $("still").replaceWith(image);image.id="still";
   rendered=ix;draw(ix,true)
 };
 image.onerror=()=>{if(epoch===stillEpoch)loading=false};
 image.src="/preview/"+st.episode+"/"+ix
}
function renderEdits(st){
 edits=st.events;const log=$("ev");log.replaceChildren();
 for(const ev of edits){
   const b=document.createElement("button");b.className="slim";b.textContent=ev.name+" #"+ev.frame;
   b.disabled=recording;b.onclick=()=>jump(ev.frame);log.append(b)
 }
 scale()
}
const cause={"FRESHNESS_OR_TIMING":"时序不足","INCOMPLETE_OR_FAILED":"非完整回合","OCCLUSION_REVIEW":"有遮挡标记","OPERATOR_FAIL":"人工标为失败","REST_WINDOWS_UNCONFIRMED":"首尾静止待复核","AXIS_REVIEW":"关节需复核"};
function updateStatus(st){
 observed=st;
 const busy=["RECORDING","SAVING"].includes(st.state),mine=st.owner&&st.state==="RECORDING"&&!st.issue;
 $("start").disabled=busy||pending;
 $("stop").disabled=!mine||pending;
 if(!st.episode)return;
 const result=st.result;
 if(busy){
    if(seen!==st.episode){
      limit=n;current=0;rendered=-1;seen=st.episode;done="";partial=false;
      controls(true);$("still").removeAttribute("src");useCompare(false);scale();$("whole").hidden=true;$("dest").textContent="";
    }
    $("logging").hidden=false;$("state").className="tag warn";$("episode").textContent=st.episode;
    $("state").textContent=st.state==="SAVING"?"封存中":"模拟记录中";
    $("pairLabel").textContent="当前采集进度";$("count").textContent=st.recorded+" / "+n;
    $("logStatus").textContent=st.state==="SAVING"?"正在校验图片与反馈":st.owner?"正在记录合成观测":"另一窗口正在记录";
    $("checkText").textContent=st.failed?"已标记失败，仍在记录":st.hidden?"遮挡区间内":"注记只写入事件日志";
    $("hideHand").textContent=st.hidden?"遮挡结束":"遮挡开始";
    if(edits.length!==st.events.length||st.hidden||!st.recorded||!edits.length)renderEdits(st);
    liveImage(st)
 }else if(done!==st.episode){
    done=seen=st.episode;partial=true;limit=Math.max(1,st.recorded);current=0;
    controls(false);$("logging").hidden=false;$("whole").hidden=false;
    $("episode").textContent=st.episode;$("pairLabel").textContent="本回合图像 / 反馈";
    $("state").className="tag"+(result?.issues.length?" warn":"");
    $("state").textContent=st.state==="FAULT"?"封存异常":result?.issues.length?"已保存 · 待复核":"已保存";
    $("count").textContent=result?result.paired_frames+" / "+result.paired_frames:"未核验";
    $("logStatus").textContent=result?("已复读 "+result.paired_frames+" 帧"):"记录异常";
    $("checkText").textContent=st.error||(result?.issues.map(x=>cause[x]||x).join(" · ")||"观测完整 · 不可训练");
    $("dest").textContent=result?"F 盘 / VLA_Resources / SmolVLA / M3S-SMOL-TRAIN-002 / "+result.relative_path:"未确认成功，保留原始文件。";
    renderEdits(st);useCompare(false);jump(0)
 }
 for(const b of [marks[0],marks[1],$("hideHand"),marks[2]]){b.disabled=!(mine&&rendered>=0)||pending||(st.failed&&b.dataset.mark==="FAIL")}
}
async function post(op){
 if(pending&&op!=="LEAVE")return;
 const st=observed;if(!st)return;
 pending=true;refreshEpoch++;updateStatus(st);
 const obj={op,client,seq:++seq,scope:op==="START"?st.ticket:st.episode,frame:Math.max(0,rendered)};
 try{
  const res=await fetch("/session",{method:"POST",headers:{"Content-Type":"application/json","X-Recorder":"drag-observe"},body:JSON.stringify(obj),keepalive:op==="LEAVE"});
  const result=await res.json();
  if(!res.ok)throw new Error(result.error||"请求被拒绝");
  lastPing=performance.now();pending=false;updateStatus(result);
  if(op!=="HEARTBEAT")note("")
 }catch(e){if(op!=="HEARTBEAT"&&op!=="LEAVE")note("记录操作未执行，请查看采集状态。"+e.message)}
 finally{pending=false}
}
async function poll(){
 if(pending||polling)return;
 polling=true;const epoch=refreshEpoch;
 try{
   if(observed?.owner&&observed.state==="RECORDING"&&performance.now()-lastPing>360&&!observed.issue){
     await post("HEARTBEAT");return
   }
   const response=await fetch("/status",{cache:"no-store",headers:{"X-Window":client},signal:AbortSignal.timeout(1300)});
   if(!response.ok)throw new Error("STATUS");
   const st=await response.json();
   if(epoch===refreshEpoch&&!pending){
    if($("notice").textContent.startsWith("连接已中断"))note("");
    updateStatus(st)
   }
 }catch(err){
   if(epoch===refreshEpoch){$("start").disabled=$("stop").disabled=true;note("连接已中断。请核对终端和 F 盘保存状态。无心跳时只停止模拟记录。")}
 }finally{polling=false}
}
$("start").onclick=()=>{if(!local)return showHelp(true);post("START")};
$("stop").onclick=()=>post("STOP");
$("hideHand").onclick=()=>post(observed.hidden?"VISIBLE":"HIDDEN");
for(const b of marks)b.onclick=()=>post(b.dataset.mark);
$("whole").onclick=full;
window.addEventListener("pagehide",()=>{if(recording&&observed?.owner)post("LEAVE")});
full();
if(local){poll();setInterval(poll,100)}
else{$("start").disabled=false;$("start").textContent="进入模拟录制";$("stop").hidden=true;$("how").hidden=true}
