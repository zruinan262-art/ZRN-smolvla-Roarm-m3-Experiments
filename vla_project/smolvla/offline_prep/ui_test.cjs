// 单文件离线页面、原版查看器与合成 JSON 的浏览器集成验收。没有推理请求。
const {chromium}=require("playwright"),fs=require("node:fs"),assert=require("node:assert/strict"),path=require("node:path");
const {pathToFileURL}=require("node:url");
const out=process.argv[2],artifacts=process.argv[3]||out,folder=out+'/SYNTHETIC_TEST/comparison';
const examples=fs.readdirSync(folder).filter(x=>x.endsWith('.json')).map(x=>folder+'/'+x);
(async()=>{
 const browser=await chromium.launch({headless:true,ignoreDefaultArgs:['--disable-dev-shm-usage'],args:['--disable-gpu','--no-proxy-server','--disable-background-networking']});
 const report={source:"SYNTHETIC_TEST + archived read-only",external:[],errors:[],passed:[],video:null};
 try{
  const ctx=await browser.newContext({viewport:{width:1440,height:1080},serviceWorkers:'block'});
  await ctx.route("**/*",r=>{const url=r.request().url();if(/^https?:/.test(url)){report.external.push(url);return r.abort()}return r.continue()});
  const p=await ctx.newPage();p.setDefaultTimeout(18000);
  p.on("pageerror",e=>{console.log("JS",e.message);report.errors.push(e.message)});
  p.on("console",e=>{if(e.type()==="error")console.log("console",e.text().slice(0,190))});
  const pass=name=>{console.log("PASS",name);report.passed.push(name)};
  const snap=async(name,fullPage=false)=>p.screenshot({path:artifacts+'/ui-'+name+'.png',fullPage,timeout:20000});
  const click=async id=>p.locator(id).click();
  const tab=async id=>{await click('[data-tab="'+id+'"]');await p.locator('#'+id).waitFor({state:'visible'})};
  await p.goto(pathToFileURL(out+'/index.html').href,{waitUntil:'domcontentloaded'});
  await p.waitForFunction(()=>document.querySelector('#coverage').naturalWidth>10);
  await p.waitForFunction(()=>['cam','phone'].every(id=>document.getElementById(id).readyState>=2));
  await p.waitForTimeout(300);
  report.video=await p.evaluate(()=>[...document.querySelectorAll('video')].map(v=>[v.videoWidth,v.videoHeight,v.duration,v.currentTime,v.currentSrc.split('/').pop()]));
  assert.ok(report.video[0][2]>535 && report.video[0][0]===640);
  await snap("review");pass("全程媒体解码与覆盖图");
  await click('#play');await p.waitForTimeout(570);await click('#play');
  assert.ok(await p.evaluate(()=>+document.querySelector('#seek').value>409.33));
  for(const [k,key] of [['grip','105'],['release','128']]){
   await click('[data-seek='+k+']');
   assert.match(await p.locator('#keyText').textContent(),new RegExp('#'+key));
   assert.equal(await p.locator('#cam').evaluate(v=>v.style.visibility),'hidden');
   assert.equal(await p.locator('#qValues b').first().textContent(),'—');
  }
  await snap("gap");pass("播放、跳转、停录后空白");
  await tab('trace');assert.equal(await p.locator('#infer').isDisabled(),true);
  assert.equal(await p.locator('#sample option').count(),5);
  const select=async(id,value)=>p.locator(id).selectOption(value);
  await select('#sample','200002');
  await p.locator('#instruction').fill('A new instruction');
  assert.match(await p.locator('#traceHint').textContent(),/未重新推理/);
  await p.locator('#instruction').fill("Put the red ball into the left basket.");
  await click('#next');assert.equal(await p.locator('.tokenGrid > div').count(),48);
  await click('#next');await p.waitForFunction(()=>[...document.querySelectorAll('.picture img')].length===2&&[...document.querySelectorAll('.picture img')].every(x=>x.naturalWidth>0));
  await snap('trace',true);
  await click('#next');assert.equal(await p.locator('#traceBody tbody tr').count(),50);
  await click('#next');assert.equal(await p.locator('#traceBody tbody tr').count(),50);
  await click('#next');assert.match(await p.locator('#traceBody').textContent(),/REJECT_LOCKED/);
  await click('#next');assert.match(await p.locator('#traceBody').textContent(),/实际发送 0 次/);
  await click('#auto');await p.waitForFunction(()=>document.querySelector('#stageTitle').innerText==='分词与掩码');await click('#auto');
  await select('#traceAxis','0');await p.locator('#horizon').fill('49');
  assert.match(await p.locator('#future').textContent(),/2.45/);
  pass("五帧选择、修改文字提示、七步、自动播放、k 与关节");
  await tab('compare');assert.ok(await p.locator('#emptyCompare').isVisible());await click('#example');
  await select('#cmpVersion','2');await p.locator('#cmpFuture').fill('23');
  assert.match(await p.locator('#cmpK').textContent(),/23/);assert.equal(await p.locator('#errors tbody tr').count(),6);
  await snap('comparison',true);
  for(const file of examples){
    const d=JSON.parse(fs.readFileSync(file));
    await p.locator('#import').setInputFiles(file);
    await p.waitForFunction(name=>document.querySelector('#events').textContent.includes(name),d.sample_id);
    assert.equal(await p.locator('#compareChart polyline').count(),4);
  }
  await p.locator('#import').setInputFiles({name:'bad.json',mimeType:'application/json',buffer:Buffer.from('{"schema":"unknown"}')});
  await p.waitForFunction(()=>document.querySelector('#compareStatus').textContent.includes('拒绝'));
  assert.ok(await p.locator('#plotArea').isHidden());
  pass("五阶段导入、四条独立曲线、坏文件拒收");
  await tab('train');assert.equal(await p.locator('#monitorStatus').textContent(),"待训练");
  await snap('resources',true);
  await p.setViewportSize({width:390,height:844});
  for(const page of ['review','trace','compare','train']){
   await tab(page);if(page==='compare')await click('#example');
   await p.waitForTimeout(180);
   const bounds=await p.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);assert.ok(bounds[0]<=bounds[1],page+' '+bounds);
   if(page==='review'||page==='compare')await snap('mobile-'+page,true);
  }
  pass("手机宽度四个面板均无页面横向溢出");
  for(const doc of ['验收报告','采集协议','操作卡','运行说明']){
    await p.goto(pathToFileURL(out+'/'+doc+'.html').href,{waitUntil:'load'});
    assert.ok(await p.evaluate(()=>document.body.scrollWidth<=innerWidth),doc+' 移动端溢出');
    assert.ok((await p.locator('h1').innerText()).includes('001'));
    if(doc==='操作卡'){
      const labels=['OFFLINE_PREP','六轴记录通道','CAPTURE','离线复核','TRAIN_LOCAL','正式 TRAIN_LOCAL','REPLAY'];
      assert.equal(await p.locator('main pre').count(),labels.length);
      assert.equal(await p.locator('main button').count(),labels.length);
      await p.evaluate(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async t=>{window.lastCopy=t}}}));
      for(const [n,label] of labels.entries()){
        const body=(await p.locator('main pre').nth(n).textContent()).trimEnd();
        assert.ok(body.includes(label));
        const b=p.locator('main button').nth(n);
        await b.click();
        await p.waitForFunction(t=>window.lastCopy===t,body);
        assert.equal(await b.innerText(),'已复制');
      }
      await p.evaluate(()=>window.scrollTo(0,0));
      await snap('manual');
    }
  }
  pass("四份中文文档及独立复制区");
  const original=path.resolve(out,'../../docs/SmolVLA-Viewer.html');
  await p.goto(pathToFileURL(original).href,{waitUntil:'load'});
  for(const file of examples){
   const d=JSON.parse(fs.readFileSync(file));
   await p.locator('#file').setInputFiles(file);
   await p.waitForFunction(name=>document.querySelector('#subject').textContent.includes(name),d.sample_id);
   assert.match(await p.locator('#flag').textContent(),/合成/);
   await p.locator('#slide').fill('2');
   assert.equal(await p.locator('#ver').textContent(),'step 20');
  }
  pass("原始 SmolVLA-Viewer.html 实际导入全部五个示例");
  assert.deepEqual(report.errors,[]);assert.deepEqual(report.external,[]);
  report.ok=true;pass("无意外 HTTP 请求与脚本异常");
  fs.writeFileSync(artifacts+'/viewer-ui.json',JSON.stringify(report,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
