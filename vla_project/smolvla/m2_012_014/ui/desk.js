const fmt=(n,p)=>n.toFixed(p)
const $=id=>document.getElementById(id),put=(id,s)=>$(id).textContent=s,colors=['#08796d','#c36720','#335acc'],views=[],items=dataset.items
const teacher=$("kind").textContent
let last=10,row,tracks,k=0,playing=false,t=0
put('summary',dataset.summary)
for(let j=0;j<3;j++){
 const a=document.createElement('article')
 a.innerHTML='<h3 style="color:'+colors[j]+'" id="title'+j+'"></h3><div class=stage><canvas width=650 height=546></canvas><canvas width=650 height=546></canvas></div><div class=stat id="s'+j+'"></div>'
 $('arms').append(a);views.push(arm(a.querySelector('canvas')))
}
function options(id,pairs){$(id).replaceChildren(...pairs.map(([v,s])=>new Option(s,v)))}
options('task',[...new Set(items.map(r=>r.task))].map(n=>[n,n+' · '+['红球左框','红球右框','绿球左框','绿球右框','蓝球左框','蓝球右框'][Number(n)-1]]))
function choose(){
 options('sample',items.map((r,i)=>[i,r]).filter(([i,r])=>r.task===$('task').value).map(([i,r])=>[i,r.mode+' #'+r.slot]))
 selectRow()
}
function selectRow(){
 row=items[Number($('sample').value)]
 options('ck',Object.keys(row.traces).filter(n=>+n>0).map(n=>[n,'Step '+n+(+n===dataset.best?' ★':'')]))
 $('ck').value=String(dataset.best);$('frame').src=row.img;put('lang',row.lang);put('info',row.ep+' · 布局 '+row.layout+' · 时隙 '+row.slot+' · 估计阶段 '+row.stage)
 change()
}
function change(){
 tracks=['human','0',$('ck').value].map(key=>row.traces[key])
 ;['人工实测','原始模型 · Step 0','微调模型 · Step '+$('ck').value].forEach((s,j)=>put('title'+j,s))
 last=tracks[2].length-1;$('seek').max=last
 $('arms').className=row.sim?'trio sim':'trio'
 put('kind',row.sim?'运动学反馈 · 真实初态，模型预测驱动后续状态。每两步重绘图像，球固定，无接触求解。轨迹显示最近四秒。':teacher)
 playing=false;k=0;draw();graphs()
}
function draw(){
 const idx=(Number(row.task)-1)>>1,b=scene.balls[row.layout==='D'?[1,2,0][idx]:idx],xyz=a=>a.map(v=>Math.round(v*1000)).join(' / ')
 put('target','目标球估计 XYZ '+xyz(b)+' mm　·　J6 为夹爪开度角，距离取 TCP 到球心。')
 tracks.forEach((tr,j)=>{
  if(!tr)return
  if(row.sim)$('frame').src='visual/sim'+String(Math.max(0,Math.floor((k-1)/2))).padStart(3,'0')+'.png'
  let f=tr[k];views[j](f,tr.slice(Math.max(0,k-20),k+1).map(x=>x.tcp),colors[j],row.layout)
  $('s'+j).innerHTML='J1–6　'+f.q.map(x=>x.toFixed(1)+'°').join('　')+'<br>XYZ　'+xyz(f.tcp)+' mm<br>距球心 <b>'+Math.round(1000*Math.hypot(...b.map((x,i)=>x-f.tcp[i])))+' mm</b>　开度 '+f.q[5].toFixed(1)+'°'
 })
 $('seek').value=k;put('count','步 '+k+' / '+last+'　'+(k/5).toFixed(1)+' s')
}
function graphs(){
 $('charts').innerHTML=Array.from({length:6},(_,i)=>'<div><b>J'+(i+1)+' · °</b><div id="plot'+i+'"></div></div>').join('')
 for(let i=0;i<6;i++)plot('plot'+i,tracks.map((tr,j)=>tr&&({x:tr.map((v,n)=>n/5),y:tr.map(v=>v.q[i]),color:colors[j]})).filter(Boolean),last/5)
}
$('task').onchange=choose;$('sample').onchange=selectRow;$('ck').onchange=change
$('play').onclick=()=>{if(k===last)k=0;t=performance.now();playing=true;draw()}
$('pause').onclick=()=>playing=false;$('reset').onclick=()=>{k=0;$('play').onclick()}
$('seek').oninput=()=>{playing=false;k=+$('seek').value;draw()}
function tick(now){if(playing&&now-t>=200/+$('speed').value){t=now;k++;draw();if(k===last)playing=false}requestAnimationFrame(tick)}
choose();window.onresize=graphs;requestAnimationFrame(tick)
function languagePlot(){
 const phase=$('phase').value||'approach',o=contrasts[phase],ys=o.y[+$('seed').value||0]
 $('sceneImg').src='visual/'+phase+'.png'
 plot('langPlot',ys.map((y,i)=>({x:Array.from({length:11},(_,j)=>j/5),y:[0,...y],color:['#c74339','#087863','#2d64ba'][i>>1],dash:i%2?'6 4':'none'})),2)
 put('langValues','EP38 #'+o.slot+'　末步 ΔY　'+ys.map((y,i)=>['红','绿','蓝'][i>>1]+['左','右'][i%2]+' '+y[9].toFixed(1)).join('　'))
}
$('phase').onchange=$('seed').onchange=languagePlot
languagePlot()
