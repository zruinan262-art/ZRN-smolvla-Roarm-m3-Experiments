const $=id=>document.getElementById(id),fmt=(v,n=2)=>v==null?'—':Number(v).toFixed(n),put=(id,s)=>$(id).textContent=s
const show=arm($('arm')),names={target:'人工示教',hold:'保持',velocity:'恒速',first:'第一轮 1000',base:'原始模型',best:'第二轮 '+lab.best,final:'第二轮最终 '+lab.end.step,reference01:'第二轮 '+lab.best}
function ballIndex(){let i=Math.floor((+$('task').value-1)/2);return layout==='D'?[1,2,0][i]:i}
for(const [code,w] of Object.entries(lab.dpanel))for(const seq of Object.values(w.models))for(const v of seq){
 let b=v.pos[[1,2,0][Math.floor((+code-1)/2)]]
 v.dist=Math.hypot(...b.map((u,i)=>u-v.tcp[i]))*1000
}
const options=(id,o)=>$(id).replaceChildren(...Object.entries(o).map(([k,t])=>new Option(t,k)))
const tasks=Object.fromEntries(lab.langs.map((s,i)=>['0'+(i+1),s]))
const table=(id,cols,rows)=>$(id).innerHTML='<table><tr>'+cols.split(' ').map(x=>'<th>'+x+'</th>').join('')+'</tr>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</table>'
const stages=['接近','闭合','搬运','张开']

