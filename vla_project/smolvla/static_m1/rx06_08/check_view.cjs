/* 页面全程离线。仅在测试目录注入一次虚拟响应，绝不连接设备。 */
const {chromium}=require("playwright"), fs=require("node:fs"),path=require("node:path"),
      {pathToFileURL}=require("node:url"),assert=require("node:assert/strict");
const report=path.resolve(process.argv[2]),output=path.resolve(process.argv[3]);
const save=(name,v)=>fs.writeFileSync(path.join(output,name),v,{flag:"wx"});
const meta=JSON.parse(fs.readFileSync(path.join(report,"stats.json")));
const fake=meta.kind==="SYNTHETIC_TEST",err=[],hits=[];
(async()=>{
 const b=await chromium.launch({headless:true,args:["--disable-gpu","--disable-background-networking","--no-proxy-server"]});
 try{
  const p=await b.newPage({viewport:{width:1490,height:1160},serviceWorkers:"block"});
  await p.context().setOffline(true);
  p.setDefaultTimeout(6000);
  p.on("pageerror",e=>err.push(e.message));p.on("request",r=>{if(/^https?:/.test(r.url()))hits.push(r.url())});
  await p.goto(pathToFileURL(path.join(report,"review.html")).href,{waitUntil:"domcontentloaded",timeout:48000});
  const checks=[];
  if(meta.start_ns==null){
    assert.match(await p.textContent("body"),/未进入 RX07/);checks.push("明确未执行");
  }else{
    const at=i=>p.waitForFunction(k=>document.body.dataset.slot===String(k),i);
    const table=fs.readFileSync(path.join(report,"sync.jsonl"),"utf8").trim().split("\n").map(s=>JSON.parse(s));
    assert.equal(table.length,100);assert.equal(await p.locator(".lead button:disabled").count(),5);
    assert.equal(await p.locator("#ticks span").count(),100);
    assert.equal(await p.textContent("#free"),[10,25,50].map(t=>meta.pairs[t]).join(" / "));
    assert.match(await p.textContent("#mode"),fake?/合成测试/:/实测记录/);
    assert.equal(await p.locator("#ticks span.off").count(),100-meta.pairs["50"]);
    const pick=table.find(s=>s.state&&s.slot>=48)||table.find(s=>s.state)||table.find(s=>s.camera)||table[0];
    for(const k of new Set([0,99,49,pick.slot])){
      await p.locator("#seek").evaluate((x,k)=>{x.value=k;x.dispatchEvent(new Event("input"))},k);await at(k);
      const row=table[k],axis=await p.locator("#axes b").allTextContents();
      assert.equal(axis.length,6);
      if(row.state){
        assert.deepEqual(axis,row.state.q.map(q=>(q*180/Math.PI).toFixed(2)+"°"));
        assert.equal(await p.textContent("#loads"),row.state.loads.join(" / "));
        assert.equal(await p.textContent("#lag"),row.host_gap_ms.toFixed(2)+" ms");
        assert.match(await p.textContent("#tcp"),/X.+Y.+Z/);
      }else assert.deepEqual(axis,Array(6).fill("—"));
      if(row.camera)assert.ok(await p.evaluate(()=>{
       const a=document.querySelector("#raw").getContext("2d").getImageData(570,14,1300,1000).data;
       const b=document.querySelector("#crop").getContext("2d").getImageData(10,10,1300,1000).data;
       return a.every((v,i)=>v===b[i])&&b[3]===255;
      }));
      checks.push({k,axis,seq:await p.textContent("#seq"),lag:await p.textContent("#lag")});
      if(k===pick.slot)save("review.png",await p.screenshot({fullPage:true}));
    }
    await p.locator("#seek").evaluate(x=>{x.value="0";x.dispatchEvent(new Event("input"))});await at(0);
    await p.click("#play");await p.waitForFunction(()=>+document.body.dataset.slot>=2);await p.click("#play");
    assert.equal(await p.textContent("#play"),"播放");
    assert.deepEqual(hits,[]);
    if(fake){
      // 虚拟浏览器路由，返回本轮离线合成帧，完全隔离 Windows 本机预览。
      const q=await p.evaluate(()=>trace.points[0]);
      const img=Buffer.from(q.frame,"base64");
      const page=fs.readFileSync(path.join(output,"live.test.txt"),"utf8");
      let seq=0;
      await p.route("**/*",async route=>{
        const u=new URL(route.request().url());
        if(u.hostname!=="rx08.invalid")return route.abort();
        if(u.pathname==="/")return route.fulfill({body:page,contentType:"text/html; charset=utf-8"});
        if(u.pathname!=="/frame")return route.abort();
        seq++;
        const meta={seq,age:44,free:4e9,count:24,stage:"TEST",port:"COM4",roi:[560,4,1328,1055],joint:q.joint,
          hz:29.9,utc_ms:Date.now(),luma:110,rx08:{phase:"RX07+08",calls:25,valid:25,hz:10,gap:q.gap,matched:24}};
        return route.fulfill({body:img,contentType:"image/jpeg",headers:{"X-M1":JSON.stringify(meta)}});
      });
      await p.goto("http://rx08.invalid/");
      await p.waitForFunction(()=>document.querySelector("#queries").textContent==="25 / 101");
      await p.waitForFunction(()=>document.querySelector("#loads").textContent.includes(" / "));
      assert.equal(await p.textContent("#pairs"),"24 / 0");assert.match(await p.textContent("#mode"),/联合采样/);
      assert.equal(await p.locator(".lead button:disabled").count(),5);checks.push("virtual live");
    }
  }
  assert.deepEqual(err,[]);save("browser.json",JSON.stringify({kind:meta.kind,checks,err,offline:true},null,2));
  console.log(meta.kind,checks.length,"UI OK");
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
