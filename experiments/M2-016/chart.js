const SVG='http://www.w3.org/2000/svg';
function tag(name,attrs,text=''){const node=document.createElementNS(SVG,name);for(const [key,value] of Object.entries(attrs))node.setAttribute(key,value);if(text)node.textContent=text;return node}
function plot(id,series,extent,at=null,dots=false,hatch=null,unit=" s"){
 const compact=innerWidth<680,W=Math.max(295,$(id).clientWidth||960),H=compact?205:(dots?185:256),l=55,r=13,top=15,b=31,w=W-l-r,h=H-top-b;
 const svg=tag('svg',{viewBox:'0 0 '+W+' '+H,role:'img','aria-label':$(id).getAttribute('aria-label')||'按时间排列的数值'});
 const vals=series.flatMap(s=>s.y).filter(Number.isFinite);
 if(!vals.length){put(id,'暂无实测点');return}
 const mn=Math.min(...vals),mx=Math.max(...vals),pad=Math.max((mx-mn)*.12,.0005);
 const X=t=>l+w*t/Math.max(.000001,extent),Y=q=>top+(mx+pad-q)/(mx-mn+2*pad)*h;
 if(hatch!=null){
  svg.append(tag('rect',{x:X(hatch),y:top,height:h,width:W-r-X(hatch),fill:'#fff3de'}));
  svg.append(tag('text',{x:(X(hatch)+W-r)/2,y:top+18,'text-anchor':'middle'},compact?'缺录':'无连续反馈'));
 }
 for(let n=0;n<=4;n++){const y=top+n*h/4;svg.append(tag('line',{x1:l,y1:y,x2:W-r,y2:y,stroke:'#dee8e6'}));
 svg.append(tag('text',{x:l-8,y:y+4,'text-anchor':'end'},fmt(mx+pad-n*(mx-mn+2*pad)/4,mx-mn>.2?2:3)))}
 let n=compact?3:6;
 for(let i=0;i<=n;i++)svg.append(tag('text',{x:X(extent*i/n),y:top+h+21,'text-anchor':i===0?'start':i===n?'end':'middle'},fmt(extent*i/n,extent>10?0:2)+unit));
 for(const s of series){
  if(dots||s.y.length===1){const g=tag('g',{fill:s.color,opacity:'.85'});s.y.forEach((v,i)=>g.append(tag('circle',{cx:X(s.x[i]),cy:Y(v),r:dots?1.65:3.5})));svg.append(g)}
  else svg.append(tag('polyline',{points:s.y.map((v,i)=>X(s.x[i])+','+Y(v)).join(' '),fill:'none',stroke:s.color,'stroke-width':s.thin?1.65:2.4,'stroke-linejoin':'round','stroke-linecap':'round','stroke-dasharray':s.dash||'none'}));
 }
 if(at!==null){let line=tag('line',{id:id+'Marker',x1:X(at),x2:X(at),y1:top,y2:top+h,stroke:'#9a421d','stroke-width':1.5,'stroke-dasharray':'4,3'});svg.append(line);
   line.dataset.l=l;line.dataset.factor=w/Math.max(.000001,extent)}
 $(id).replaceChildren(svg);
}
