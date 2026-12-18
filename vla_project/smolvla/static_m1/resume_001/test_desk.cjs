// 仅本地离线回放。真实静态图和合成六轴不共用一张画面。
const {chromium}=require("playwright"),fs=require("node:fs"),path=require("node:path"),
      assert=require("node:assert/strict");
const out=path.resolve(process.argv[2]), base=path.resolve(out,"../..");
const fx=JSON.parse(fs.readFileSync(path.join(out,"panel.json"),"utf8"));
assert.equal(fx.kind,"SYNTHETIC_TEST");
const pageHtml=fs.readFileSync(path.join(out,"index.html"),"utf8");
const real=fs.readFileSync(path.join(base,"cam-q34zx31i","sample.jpg"));
const report={offline:true,physical_ports:0,commands:0,checks:[],errors:[]};
const ok=name=>report.checks.push(name);
async function test(){
 const b=await chromium.launch({headless:true,args:["--disable-gpu","--no-proxy-server","--disable-background-networking"]});
 try{
  const p=await b.newPage({viewport:{width:1440,height:1000},serviceWorkers:"block"});
  p.setDefaultTimeout(5500);
  p.on("pageerror",e=>report.errors.push(e.message));
  let seq=0,k=0,mode="CHECK",ended=0,region=[560,4,1328,1055];
  const dummy=Buffer.from(await p.evaluate(()=>{
    const c=document.createElement("canvas");c.width=1920;c.height=1080;
    const g=c.getContext("2d");g.fillStyle="#0c3045";g.fillRect(0,0,1920,1080);
    g.fillStyle="white";g.font="bold 68px sans-serif";g.fillText("SYNTHETIC TEST",730,530);
    return c.toDataURL("image/jpeg").split(",")[1]
  }),"base64");
  await p.route("**/*",r=>{
    const url=new URL(r.request().url());if(url.origin!=="http://127.0.0.1:8882")return r.abort();
    if(url.pathname==="/")return r.fulfill({contentType:"text/html; charset=utf-8",body:pageHtml});
    assert.equal(r.request().headers()["x-observe"],"M1");
    if(url.pathname==="/close"){ended++;return r.fulfill({status:200,body:""})}
    assert.equal(url.pathname,"/frame");
    const joint=mode==="SYNTHETIC"?fx.points[Math.min(k++,fx.points.length-1)]:null;
    const data={seq:++seq,age:mode==="STALE"?1200:20,stage:"PREVIEW",port:"COM4",free:459855589376,
      count:0,utc_ms:Date.now(),hz:30,roi:region,luma:132,joint};
    return r.fulfill({contentType:"image/jpeg",headers:{"X-M1":JSON.stringify(data)},body:joint?dummy:real})
  });
  await p.goto("http://127.0.0.1:8882/");
  await p.waitForFunction(()=>document.querySelector("#origin").textContent==="起点 (560, 4)");
  assert.equal(await p.locator(".tools button:disabled").count(),7);
  assert.deepEqual(await p.locator("#axes b").allTextContents(),Array(6).fill("—"));
  assert.equal(await p.textContent("#torque"),"未知");assert.equal(await p.textContent("#sync"),"未知");
  assert.equal(await p.textContent("#rxrate"),"未开口");
  assert.ok(await p.evaluate(()=>{
   const a=document.querySelector("#raw").getContext("2d"),b=document.querySelector("#crop").getContext("2d");
   const x=a.getImageData(570,14,1300,1000).data,y=b.getImageData(10,10,1300,1000).data;
   return x.every((v,i)=>v===y[i])
  }));
  ok("真实静态图内区逐像素相同，六轴、扭矩、同步缺失，禁用示教与执行");
  region=[640,4,1248,1055];await p.waitForFunction(()=>document.querySelector("#crop").width===1248);
  region=[560,4,1328,1055];await p.waitForFunction(()=>document.querySelector("#crop").width===1328);
  ok("离线重载 640 → 560，不改正式文件");
  mode="SYNTHETIC";
  await p.waitForFunction(()=>document.querySelector("#rxrate").textContent.includes("10.00"));
  await p.waitForTimeout(350);
  assert.match(await p.textContent("#sync"),/仅到达差 6.0/);
  assert.match(await p.textContent("#reported"),/301.2/);
  assert.match(await p.textContent("#voltage"),/12.00 V/);
  assert.match(await p.textContent("#tcp"),/X.+Y.+Z/);
  assert.equal(await p.locator(".axis canvas").count(),6);
  assert.equal(await p.locator(".lead button:disabled").count(),5);
  assert.ok((await p.locator("#axes b").allTextContents()).every(x=>x.includes("°")));
  const scene=()=>p.locator("#scene").evaluate(c=>c.toDataURL());let before=await scene();
  await p.click("#top");assert.notEqual(await scene(),before);
  ok("合成六轴、曲线、开度、末端、模型投影、扭矩、电压与到达差");
  mode="STALE";await p.waitForFunction(()=>document.querySelector("#waiting").textContent==="等待有效新帧");
  assert.equal(await p.textContent("#tcp"),"未知");assert.equal(await p.textContent("#torque"),"未知");
  assert.deepEqual(await p.locator("#axes b").allTextContents(),Array(6).fill("—"));ok("过期断流清空反馈");
  mode="CHECK";
  for(const width of [1440,1280,1024,768,420]){
    await p.setViewportSize({width,height:880});await p.waitForTimeout(120);
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),String(width));
  }
  ok("五种视口无水平溢出");
  await p.keyboard.press("Escape");await p.waitForFunction(()=>document.querySelector("#mode").textContent==="相机已关闭");
  assert.equal(ended,1);assert.deepEqual(report.errors,[]);ok("Esc 只请求关闭一次模拟预览");
  fs.writeFileSync(path.join(out,"browser.json"),JSON.stringify(report,null,2),{flag:"wx"});
  console.log(JSON.stringify(report))
 }finally{await b.close()}
}
test().catch(e=>{console.error(e,report);process.exitCode=1});
