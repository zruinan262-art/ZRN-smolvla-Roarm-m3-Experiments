// 001.2 只用已归档的合成事件，通过回环 HTTP 访问实装记录器，不接触传感器。
const {chromium}=require('playwright'), fs=require('node:fs'), assert=require('node:assert/strict');
const [url,out,mode]=process.argv.slice(2);
(async()=>{

 const browser=await chromium.launch({headless:true,ignoreDefaultArgs:['--disable-dev-shm-usage'],args:['--disable-gpu','--no-proxy-server','--disable-background-networking']});
 try {
  const ctx=await browser.newContext({viewport:{width:1300,height:930},serviceWorkers:'block'});
  const rejected=[];
  // 仅放行该回环地址，直接检验浏览器与记录服务的时延。
  await ctx.route("**/*",async route=>{
    const req=route.request(),u=new URL(req.url());
    if(u.origin!==url){rejected.push(u.origin);return route.abort()}
    await route.continue();
  });
  const page=await ctx.newPage(), errors=[];
  page.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});
  page.on('console',m=>console.log(m.text()));
  page.on("response",r=>console.log(Date.now(),r.url(),r.status()));
  await page.goto(url);
  const live=await page.evaluate(async()=>{
    const $=s=>document.querySelector(s), delay=ms=>new Promise(ok=>setTimeout(ok,ms));
    async function wait(test){
      for(let k=0;k<600;k++){if(test())return;await delay(25)}
      throw Error('状态未到达 '+test+' '+$('#flag').textContent+' '+$('#notice').textContent)
    }
    const click=async name=>{const q='[data-event='+name+']';await wait(()=>!$(q).disabled);$(q).click()};
    await click("begin");await wait(()=>$('#flag').textContent==="REC");
    await wait(()=>$('#frame').naturalWidth===1920);
    await click("lift");await wait(()=>$('#activity').textContent.includes("lift"));
    await click("release");await wait(()=>$('#activity').textContent.includes("release"));
    return {stage:$('#flag').textContent,marks:$('#activity').textContent,display:$('#notice').textContent};
  });
  assert.equal(live.stage,'REC');
  await page.screenshot({path:out+'/capture-live.png',fullPage:true,timeout:12000});
  console.log("interaction",live);
  if(mode==='review'){
    await page.waitForFunction(()=>document.getElementById('flag').textContent==="已停录待补标",null,{timeout:16000,polling:100});
    const markers=JSON.parse(fs.readFileSync(out+'/../../raw/SYNTHETIC_TEST/check20-v1/test-check20-v1-0/session.json')).markers;
    for(const [name,k] of Object.entries(markers)){
     if(['start','end'].includes(name))continue;
     await page.locator('#inspect').fill(String(k));
     await page.locator('#phase').selectOption(name);
     await page.waitForFunction(x=>{const im=document.querySelector('#frame');return im.currentSrc.endsWith('/observation/'+x)&&im.complete&&im.naturalWidth===1920},k,{polling:60});
     await page.locator('[data-event=phase]').click();
     await page.waitForFunction(input=>document.querySelector('#activity').innerText.includes(input),name+' @'+k+' 补标',{polling:100});
    }
    assert.ok((await page.locator('#needed').innerText()).includes('均已标记'));
    await page.screenshot({path:out+'/capture-annotate.png',fullPage:true});
    await page.locator('#checked').check();await page.locator('[data-event=success]').click();
  }
  await page.waitForFunction(()=>document.getElementById('flag').textContent==="已复读验收",null,{timeout:60000,polling:200});
  const result=await page.evaluate(async()=>await (await fetch('/status')).json());
  assert.equal(result.result.passed,true,JSON.stringify(result.result));
  assert.equal(result.kind,"SYNTHETIC_TEST");
  assert.ok(await page.locator('[data-event=begin]').isDisabled());
  console.log("readback",result.result.passed);
  const client=await ctx.newCDPSession(page);
  const png=await Promise.race([client.send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false}),
    new Promise((_,bad)=>setTimeout(()=>bad(new Error('截图超时')),20000).unref())]);
  fs.writeFileSync(out+'/capture-test.png',Buffer.from(png.data,'base64'));
  console.log('screen');
  await page.evaluate(()=>document.querySelector('#review').click());
  await page.waitForURL(url+'/review/index.html');
  await page.waitForFunction(()=>document.querySelector('img')?.naturalWidth>0,null,{polling:100});
  await page.setViewportSize({width:390,height:844});
  await page.goto(url);
  await page.waitForFunction(()=>document.getElementById("flag").textContent==="已复读验收",null,{polling:100});
  assert.ok(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
  await page.screenshot({path:out+'/capture-mobile.png',fullPage:true,timeout:12000});
  assert.deepEqual(rejected,[]);assert.deepEqual(errors,[]);
  fs.writeFileSync(out+'/capture-ui.json',JSON.stringify({source:'SYNTHETIC_TEST',live,result,external:rejected,errors},null,2));
  console.log('CAPTURE_UI_PASS',result.result);
 }catch(e){console.log("ERROR",e);throw e}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
