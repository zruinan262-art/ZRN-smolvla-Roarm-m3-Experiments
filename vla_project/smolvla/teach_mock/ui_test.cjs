// 仅离线文件和回环临时端口。子进程退出后再次确认该端口已不可访问。
const {chromium}=require("playwright"),fs=require("node:fs"),assert=require("node:assert/strict"),
path=require("node:path"),{pathToFileURL}=require("node:url"),{spawn}=require("node:child_process"),
{once}=require("node:events"),{setTimeout:wait}=require("node:timers/promises");
const [out,source,mode="all"]=process.argv.slice(2),project=path.dirname(path.dirname(out));
const get=file=>JSON.parse(fs.readFileSync(file,"utf8"));
const timeline=get(out+"/drag-timeline.json"),fx=timeline.points;
const report={kind:"SYNTHETIC_TEST",action_adapter:"LOCKED",hardware_approved:false,actuator_commands:0,mode,checks:[],episodes:[],unexpected:[],errors:[]};
const pass=s=>{report.checks.push(s);console.log("PASS",s)};
const shot=(p,tag)=>p.screenshot({path:out+"/ui-"+tag+".png",fullPage:true,timeout:15000});
const waitForClosed=async host=>{try{await fetch(host+"/status",{signal:AbortSignal.timeout(750)});return false}catch{return true}};
const safeId=/^drag-[a-f0-9]{12}$/;
async function saved(host,episode,timeout=22000){
 const until=Date.now()+timeout;
 while(Date.now()<until){
  const s=await (await fetch(host+"/status")).json();
  assert.equal(s.episode,episode);assert.notEqual(s.state,"FAULT",s.error);
  if(s.state==="SAVED"){
    const result=get(project+"/reports/drag/"+episode+".quality.json");
    assert.equal(result.kind,report.kind);assert.ok(result.readback&&!result.eligible&&!result.training_eligible&&!result.ready);
    assert.equal(result.action_label,"ACTION_LABEL_UNAVAILABLE");
    assert.equal(result.paired_frames,s.recorded);
    assert.equal(result.counts.frames,result.counts.virtual_feedback);
    for(const key of ["mock_writes","approved","computed","real_writes","real_ack","real_feedback","mock_receipts"]){
      assert.equal(result.counts[key],0);assert.equal(fs.statSync(project+"/"+result.relative_path+"/"+key+".jsonl").size,0)
    }
    report.episodes.push({episode,frames:s.recorded,outcome:result.outcome,reason:result.reason,
      issues:result.issues,host_ms:result.host_ingest_interval_ms,skew_ms:result.timing?.timing?.camera_state_skew_ms,manifest_sha256:result.manifest_sha256});
    return result
  }
  await wait(200)
 }
 throw new Error("保存回读超时 "+episode);
}
async function main(){
 const browser=await chromium.launch({headless:true,ignoreDefaultArgs:["--disable-dev-shm-usage"],
       args:["--disable-gpu","--no-proxy-server","--disable-background-networking"]});
 let proc=null,host="",serverlog="",closing=null;
 try{
  const ctx=await browser.newContext({viewport:{width:1440,height:980},serviceWorkers:"block"});
  await ctx.route("**/*",r=>{
    const url=r.request().url();if(/^https?:/.test(url)&&(!host||new URL(url).origin!==host)){report.unexpected.push(url);return r.abort()}
    return r.continue()
  });
  async function page(url){
   const p=await ctx.newPage();p.setDefaultTimeout(15000);
   p.on("pageerror",e=>{report.errors.push(e.message);console.log("Page",e.message)});
   await p.goto(url,{waitUntil:"domcontentloaded"});
   await p.waitForFunction(()=>document.querySelector("#cam")?.readyState>=2&&document.querySelectorAll(".axis canvas").length===6);
   return p
  }
  const p=await page(pathToFileURL(out+"/index.html").href);
  report.video=await p.locator("#cam").evaluate(v=>[v.videoWidth,v.videoHeight,v.duration,v.currentSrc.split("/").pop()]);
  assert.deepEqual(report.video.slice(0,3),[672,672,26.3]);
  assert.equal(await p.textContent("#action"),"无发送目标");
  assert.equal(await p.locator("#axes").getAttribute("class"),"numbers");
  await p.click("#start");assert.ok(await p.isVisible("#help"));await p.click("#hideHelp");
  pass("双击文件可解码视频，静态页不启动采集");
  async function checkFrame(i){
    await p.waitForFunction(i=>!document.querySelector("#cam").seeking&&document.querySelector("#frame").innerText==="#"+String(i).padStart(3,"0")&&Math.floor(document.querySelector("#cam").currentTime*20)===i,i);
    const displayed=await p.locator(".axis b").allTextContents();
    assert.deepEqual(displayed,fx[i].q.map(x=>x.toFixed(4)));
    assert.equal(await p.textContent("#skew"),fx[i].skew_ms.toFixed(2)+" ms");
    assert.equal(await p.textContent("#tcp"),fx[i].skeleton_mm.at(-1).map((x,j)=>"XYZ"[j]+" "+x.toFixed(1)).join("　"))
  }
  for(const i of [24,133,175,209,272,380,431,435,461,0]){
    await p.click('[data-index="'+i+'"]');await checkFrame(i)
  }
  await p.click("#next");await checkFrame(1);await p.click("#prev");await checkFrame(0);
  await p.selectOption("#speed","2");await p.click("#play");await p.waitForTimeout(590);await p.click("#play");
  assert.ok(+await p.inputValue("#seek")>=5);
  await p.click('[data-index="209"]');await checkFrame(209);await shot(p,"desk");pass("播放、跳转、单帧与十个阶段的六轴、偏差、TCP 同步");
  const view=()=>p.locator("#scene").evaluate(x=>x.toDataURL());
  const initial=await view(),box=await p.locator("#scene").boundingBox();
  await p.mouse.move(box.x+100,box.y+100);await p.mouse.down();await p.mouse.move(box.x+190,box.y+153,{steps:7});await p.mouse.up();
  assert.notEqual(await view(),initial);
  await p.click("#top");assert.notEqual(await view(),initial);await p.click("#reset");assert.equal(await view(),initial);
  await p.click("#compare");assert.equal(await p.locator(".axis small:visible").count(),6);
  assert.match(await p.textContent("#safety"),/独立合成/);
  await p.click("#compare");assert.equal(await p.locator(".axis small:visible").count(),0);
  for(const width of [1280,1024,768,480]){
   await p.setViewportSize({width,height:850});await p.waitForTimeout(100);
   assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"width "+width)
  }
  pass("三维旋转、俯视、复位、对照分离和窄窗排版");await p.close();
  if(mode!=="static"){
   proc=spawn("bash",[source+"/run.sh","serve","--port","0"],{stdio:["ignore","pipe","pipe"]});
   closing=once(proc,"exit");proc.stdout.setEncoding("utf8");proc.stderr.setEncoding("utf8");
   proc.stdout.on("data",v=>{serverlog+=v});proc.stderr.on("data",v=>{serverlog+=v;console.log("server",v.slice(-380))});
   for(let k=0;k<300&&!host&&proc.exitCode==null;k++){await wait(100);host=serverlog.match(/http:\/\/127\.0\.0\.1:[0-9]+/)?.[0]||""}
   assert.ok(host,serverlog);console.log("回环界面已就绪");
   const run=async a=>{
    await a.click("#start");
    await a.waitForFunction(()=>document.querySelector("#state").textContent==="模拟记录中"&&document.querySelector("#still").naturalWidth>100&&!document.querySelector("#hideHand").disabled);
    const id=await a.textContent("#episode");assert.match(id,safeId);
    assert.equal(await a.isDisabled("#compare"),true);
    assert.equal(await a.isDisabled("#seek"),true);return id
   };
   const a=await page(host+"/");const id=await run(a);await a.waitForTimeout(580);
   await a.click("#hideHand");await a.waitForFunction(()=>document.querySelector("#hideHand").textContent==="遮挡结束");
   await a.click('[data-mark="GRIP_MARK"]');await a.waitForTimeout(530);
   await a.click("#hideHand");await a.click('[data-mark="RELEASE_MARK"]');await a.click('[data-mark="FAIL"]');
   await a.waitForFunction(()=>document.querySelectorAll("#ev button").length===5);await shot(a,"capture");
   await a.click("#stop");const short=await saved(host,id);
   assert.equal(short.outcome,"FAILED");assert.equal(short.reason,"STOP");
   assert.ok(short.issues.includes("OPERATOR_FAIL")&&short.annotations.masked_inclusive.length===1&&short.annotations.open_interval===false);
   await a.waitForFunction(()=>document.querySelector("#state").textContent.includes("已保存"));
   assert.equal(+await a.getAttribute("#seek","max"),short.paired_frames-1);
   await a.click("#ev button:nth-child(2)");
   const at=+await a.inputValue("#seek");assert.ok(at>=short.annotations.masked_inclusive[0][0]&&at<=short.annotations.masked_inclusive[0][1]);
   await shot(a,"review");pass("模拟记录、遮挡起止、夹爪意图、失败、提前保存、回合边界和注记回看");
   await a.click("#whole");await a.waitForTimeout(220);
   assert.equal(+await a.getAttribute("#seek","max"),525);
   const cut=await run(a);await a.waitForTimeout(660);await a.close();
   const interrupted=await saved(host,cut);assert.ok(["WINDOW_CLOSED","NO_HEARTBEAT"].includes(interrupted.reason));
   assert.equal(interrupted.outcome,"INTERRUPTED");pass("关闭窗口保留已录片段，拒绝完整与训练标记");
   if(mode==="all"){
    const b=await page(host+"/");const full=await run(b);
    console.log("完整模拟开始",full);
    const final=await saved(host,full,65000);assert.equal(final.outcome,"FULL");assert.equal(final.paired_frames,526);
    assert.equal(final.observation_check,"PASS_SYNTHETIC_ONLY");assert.equal(final.timing.fresh_frames,526);
    assert.equal(final.sdk_export.records,526);assert.equal(final.actual_targets,0);
    await b.waitForFunction(()=>document.querySelector("#state").textContent.includes("已保存"));await b.close();
    pass("按墙钟节奏走完 526 帧，自动封存、回读、观测完整且目标为空")
   }
  }
 }finally{
   if(proc&&proc.exitCode==null){proc.kill("SIGTERM");await closing}
   if(host){report.loopback_closed=await waitForClosed(host);assert.ok(report.loopback_closed)}
   await browser.close()
 }
 assert.deepEqual(report.unexpected,[]);assert.deepEqual(report.errors,[]);
 report.ok=true;
 fs.writeFileSync(out+"/"+(mode==="all"?"ui-test":"ui-"+mode)+".json",JSON.stringify(report,null,2)+"\n");
 console.log("PASS",report.checks.length)
}
main().catch(e=>{console.error(e.stack);process.exitCode=1});
