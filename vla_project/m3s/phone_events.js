/* M3S-PHONE-001 手动在自己的原厂网页打开，仅在本机保存操作类型和时间。
   不接管网页事件，不读取输入框、网络配置或响应正文，不发送网络请求。*/
(() => {
  'use strict';
  const title = {'/':'RoArm-M3','/horiDrag':'Horizontal Drag','/vertDrag':'Vertical Drag'};
  const here = location.pathname;
  if (location.protocol !== 'http:' ||
      !/^(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}$/.test(location.hostname) ||
      !Object.hasOwn(title,here) || document.title.trim() !== title[here] ||
      (here==='/' && !document.getElementById('anglectrl-t1'))) {
    alert('仅在已核对的自有 RoArm-M3 局域网网页使用。');
    return;
  }
  if (window.__m3sPhoneEnd) { window.__m3sPhoneEnd(); return; }
  const labels = ['B L','B R','S D','S U','E D','E U','W+ DG','W- UG','R+ DG','R- UG','G+ DG','G- UG',
    'X +','X -','Y +','Y -','Z +','Z -','T +','T -','R +','R -','G +','G -',
    'INIT','Torque OFF','Torque ON','DEFA OFF','DEFA ON','LED OFF','LED ON',
    'HORIZONTAL DRAG','VERTICAL DRAG','SEND','INPUT','MOVING CTRL','SET WIFI'];
  const log = {schema:'M3S-PHONE-001/v1', page:here, start_ms:Date.now(), events:[]};
  let serial = 0;
  const add = (what,code,stamp=Date.now(),press=undefined) =>
    log.events.push({ms:Math.round(stamp),what,code,press});
  const active = new Map();
  const handle = e => {
    if (!e.isTrusted) return;
    if (e.type==='pointerdown') {
      const element = e.target.closest('button,.text_btn,canvas,input[type=range]');
      if (!element) return;
      const id = labels.indexOf(element.textContent.trim().replace(/\s+/g,' '));
      const code = element.nodeName==='CANVAS'? 'PLANE':
        element.type==='range'?'SLIDER':id<0?'OTHER':labels[id];
      const press=++serial;
      active.set(e.pointerId,{code,press});
      add('down',code,Date.now(),press);
    } else if (active.has(e.pointerId)) {
      const {code,press}=active.get(e.pointerId);
      add(e.type==='pointerup'?'up':'cancel',code,Date.now(),press);
      active.delete(e.pointerId);
    }
  };
  const types=['pointerdown','pointerup','pointercancel'];
  types.forEach(t=>document.addEventListener(t,handle,{capture:true,passive:true}));
  // 只取同一台机械臂原厂页面已完成请求的数字命令类型。无参数、无完整网址。
  const t0=performance.now();
  function record(entries) {
    for(const entry of entries) {
      if(entry.startTime<t0 || entry.initiatorType!=='xmlhttprequest') continue;
      try {
        const u=new URL(entry.name);
        if(u.origin!==location.origin || u.pathname!=='/js') continue;
        const m=/^\s*\{\s*"T"\s*:\s*(-?\d{1,5})(?=\s*[,}])/.exec(u.searchParams.get('json')||'');
        add('request',m?'T'+m[1]:'UNKNOWN',performance.timeOrigin+entry.startTime);
      } catch {}
    }
  }
  const obs = new PerformanceObserver(list=>record(list.getEntries()));
  obs.observe({entryTypes:['resource']});
  const tag=document.createElement('div');
  tag.textContent='正在记按键 · 再次打开书签保存';
  tag.style.cssText='pointer-events:none;position:fixed;top:0;right:0;background:#146451;color:white;font:12px sans-serif;padding:3px;z-index:2147483000';
  document.body.append(tag);
  window.__m3sPhoneEnd=()=>{
    types.forEach(t=>document.removeEventListener(t,handle,true));
    record(obs.takeRecords()); obs.disconnect();
    delete window.__m3sPhoneEnd; tag.remove();
    log.end_ms=Date.now();
    log.events.sort((a,b)=>a.ms-b.ms);
    const link=document.createElement('a');
    link.download='RoArm-buttons-'+log.start_ms+'.json';
    link.href=URL.createObjectURL(new Blob([JSON.stringify(log)],{type:'application/json'}));
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),10000);
  };
})();
