const ticks=$("ticks"),seek=$("seek"),ms=v=>v==null?"—":v.toFixed(2)+" ms";
let slot=0,playback=null,token=0;
const noData={NO_FEEDBACK:"无反馈",COALESCED:"多包同刻",MISSING_CAMERA:"缺失图像",STOPPED:"已中止",ALREADY_USED:"重复包",STALE:"已过期",OUTSIDE_50MS:"时差超限"};
$("identity").textContent=trace.sim?"虚拟串口":"CP210x · COM4";
$("count").textContent=trace.total+" / 100 帧";
$("free").textContent=trace.matched+" / 0";
$("native").textContent=trace.fps==null?"未知":trace.fps.toFixed(2)+" FPS";
$("meter").hidden=true;$("light").textContent="不补帧";
$("origin").textContent="起点 (560, 4)";$("dimensions").textContent="1328 × 1055";
crop.canvas.width=1328;crop.canvas.height=1055;
$("mode").textContent=trace.label+(trace.reason?" · 提前停止":"");
for (const [i,d] of trace.points.entries()){
 const t=document.createElement("span");t.style.height=(d.gap==null?5:Math.max(4,42*d.gap/50))+"px";
 t.title=(i+1)+" / 100  "+(d.gap==null?noData[d.status]:ms(d.gap));
 if(d.gap==null)t.className="off";else if(Math.abs(d.grid)>15)t.className="late";ticks.append(t);
}
function pauseView(){if(playback!==null)clearInterval(playback);playback=null;$("play").textContent="播放"}
function moveTo(k){
 k=cap(Number(k),0,99);slot=k;seek.value=k;const d=trace.points[k],version=++token;
 for(let i=0;i<100;i++)ticks.children[i].classList.toggle("here",i===k);
 $("position").textContent=String(k+1).padStart(3,"0")+" / 100";
 $("back").disabled=!k;$("next").disabled=k===99;
 const present=()=>{
   if(version!==token)return;
   // 只绘制当前连续区间，跳帧时清除上一次回看的关节缓存。
   feedback(null);
   if(d.joint){
     let first=k;while(first>0&&trace.points[first-1].joint)first--;
     for(let j=first;j<k;j++)rows.push(trace.points[j].joint);
     feedback(d.joint);
   }
   $("rxrate").textContent=trace.rate==null?"未知":trace.rate.toFixed(2)+" 包/秒";
   $("sync").textContent=d.gap==null?"未知":d.gap.toFixed(2)+" ms / 未知";
   $("imgtime").textContent=ms(d.camera_ms);$("qtime").textContent=ms(d.rx_ms);
   $("lag").textContent=d.gap==null?noData[d.status]:ms(d.gap);
   $("stamp").textContent=d.grid==null?"—":"网格偏差 "+ms(d.grid);
   $("seq").textContent=d.seq==null?"无图像":(trace.sim?"模拟帧 #":"源帧 #")+d.seq;
   document.body.dataset.slot=k;
 };
 if(!d.frame){
   large.clearRect(0,0,1920,1080);crop.clearRect(0,0,1328,1055);
   $("waiting").hidden=false;$("waiting").textContent=noData[d.status];present();return;
 }
 const im=new Image();im.onload=()=>{
   if(version!==token)return;
   large.drawImage(im,0,0,1920,1080);crop.drawImage(large.canvas,560,4,1328,1055,0,0,1328,1055);
   large.strokeStyle="#25ebca";large.lineWidth=6;large.strokeRect(560,4,1328,1055);
   $("waiting").hidden=true;present();
 };
 im.onerror=()=>{if(version===token){pauseView();blank("图片解码失败")}};
 im.src="data:image/jpeg;base64,"+d.frame;
}
function jump(i){pauseView();moveTo(i)}
function playView(){
 if(playback!==null)return pauseView();
 if(slot>=99)moveTo(0);
 $("play").textContent="暂停";
 playback=setInterval(()=>{if(slot>=99)return pauseView();moveTo(slot+1)},100);
}
seek.oninput=()=>jump(seek.value);$("play").onclick=playView;
$("next").onclick=()=>jump(slot+1);$("back").onclick=()=>jump(slot-1);
ticks.onclick=e=>jump(Math.floor((e.clientX-ticks.getBoundingClientRect().left)*100/ticks.clientWidth));
document.addEventListener("keydown",e=>{
 if(e.target.matches("input,button"))return;
 if(e.key==="ArrowLeft")jump(slot-1);else if(e.key==="ArrowRight")jump(slot+1);
 else if(e.code==="Space"){e.preventDefault();playView()}
});
moveTo(trace.sim?49:0);
