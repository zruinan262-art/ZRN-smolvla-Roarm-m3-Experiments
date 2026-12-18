"use strict";
const $=id=>document.getElementById(id), D=JSON.parse($("input").textContent);
__AXES__
const write=(id,v)=>$(id).textContent=v, safe=(x,n=2)=>x==null?"—":x.toFixed(n);
const p=D.proof,pnp=p.pnp,test=D.trials,verified=pnp?.present?.filter(row=>row.verified)||[],current=verified.length===1?verified[0]:null;
let trial, i=0, timer,playing=false;
function row(section,label,text){
 const r=document.createElement("div"); r.className="measure";
 for(const [tag,value] of [["span",label],["strong",text]]){const e=document.createElement(tag);e.textContent=value;r.append(e)}
 $(section).append(r);
}
function select(n){
 stop();trial=test[n];i=0;
 const s=trial.stat;
 [...$("rates").children].forEach((btn,k)=>btn.setAttribute("aria-pressed",String(k===n)));
 $("timeline").hidden=false;$("seek").max=trial.frames.length-1;
 write("count",s.readback+" / "+s.slot_count);write("fps",safe(s.selected_hz)+" Hz");
 write("format","CAM-001 · 1920 × 1080 · MJPG");$("measurement").replaceChildren();$("slots").replaceChildren();
 row("measurement","相机实际读帧率",safe(s.native_read_hz)+" Hz");
 row("measurement","采样空缺",s.missed.length+" / "+s.slot_count+"　"+safe(s.missed_slot_percent,1)+"%");
 row("measurement","采样间隔偏差 P95",safe(s.abs_interval_jitter_ms?.p95)+" ms");
 row("measurement","主机读帧耗时 P95",safe(s.read_wait_ms.p95)+" ms");
 row("measurement","连续 JPEG 字节相同",s.adjacent_same_jpeg_slots.length+" 对");
 row("measurement","曝光延迟与硬件丢包率","未验证");
 for(let k=0;k<s.slot_count;k++){let bar=document.createElement("i");bar.className=s.missed.includes(k)?"lost":"";bar.title="采样时段 "+(k+1);$("slots").append(bar)}
 show(0);
}
function show(k){
 if(!trial)return;i=Math.min(Math.max(0,k),trial.frames.length-1);
 const r=trial.frames[i];$("still").src=r.img;$("still").hidden=false;$("stage").hidden=false;
 write("stage","相机读帧 #"+r.seq+"　·　采样 "+(r.slot+1));write("time",safe(r.ms/1e3,3)+" / 5.000 s");
 write("stamp",r.utc.replace("T"," ").replace("Z"," UTC"));write("wait","本帧读取 "+safe(r.read_ms)+" ms");
 $("seek").value=i;for(const [k,bar] of [...$("slots").children].entries())bar.classList.toggle("here",k===r.slot);
 for(let j=0;j<6;j++){const a=$("axis"+j),q=r.angle?.[j];a.lastChild.textContent=q==null?"—":safe(q,4);a.children[1].textContent=q==null?"无同期反馈":"设备上报"}
 if(r.sync_ms!=null)write("pair",safe(r.sync_ms)+" ms");
}
function stop(){clearTimeout(timer);playing=false;write("play","▶ 播放")}
function move(step){stop();show(i+step)}
function tick(){if(!playing)return;const f=trial.frames;if(i===f.length-1){stop();return}
 timer=setTimeout(()=>{show(i+1);tick()},(f[i+1].ms-f[i].ms)/Number($("speed").value))}
function toggle(){if(!trial)return;if(playing)return stop();if(i===trial.frames.length-1)show(0);playing=true;write("play","Ⅱ 暂停");tick()}
for(const [j,name] of axes.entries()){
 const a=document.createElement("div");a.className="axis";a.id="axis"+j;
 const label=document.createElement("span"),mark=document.createElement("em");mark.textContent="J"+(j+1);mark.style.color=colors[j];label.append(mark,name);
 const msg=document.createElement("span");msg.textContent="未收到数据";
 const v=document.createElement("b");v.className="num";v.textContent="—";a.append(label,msg,v);$("axes").append(a)
}
write("port",current?current.com+" · 已匹配":pnp?"未匹配":"待枚举");
write("context",p.episode?"Windows 观测　"+p.episode:"等待本轮 Windows 核查");
write("history",D.history);
row("device","本次设备身份",current?"同一实例，驱动正常":pnp?"未确认匹配":"尚无实时清单");
row("device","历史端口 · 16:24","COM4 · 10C4:EA60");
row("device","机械臂主电源",D.power);
if(p.field_report)row("device","Type-C · 21:40","已接 · 用户报告");
row("device","串口状态","未打开");
row("device","实机关节刷新率","未验证");
row("device","真实训练样本","0");
if(test.length){
 test.forEach((t,n)=>{const btn=document.createElement("button");btn.className="trial";btn.textContent=t.stat.requested_hz+" Hz · 5 秒";btn.onclick=()=>select(n);$("rates").append(btn)});
 $("play").onclick=toggle;$("prev").onclick=()=>move(-1);$("next").onclick=()=>move(1);
 $("seek").oninput=e=>{stop();show(Number(e.target.value))};
 $("still").onerror=()=>{stop();$("still").hidden=true;write("placeholder","图像文件无法读取");write("reason","检查本次观测包是否完整")};
 document.addEventListener("keydown",e=>{if(!["BODY","MAIN"].includes(e.target.tagName))return;if(e.code==="Space"){e.preventDefault();toggle()}else if(e.key==="ArrowLeft")move(-1);else if(e.key==="ArrowRight")move(1)});
 select(0)
}else{
 for(const speed of [10,20])row("measurement",speed+" Hz · 5 秒","未取得实测");
 row("measurement","相机时间戳","未取得");row("measurement","丢包率与延迟","未验证");
 if(p.errors?.camera){write("placeholder","本次未取得 CAM-001 图像");write("reason",p.errors.camera)}
}
