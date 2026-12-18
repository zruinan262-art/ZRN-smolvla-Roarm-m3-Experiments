/* 仅以本地文件和 Playwright 路由替身检查，禁止实际网络请求。 */
const {chromium}=require("playwright"),fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),
      {pathToFileURL}=require("node:url");
const src=path.resolve(process.argv[2]),dest=path.resolve(process.argv[3]);
const html=path.join(src,"review.html");
const offline=JSON.parse(fs.readFileSync(path.join(src,"readback.json")));
assert.equal(offline.kind,"SYNTHETIC_TEST");
const write=(name,v)=>fs.writeFileSync(path.join(dest,name),v,{flag:"wx"});
const errors=[],checks=[],mark=name=>checks.push(name);
(async()=>{
 const browser=await chromium.launch({headless:true,args:["--disable-gpu","--disable-background-networking","--no-proxy-server"]});
 try {
  const p=await browser.newPage({viewport:{width:1440,height:1110},serviceWorkers:"block"});
  p.setDefaultTimeout(5500);
  p.on("pageerror",e=>{errors.push(e.message);process.stderr.write(e.message+"\n")});
  const url=pathToFileURL(html).href;
  const trips=[];
  await p.context().setOffline(true);
  p.on("request",r=>{if(/^https?:/.test(r.url()))trips.push(r.url())});
  if(process.env.M1_HTML_MEMORY==="1"){
    await p.setContent(fs.readFileSync(html,"utf8"),{timeout:26000,waitUntil:"domcontentloaded"});
  }else await p.goto(url,{timeout:29000,waitUntil:"domcontentloaded"});
  const at=async i=>p.waitForFunction(k=>document.body.dataset.slot===String(k),i);
  await at(49);
  assert.match(await p.textContent("#mode"),/合成演练/);
  assert.equal(await p.locator("#ticks span").count(),100);
  assert.equal(await p.locator("#ticks .late").count(),4);
  assert.equal(await p.locator(".lead button:disabled").count(),5);
  assert.equal(await p.textContent("#free"),"100 / 0");
  assert.ok((await p.locator("#axes b").allTextContents()).every(v=>v.includes("°")));
  assert.match(await p.textContent("#tcp"),/X.+Y.+Z/);
  assert.match(await p.textContent("#sync"),/ms \/ 未知/);
  mark("离线标识、100 槽、4 个偏时标记、六轴与三维、禁用全部执行按钮");
  assert.ok(await p.evaluate(()=>{
    const a=document.querySelector("#raw").getContext("2d").getImageData(570,14,1300,1000).data;
    const b=document.querySelector("#crop").getContext("2d").getImageData(10,10,1300,1000).data;
    return a.every((v,i)=>v===b[i])
  }));
  mark("左右画面同帧，正式 ROI 内区逐像素相等");
  write("desk.png",await p.screenshot({fullPage:true}));
  await p.click("#next");await at(50);
  await p.click("#back");await at(49);
  await p.click("#play");await p.waitForFunction(()=>+document.body.dataset.slot>=51);
  await p.click("#play");assert.equal(await p.textContent("#play"),"播放");
  await p.locator("#seek").evaluate(e=>{e.value="88";e.dispatchEvent(new Event("input"))});await at(88);
  assert.ok((await p.textContent("#stamp")).includes("17.00"));
  const a=await p.locator("#scene").evaluate(e=>e.toDataURL());
  await p.click("#top");assert.notEqual(a,await p.locator("#scene").evaluate(e=>e.toDataURL()));
  mark("播放、暂停、逐帧、滑块和模型视角");
  for(const width of [1280,960,768,390]){
    await p.setViewportSize({width,height:940});
    await p.waitForTimeout(75);
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),String(width))
  }
  mark("桌面和窄屏无水平溢出");
  assert.deepEqual(trips,[]);mark("无任何外部请求");
  // 与运行中的相机服务隔离。浏览器仅得到模拟 HTTP 头和演练用的图片。
  const fake=await p.evaluate(()=>({image:trace.points[10].frame,point:trace.points[10].joint}));
  const current=fs.readFileSync(path.join(dest,"live-check.html.txt"));
  const q=await browser.newPage({viewport:{width:1366,height:965},serviceWorkers:"block"});
  q.setDefaultTimeout(4200);q.on("pageerror",e=>errors.push(e.message));
  let seq=0,phase="PREFLIGHT",closed=0;
  await q.route("**/*",r=>{
    const u=new URL(r.request().url());if(u.origin!=="http://127.0.0.1:8837")return r.abort();
    if(u.pathname==="/")return r.fulfill({contentType:"text/html; charset=utf-8",body:current});
    if(u.pathname==="/close"){closed++;return r.fulfill({status:200,body:""})}
    assert.equal(u.pathname,"/frame");
    let rx05={phase,packets:phase==="PREFLIGHT"?0:10,reason:phase==="FAULT"?"SERVO_COMM_FAILURE":null,
              packet_hz:phase==="PREFLIGHT"?null:10};
    const data={seq:++seq,stage:"TEST",age:20,hz:30,roi:[560,4,1328,1055],port:"COM4",free:430e9,count:10,
                utc_ms:Date.now(),luma:133,joint:phase==="LISTEN"?fake.point:null,rx05};
    return r.fulfill({contentType:"image/jpeg",headers:{"X-M1":JSON.stringify(data)},body:Buffer.from(fake.image,"base64")});
  });
  await q.goto("http://127.0.0.1:8837/");
  const has=t=>q.waitForFunction(v=>document.querySelector("#mode").textContent.includes(v),t);
  await has("准备中");phase="LISTEN";await has("被动接收");
  await q.waitForFunction(()=>document.querySelector("#empty").hidden);
  assert.match(await q.textContent("#sync"),/ms \/ 未知/);
  phase="FAULT";await has("已中止");
  assert.deepEqual(await q.locator("#axes b").allTextContents(),Array(6).fill("—"));
  assert.equal(await q.textContent("#comm"),"舵机通信告警");
  assert.equal(await q.textContent("#torque"),"未知");
  assert.equal(await q.locator(".lead button:disabled").count(),5);
  await q.keyboard.press("Escape");await has("相机已关闭");assert.equal(closed,1);
  mark("模拟实时界面从预检到接收和告警，清除旧值，Esc 仅关闭替身");
  assert.deepEqual(errors,[]);
  write("browser.json",JSON.stringify({checks,errors,hardware:false},null,2));console.log(checks)
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
