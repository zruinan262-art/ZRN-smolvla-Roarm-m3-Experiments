const E=/*RESULTS*/;
$('slot').innerHTML=E.windows.map((w,i)=>'<option value="'+i+'">'+w.slot+'</option>').join('');
$('axis').innerHTML=names.map((n,i)=>'<option value="'+i+'">'+n+'</option>').join('');
function bench(){
 const g=E.groups[$('group').value],m=$('measure').value;
 put('count',g['保持姿态'].n+' 个预测步 · '+rad());
 table('baselines',['方案','MAE','RMSE',...names],Object.entries(g).map(([k,v])=>[k,num(v.mae),num(v.rmse),...v['axis_'+m].map(num)]));
 table('ranges',['轴','训练范围','留出范围','训练范围外步数','误差占比'],E.audit.ranges.map((v,j)=>[names[j],bounds([v.lo,v.hi]),bounds([v.loH,v.hiH]),v.outside+' / 110',fmt(100*v.share,1)+'%']));
 const w=E.windows[+$('slot').value],j=+$('axis').value,sel='Step '+ck[+$('step').value].step;
 put('chosen',sel);put('hist',w.valid?'恒速可用':'恒速退回保持姿态');
 const series=[w.target,...['保持姿态','恒速外推','Step 0',sel].map(k=>w.pred[k])];
 plot('overlay',series.map((s,i)=>({x:xx,y:s.map(t=>t[j]*unit),color:['#142738','#9961ba','#c68816',cols[1],cols[2]][i],dash:i===1?'6,3':i===2?'2,3':'none'})),2);
 table('trend',['Step','训练 MAE','留出 MAE','留出 RMSE'],E.trajectory.map(v=>[v.step,num(v.fit.mae),num(v.held.mae),num(v.held.rmse)]));
 table('abl',['Step · 输入','MAE','RMSE','变化量'],Object.entries(E.ablation).map(([k,v])=>[k,num(v.mae),num(v.rmse),num(v.shift)]));
}
for(const id of ['slot','axis','group','measure'])$(id).onchange=bench;
