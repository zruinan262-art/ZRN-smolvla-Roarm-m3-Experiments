/* M3S-PHONE-003 只观察指定原厂页的触摸，重复打开可退出。 */
(()=>{
 'use strict';
 const base='__COMPUTER__';
 const titles={'/':'RoArm-M3','/horiDrag':'Horizontal Drag','/vertDrag':'Vertical Drag'};
 if(window.__m3s003Stop){window.__m3s003Stop();return}
 if(!__ORIGINS__.includes(location.origin)||titles[location.pathname]!==document.title.trim()||
   (location.pathname==='/'&&!document.getElementById('anglectrl-t1'))){
    alert('只在已核对的本机 RoArm-M3 原厂页面使用');return
 }
 const pin=prompt('输入电脑看板显示的八位配对码');
 if(!/^\d{8}$/.test(pin||''))return;
 const keys=__LABELS__;
 const note=document.createElement('span');
 note.setAttribute('role','status');
 note.style.cssText='pointer-events:none;position:fixed;right:4px;top:4px;background:#134344;color:#fff;padding:3px 7px;font:12px sans-serif;z-index:2147483646;border-radius:5px';
 note.textContent='正在连接电脑';
 document.body.appendChild(note);
 const held=new Map(),queue=[];
 const hooks=['pointerdown','pointerup','pointercancel'];
 let closed=false,busy=false,token='',sequence=0,clock;
 function stop(){
   closed=true;clearInterval(clock);
   hooks.forEach(type=>document.removeEventListener(type,observe,true));
   window.removeEventListener('pagehide',stop);
   held.clear();queue.length=0;token='';note.remove();delete window.__m3s003Stop;
 }
 function observe(e){
   if(!e.isTrusted||!token||closed)return;
   if(e.type==='pointerdown'){
     const elem=e.target.closest('button,.text_btn,canvas,input[type=range]');
     if(!elem)return;
     const label=elem.tagName==='CANVAS'?'PLANE':(elem.type==='range'?'SLIDER':elem.textContent.trim().replace(/\s+/g,' '));
     if(keys.includes(label))held.set(e.pointerId,[label,Date.now(),performance.now()]);
   }else if(held.has(e.pointerId)){
     const [label,began,mono]=held.get(e.pointerId);
     held.delete(e.pointerId);
     if(queue.length>=256){stop();return}
     queue.push([++sequence,label,began,Math.min(3600000,Math.max(0,Math.round(performance.now()-mono))),e.type==='pointercancel']);
     setTimeout(flush,0);
   }
 }
 async function send(path,data){
   const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),2200);
   try{
     const resp=await fetch(base+path,{method:'POST',body:JSON.stringify(data),credentials:'omit',
       referrerPolicy:'no-referrer',cache:'no-store',redirect:'error',signal:controller.signal,
       headers:{'Content-Type':'text/plain;charset=UTF-8'}});
     if(!resp.ok)throw new Error('unavailable');
     return await resp.json();
   }finally{clearTimeout(timer)}
 }
 async function flush(){
   if(closed||busy||!token)return;
   busy=true;
   try{
     const batch=queue.slice(0,24);
     const reply=await send('/events',{token,events:batch});
     if(closed)return;
     if(!Number.isSafeInteger(reply.last))throw Error();
     while(queue.length&&queue[0][0]<=reply.last)queue.shift();
     note.textContent='电脑已连接 · 再点书签退出';
   }catch{if(!closed)note.textContent='电脑连接中断'}finally{busy=false}
 }
 window.__m3s003Stop=stop;
 window.addEventListener('pagehide',stop,{once:true,passive:true});
 send('/join',{pin}).then(({session})=>{
   if(closed)return;
   if(!session)throw Error();
   token=session;
   hooks.forEach(type=>document.addEventListener(type,observe,{capture:true,passive:true}));
   clock=setInterval(flush,1800);flush()
 }).catch(()=>{if(!closed){note.textContent='未配对，请核对网络和配对码';setTimeout(stop,3500)}});
})()
