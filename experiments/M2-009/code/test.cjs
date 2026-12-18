const fs=require('fs'),assert=require('assert');
const html=fs.readFileSync("index.html","utf8"),nodes={};
function node(){return {getAttribute(){},dataset:{},append(){},replaceChildren(){},clientWidth:400,clientHeight:300,setAttribute(k,v){if(k=='id')nodes[v]=this;assert(!String(v).match(/NaN|Infinity/))},getContext(){return new Proxy({},{get:()=> (...args)=>assert(!args.some(Number.isNaN))})}}}
for(let m of html.matchAll(/ id="([^"]+)"/g))nodes[m[1]]=node()
for(let i=0;i<6;i++)nodes["q"+i]=node()
global.document={getElementById:id=>nodes[id],createElementNS:node};global.window=global;global.devicePixelRatio=1;global.innerWidth=1280;
nodes.group.value="全部";nodes.measure.value="mae";nodes.slot.value=nodes.axis.value=0;
nodes.which.value="held";nodes.unit.value=1;
eval(html.split("<script>").pop().split("</script>")[0]+
`for(let i=0;i<ck.length;i++)for(let k of ["fit","held"])for(let u of [1,180/Math.PI]){
 $('step').value=i;$('which').value=k;$('unit').value=u;$('step').onchange()
 for(let j=0;j<10;j++)$('seek').oninput({target:{value:j}})
 assert(!$('joint').innerHTML.match(/NaN|undefined/));$('play').onclick();pause()
for(let g in E.groups)for(let m of ["mae","rmse"])for(let t=0;t<11;t++){nodes.group.value=g;nodes.measure.value=m;nodes.slot.value=t;nodes.axis.value=t%6;bench();assert(!nodes.baselines.innerHTML.match(/NaN|undefined/))}
} console.log(ck.length,ms.length,$('lead').textContent)`)
