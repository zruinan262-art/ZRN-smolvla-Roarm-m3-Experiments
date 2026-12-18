const fs=require('fs'),assert=require('assert');
const html=fs.readFileSync("index.html","utf8"),nodes={};
function node(){return {getAttribute(){},dataset:{},append(){},replaceChildren(){},clientWidth:400,clientHeight:300,setAttribute(k,v){if(k=='id')nodes[v]=this;assert(!String(v).match(/NaN|Infinity/))},getContext(){return new Proxy({},{get:()=> (...args)=>assert(!args.some(Number.isNaN))})}}}
for(let m of html.matchAll(/ id="([^"]+)"/g))nodes[m[1]]=node()
for(let i=0;i<6;i++)nodes["q"+i]=node()
global.document={getElementById:id=>nodes[id],createElementNS:node};global.window=global;global.devicePixelRatio=1;global.innerWidth=1280;
nodes.which.value="held";nodes.unit.value=1;
eval(html.split("<script>").pop().split("</script>")[0]+
`for(let i=0;i<ck.length;i++)for(let k of ["fit","held"])for(let u of [1,180/Math.PI]){
 $('step').value=i;$('which').value=k;$('unit').value=u;$('step').onchange()
 for(let j=0;j<10;j++)$('seek').oninput({target:{value:j}})
 assert(!$('joint').innerHTML.match(/NaN|undefined/));$('play').onclick();pause()
} console.log(ck.length,ms.length,$('lead').textContent)`)
for(let k of ['grad','k'])nodes[k]=node()
const live=fs.readFileSync('loss.html','utf8').split('<script>').pop().split('</script>')[0]
eval(fs.readFileSync('plots/chart.js','utf8')+live.replace(';tick()',';')+fs.readFileSync('live.js','utf8')+'assert(data.done&&data.rows.length===100);console.log(nodes.k.textContent)')