let wins=challenge.all.filter(x=>x.success).length
put('ratio','动力学成功 '+wins+' / '+challenge.all.length+'（'+fmt(wins/challenge.all.length*100)+'%）。运动学对照单列，不计物理成功率。')
table('goal','任务 成功/尝试 成功率 选中轮次 最近mm 目标球最大位移mm 结果 额外违规',Object.keys(tasks).map(t=>{let h=challenge.tasks[t],v=h.best;return [t,h.passed+'/'+h.tried,fmt(h.passed/h.tried*100)+'%',v.attempt,fmt(v.nearest),fmt(v.max_ball_displacement_mm),v.reason,v.issues.join('、')||'—']}))
options('task',tasks);options('metric',{'全部':'全部任务',...tasks});options('axis',['J1','J2','J3','J4','J5','J6'])
let a,b,playing=false,k=0,next=0,image,layout
function stop(){playing=false;put('play','播放')}
function draw(){
 const v=a[k];$('seek').value=k
 show(v,a.slice(0,k+1).map(x=>x.tcp),'#008779',layout)
 put('timer',fmt(k/5,1)+' 秒　步 '+k+' / '+(a.length-1))
 put('tcp','TCP · '+v.tcp.map(x=>fmt(x*1000,1)).join(' / ')+' mm')
 put('distance','目标距离 '+fmt(v.dist,1)+' mm')
 put('joint','目标球 XYZ (mm) '+v.pos[ballIndex()].map(x=>fmt(x*1000,1)).join(' / ')+'　　'+v.q.map((x,i)=>'J'+(i+1)+' '+fmt(x,1)+'°').join('　'))
 let src=image(k);$('photo').hidden=!src;if(src && $('photo').getAttribute('src')!==src)$('photo').src=src
 for(const id of ['dist','qchart','grip']){let m=$(id+'Marker');if(m){let x=+m.dataset.l+k/5*m.dataset.factor;m.setAttribute('x1',x);m.setAttribute('x2',x)}}
}
function charts(){
 for(let [id,f] of [['dist',v=>v.dist],['qchart',v=>v.q[$('axis').value]],['grip',v=>v.q[5]]]){
  plot(id,[b,a].map((r,i)=>({x:r.map((v,l)=>l/5),y:r.map(f),color:['#cf672d','#008779'][i],dash:i?'':'6 4'})),(a.length-1)/5,k/5)
 }
}
function load(){
 stop();k=0;let m=$('mode').value,t=$('task').value,u=$('model').value
 layout=m==='d'?'D':'E'
 if(m==='goal'){
  let v=challenge.tasks[t].best,r=challenge.traces[t];a=r.frames;b=a
  image=i=>r.src+'/'+String(Math.min(r.last,Math.floor(i/v.execute))).padStart(3,'0')+'.png'
  put('note','第 '+v.attempt+' 次 · '+v.reason+' · seed '+v.seed+' · 每块执行 '+v.execute+' 步 · 仅显示实际执行轨迹')
  put('event',v.issues.join('、')||'未检出违规')
 }else if(m==='bullet'||m==='ref'){
  let n=m==='bullet'?'bullet'+t:u
  a=lab.tracks[n];b=m==='bullet'?a:lab.tracks[n==='first'?'reference01':'first']
  image=i=>n==='first'?'../M2-014/visual/sim'+String(Math.min(188,i>>1)).padStart(3,'0')+'.png':'simulation/'+n+'/'+String(m==='bullet'?Math.min(75,Math.floor(i/5)):Math.min(188,i>>1)).padStart(3,'0')+'.png'
  put('note',m==='bullet'?'第二轮 '+lab.best+' · 动态球体，受限虚拟关节。仅显示当前执行轨迹。':'两轮运动学对照 · 均执行前两步。静态物体，无接触求解。')
  let v=lab.stats[n]
  put('event','最近 '+fmt(v.minimum)+' mm（'+v.at+' 秒），几何筛选后 '+fmt(v.valid_min)+' mm。'+(m==='bullet'?reason(v):'穿桌 '+v.table[1]+' 帧，穿目标球 '+v.sphere[1]+' 帧。'))
 }else{
  let w=m==='d'?lab.dpanel[t]:lab.windows[t][+$('slot').value]
  a=w.models[u];b=w.models[u==='target'?(m==='d'?lab.best:'best'):'target'];image=()=>null
  put('event','真实关节观测，实拍未公开 · '+w.ep+' #'+w.slot+'　橙线为'+(u==='target'?'第二轮最佳':'人工示教'))
  put('note','单个完整窗口。场景物体静止，仅作位置参考。人工示教是辅助关节反馈，模型输出未实际执行。')
 }
 $('seek').max=a.length-1;charts();draw()
}
function setup(){
 let m=$('mode').value
 if(m==='ref')$('task').value='01'
 $('task').disabled=m==='ref';$('slot').hidden=m!=='e';$('model').hidden=m==='bullet'||m==='goal'
 if(m==='ref')options('model',{reference01:names.reference01,first:names.first})
 if(m==='e'){options('slot',lab.windows[$('task').value].map(v=>'#'+v.slot));options('model',Object.fromEntries(['best','first','target','base','final','hold','velocity'].map(k=>[k,names[k]])))}
 if(m==='d'){options('model',Object.fromEntries([['target','人工示教'],...lab.selection.history.map(v=>[v.step,'第二轮 '+v.step])]));$('model').value=lab.best}
 load()
}
$('axis').onchange=charts;$('task').onchange=$('mode').onchange=setup;$('slot').onchange=$('model').onchange=load
$('play').onclick=()=>{if(playing)return stop();if(k===a.length-1)k=0;playing=true;put('play','暂停');next=0;draw()}
$('reset').onclick=()=>{stop();k=0;draw()};$('seek').oninput=()=>{k=+$('seek').value;draw()}
function tick(time){if(playing&&time>=next){if(k===a.length-1)stop();else{k++;draw();next=time+200/Number($('speed').value)}}requestAnimationFrame(tick)}
function reason(v){return v.placed?'放置成功':v.grasp!=null?'夹持后未放置':v.contact[1]?'接触未稳定':'无目标接触'}
table('phys','任务 最接近颜色 最近mm 筛选后mm 接触帧 双指帧 抬升秒 穿桌帧 结果',Object.keys(tasks).map(t=>{let v=lab.stats['bullet'+t];return [t,v.nearest_color,fmt(v.minimum),fmt(v.valid_min),v.contact[1],v.bilateral[1],fmt(v.lift),v.table[1],reason(v)]}))
$('metric').onchange=()=>table('scores','模型 MAE RMSE 运动 J3 J4 J6 接近 闭合 搬运 张开 越限% 推理秒',Object.entries(lab.scores).map(([k,r])=>{let w=r[$('metric').value];return [names[k],...[w.all.mae,w.all.rmse,w.moving?.mae,...[2,3,5].map(j=>w.all.axis[j]),...stages.map(x=>w.stages[x]?.mae),100*w.limit_rate,w.seconds?.[1]].map(v=>fmt(v))]}))
function language(){
 let key=$('phase').value,seed=+$('seed').value-7014,stat=[]
 $('langplot').replaceChildren()
 for(let name of ['first','best']){
  let v=lab.lang[name][key],svg=tag('svg',{viewBox:'0 0 480 310'});$('langplot').append(svg)
  svg.append(tag('text',{x:15,y:20},names[name]))
  for(let i=-2;i<=2;i++){svg.append(tag('path',{d:'M20 '+(165+i*64)+'h440 M'+(240+i*64)+' 30v260',stroke:'#d6e0e5'}));svg.append(tag('text',{x:235+64*i,y:306},i*50+' '))}
  v.paths[seed].forEach((tr,j)=>svg.append(tag('polyline',{points:'240,165 '+tr.map(p=>(240+1.28*(p[1]-v.origin[1]))+','+(165-1.28*(p[0]-v.origin[0]))).join(' '),fill:'none',stroke:['#d63b28','#00854b','#346abb'][j>>1],'stroke-width':3,'stroke-dasharray':j%2?'5 4':''})))
  stat.push([names[name],fmt(v.lang_sd_mm),fmt(v.seed_sd_mm),v.colors_ordered+'/6',v.left_above_right+'/9'])
 }
 table('langstat','模型 指令波动mm 种子波动mm 三色方向排序 左右方向排序',stat)
}
$('phase').onchange=$('seed').onchange=language
put('sampling',lab.sample.total+' 次采样，覆盖 '+lab.sample.unique+' 个不同窗口。六任务抽取次数 '+Object.keys(tasks).map(t=>lab.sample.task[t]).join(' / ')+'。')
put('summary','第二轮 '+lab.end.step+' 步　·　D 选出 '+lab.best+' 步　·　历史 E 共同五步 MAE '+fmt(lab.scores.best['全部'].all.mae)+'°　·　红球左框 '+challenge.tasks['01'].best.reason)
setup();language();$('metric').onchange();requestAnimationFrame(tick)
