"use strict";
const $=id=>document.getElementById(id),canvas=$("scene"),graphs=[],val=[],rows=[];
const toMM=p=>p.skeleton_mm.at(-1),cap=(x,a,b)=>Math.max(a,Math.min(b,x));
let current=0,limit=0,recording=true,yaw=-.53,elev=.46,rot=null;
__PLOTS__
for(let j=0;j<6;j++){
 const row=document.createElement("div"),title=document.createElement("span"),em=document.createElement("em");
 row.className="axis";em.style.color=colors[j];em.textContent="J"+(j+1);title.append(em,axes[j]);
 const plot=document.createElement("canvas"),v=document.createElement("b");
 plot.setAttribute("aria-label","J"+(j+1)+" 角度曲线");v.className="num";v.textContent="—";
 row.append(title,plot,v);$("axes").append(row);graphs.push(plot);val.push(v);
}
function drawSignals(){
 graphs.forEach((el,j)=>{
   const state=ctx(el);if(!state)return;
   const [c,w,h]=state;
   if(!rows.length){stroke(c,[[2,h/2],[w-2,h/2]],"#c5d4dc",1,[3,4]);return}
   const v=rows.map(p=>p.q[j]),lo=Math.min(...v)-.005,hi=Math.max(...v)+.005;
   const pts=v.map((q,i)=>[4+(w-8)*(1-(v.length-1-i)/99),h-4-(h-8)*(q-lo)/(hi-lo)]);
   stroke(c,pts,colors[j],1.6);dot(c,pts.at(-1),3,colors[j]);
 });
 scene();
}
function feedback(p){
 if(!p){
   if(rows.length){
     rows.length=0;current=limit=0;val.forEach(v=>v.textContent="—");ctx(canvas);
     for(const i of ["reported","tcp","gripper","torque","sync","comm"])$(i).textContent="未知";
     $("voltage").textContent="未知 / 未知";$("rxrate").textContent="未开口";
     $("empty").hidden=false;$("top").disabled=$("reset").disabled=true;$("proof").textContent="等待数据";drawSignals();
   }
   return
 }
 if(!Array.isArray(p.q)||p.q.length!==6||!p.q.every(Number.isFinite)||p.action!==null||
    !Array.isArray(p.skeleton_mm)||p.skeleton_mm.length!==8||
    !p.skeleton_mm.every(a=>Array.isArray(a)&&a.length===3&&a.every(Number.isFinite)))return feedback(null);
 if(p.rx_ns===rows.at(-1)?.rx_ns)return;
 if(rows.length&&p.rx_ns<rows.at(-1).rx_ns)feedback(null);
 rows.push(p);if(rows.length>100)rows.shift();limit=rows.length;current=limit-1;
 $("proof").textContent="板端值 · 新鲜度未知";$("empty").hidden=true;$("top").disabled=$("reset").disabled=false;
 val.forEach((v,j)=>v.textContent=(p.q[j]*180/Math.PI).toFixed(2)+"°");
 $("reported").textContent=p.xyz_mm.map(x=>x.toFixed(1)).join(" / ");
 $("gripper").textContent="开度角 "+val[5].textContent;
 $("voltage").textContent="未知 / "+(p.volts==null?"未知":p.volts.toFixed(2)+" V");
 $("torque").textContent=p.torque.map(v=>v===1?"开":v===0?"关":"?").join(" · ");
 $("rxrate").textContent=p.rx_hz==null?"待测":p.rx_hz.toFixed(2)+" FPS";
 $("sync").textContent=p.arrival_ms==null?"未知":"仅到达差 "+p.arrival_ms.toFixed(1)+" ms";
 drawSignals();
}
drawSignals();window.addEventListener("resize",drawSignals);
const large=$("raw").getContext("2d"),crop=$("crop").getContext("2d");
let last=0,lastUpdate=0,ended=false,timer,failures=0;
function blank(text){
 large.clearRect(0,0,1920,1080);crop.clearRect(0,0,crop.canvas.width,crop.canvas.height);
 $("waiting").hidden=false;$("waiting").textContent=text;$("native").textContent="—";$("stamp").textContent="—";
 $("mode").className="tag warn";$("mode").textContent=text;$("light").textContent="亮度 —";feedback(null);
}
const headers={"X-Observe":"M1"};
async function refresh(){
 const start=performance.now();
 try{
   const resp=await fetch("/frame?shown="+last+"&visible="+Number(!document.hidden),
    {headers,cache:"no-store",signal:AbortSignal.timeout(3000)});
   if(!resp.ok)throw Error();
   const data=JSON.parse(resp.headers.get("X-M1"));
   if(data.stage==="STOPPED"){ended=true;blank("相机已停止");return}
   if(data.stage==="PREVIEW"){
     $("counterName").textContent="本次预览 · 未录像";
     $("count").textContent=data.seq+" 帧";$("meter").hidden=true;
   }else{
     $("count").textContent=data.count+" / 100 帧";$("bar").style.width=data.count+"%";
   }
   $("free").textContent=(data.free/1073741824).toFixed(2)+" GiB";
   $("identity").textContent=data.port?"CP210x · "+data.port:"身份未核实";
   if(data.stage==="RESTART"||data.stage==="WAIT"){blank(data.stage==="WAIT"?"等待相机":"相机正在重启");return}
   if(data.age>1000||!data.seq){blank("等待有效新帧");return}
   if(resp.status===204){if(performance.now()-lastUpdate>1250)blank("画面已过期");return}
   const img=await createImageBitmap(await resp.blob());
   try{
     if(ended)return;
     if(img.width!==1920||img.height!==1080||!Array.isArray(data.roi)||data.roi.length!==4)throw Error();
     const [x,y,w,h]=data.roi;
     if(!data.roi.every(Number.isInteger)||x<0||x>800||x+w!==1888||y!==4||h!==1055||
        (data.stage!=="PREVIEW"&&String(data.roi)!=="__ACTIVE_XYWH__"))throw Error();
     if(crop.canvas.width!==w||crop.canvas.height!==h){
       crop.canvas.width=w;crop.canvas.height=h;crop.canvas.parentNode.style.aspectRatio=w+"/"+h;
       $("dimensions").textContent=w+" × "+h;$("origin").textContent="起点 ("+x+", "+y+")";
     }
     large.drawImage(img,0,0);crop.drawImage(img,x,y,w,h,0,0,w,h);
     large.strokeStyle="#36ffd3";large.lineWidth=6;large.strokeRect(...data.roi);
   } finally{img.close()}
   $("waiting").hidden=true;$("mode").className="tag";
   $("mode").textContent=({WARM:"实时预览",TEST:"相机短测中",LIVE:"实时预览 · 已重启",PREVIEW:"实时预览 · 新 ROI"})[data.stage];
   $("native").textContent=data.hz==null?"测量中":data.hz.toFixed(2)+" FPS";
   $("stamp").textContent=new Date(data.utc_ms).toISOString().slice(11,23)+" UTC";
   $("seq").textContent="源帧 #"+data.seq;$("light").textContent="亮度 "+data.luma.toFixed(1)+" / 255";
   feedback(data.joint);
   last=data.seq;lastUpdate=performance.now();failures=0;
 }catch(e){
   if(!ended){blank("预览已断开");if(++failures>=8)ended=true}
 }finally{
   if(!ended)timer=setTimeout(refresh,failures?850:Math.max(8,95-(performance.now()-start)))
 }
}
async function closeCamera(){
 if(ended)return;
 ended=true;clearTimeout(timer);blank("正在关闭相机");
 try{
   const res=await fetch("/close",{method:"POST",headers,signal:AbortSignal.timeout(5000)});
   if(!res.ok)throw Error();
   blank("相机已关闭");
 }catch(e){blank("连接已断开 · 请核对相机状态")}
}
$("exit").onclick=closeCamera;
window.addEventListener("keydown",e=>{if(["q","Q","Escape"].includes(e.key))closeCamera()});
refresh();
