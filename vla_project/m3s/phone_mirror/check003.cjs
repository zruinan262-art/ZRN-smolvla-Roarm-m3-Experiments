/* 只在回环地址中加载网页副本。原厂角度键的请求由内存对象拦下。 */
const {chromium}=require("playwright"), fs=require('node:fs'), assert=require('node:assert/strict');
const settings=JSON.parse(fs.readFileSync(0,'utf-8'));
const {display,phone,source,fixture}=settings;
const text=fs.readFileSync(source,'utf8').replaceAll('\r','').split('\n');
const fragment=text.slice(1,361).join('\n');
assert(!fragment.includes('<script')&&!fragment.includes('cmdInit('));
const original=text.slice(1148,1166).join('\n').split('function showWarn')[0].trim();
assert(original.startsWith('function cmdSend(')&&original.endsWith('}'));
const html=fragment+'</div></div></div></section></div></main></body></html>';
const output={scope:"LOOPBACK ONLY",outside:0,physical_commands:0,blocked_unexpected:0,adapter:'LOCKED'};
(async()=>{
 const browser=await chromium.launch({headless:true});
 try {
  const ctx=await browser.newContext({viewport:{width:412,height:900},hasTouch:true,isMobile:true,serviceWorkers:'block'});
  let dropReply=true;
  await ctx.route('**/*',async route=>{
    const r=route.request(),u=new URL(r.url());
    if(r.url()===fixture+'/'&&r.isNavigationRequest())return route.continue();
    if(u.hostname!=='127.0.0.1'){output.outside++;return route.abort()}
    if(u.origin===display&&['/','/state'].includes(u.pathname)&&r.method()==='GET')return route.continue();
    if(u.origin===phone&&['/','/pair','/join','/events'].includes(u.pathname)){
      if(u.pathname==='/join')console.error('joinURL',r.method(),r.headers().origin);if(u.pathname==='/events'&&r.method()==='POST'){
        const data=JSON.parse(r.postData());
        assert.deepEqual(Object.keys(data).sort(),['events','token']);
        if(data.events.length&&dropReply){
          dropReply=false;await route.fetch();return route.abort('failed');
        }
      }
      return route.continue();
    }
    output.blocked_unexpected++;return route.abort();
  });
  const pc=await ctx.newPage(),mobile=await ctx.newPage(),page=await ctx.newPage();
  await pc.setViewportSize({width:1260,height:825});
  await pc.goto(display);await pc.waitForFunction(()=>document.querySelector('#pin').textContent.length===8);
  const pin=await pc.locator('#pin').textContent();
  await mobile.goto(phone+'/#'+pin);
  await mobile.waitForFunction(()=>document.querySelector('#result').textContent.includes('配对成功'),null,{timeout:4200});
  assert.equal(await mobile.evaluate(()=>location.hash),'');
  await pc.waitForFunction(()=>document.querySelector('#phone').textContent==='已配对',null,{timeout:4000});
  output.pair_ok=true;
  const code=await mobile.locator('textarea').inputValue();
  page.on('console',e=>{if(e.type()==='error')console.error(e.text().slice(0,220))});page.on('pageerror',e=>console.error('page error',e.name,e.message.slice(0,64)));
  page.on('response',resp=>{if(resp.url().startsWith(phone))console.error('socket',new URL(resp.url()).pathname,resp.status())});
  page.on('requestfailed',req=>console.error('requestfailed',req.resourceType(),req.failure()?.errorText));
  page.on('dialog',async dlg=>{console.error('dialog',dlg.type());if(dlg.type()==='prompt')await dlg.accept(pin);else await dlg.dismiss()});
  const cdp=await ctx.newCDPSession(page);
  async function load(){
    await page.goto(fixture);
    await page.evaluate(()=>{
      window.historyTap=[];window.isOvercurrent=window.isOvertemperature=window.isOvervoltage=false;
      window.XMLHttpRequest=class {
        open(m,url){if(m!=='GET'||!url.startsWith('js?json='))throw Error('unexpected');const d=JSON.parse(url.slice(8));this.data=[d.axis,d.cmd]}
        send(){window.historyTap.push(this.data)}
      };
    });
    await page.addScriptTag({content:original});
  }
  const read=()=>page.evaluate(()=>window.historyTap.splice(0));
  async function run(){
   const btn=page.locator('button.btn-num');assert.equal(await btn.count(),12);
   const taps=[];
   for(let i=0;i<12;i++){
     await btn.nth(i).tap();await page.waitForTimeout(35);
     const items=await read();assert.equal(items[0][0],Math.floor(i/2)+1);assert.equal(items[0][1],i%2+1);
     assert.equal(items.at(-1)[1],0);taps.push(items)
   }
   const box=await btn.first().boundingBox();
   async function point(type){return cdp.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchStart'?[{x:box.x+box.width*.5,y:box.y+box.height*.5,id:1}]:[]})}
   await point('touchStart');await page.waitForTimeout(590);await point('touchEnd');await page.waitForTimeout(50);
   const hold=await read();
   await point('touchStart');await point('touchCancel');await page.waitForTimeout(40);const cancel=await read();
   return {taps,hold,cancel};
  }
  await load();const before=await run();
  await load();await page.evaluate(s=>{location.href=s},code);
  await page.waitForTimeout(450);
  console.error('join status',await page.evaluate(()=>[typeof window.__m3s003Stop,document.title,!!document.getElementById('anglectrl-t1'),document.body.lastChild?.textContent?.slice(0,26)]));
  await page.waitForFunction(()=>window.__m3s003Stop&&document.body.innerText.includes('电脑已连接'),null,{timeout:4500});
  const during=await run();
  await pc.waitForFunction(()=>document.querySelector('#total').textContent==='13'&&document.querySelector('#cancel').textContent==='1',null,{timeout:6300});
  const totals=await pc.evaluate(()=>['total','short','long','cancel'].map(k=>Number(document.getElementById(k).textContent)));
  assert.deepEqual(totals,[13,12,1,1]);assert.deepEqual(before,during);
  assert.equal(dropReply,false);output.simulated_lost_ack_recovered=true;
  output.counts=totals;output.same_sequences=true;output.sample_first=before.taps[0];output.sample_hold=before.hold;output.cancel_sequence=before.cancel;
  output.duplicate_mouse_pairs=before.taps.filter(x=>x.length===4).length;
  await page.evaluate(s=>{location.href=s},code);
  await page.waitForFunction(()=>!window.__m3s003Stop,null,{timeout:3200});
  await page.locator('button.btn-num').first().tap();await page.waitForTimeout(80);
  assert.deepEqual(await read(),before.taps[0]);output.after_detach_ok=true;
  assert.equal(output.outside,0);assert.equal(output.blocked_unexpected,0);
  console.log(JSON.stringify(output));await ctx.close();
 }finally{await browser.close()}
})().catch(e=>{console.error(e.name,e.message.split('\n')[0].slice(0,100),e.stack.split('\n').filter(s=>s.includes('check003.cjs')).at(-1));process.exitCode=1});
