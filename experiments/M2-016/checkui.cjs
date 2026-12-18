const fs=require('fs'),vm=require('vm'),assert=require('assert')
const elements={}
function node(type){
 return {type,children:[],value:'0',dataset:{},append(...items){this.children.push(...items)},setAttribute(){},getAttribute(){return null},replaceChildren(...items){this.children=items;this.value=items[0]?.value},parentNode:{},width:864,height:640,getContext:()=>null,nextElementSibling:{getContext:()=>new Proxy({},{get:()=>()=>{}})}}
}
const doc={getElementById(id){return elements[id]??=node('tag')},createElement:node,createElementNS:node}
const c=vm.createContext({console,atob,Option:function(s,v){this.value=String(v)},document:doc,window:{},performance,innerWidth:1500,requestAnimationFrame(){}})
for(const [id,v] of Object.entries({mode:'goal',seed:'7014',phase:'approach',speed:'1'}))doc.getElementById(id).value=v
for(const file of ['scene.js','arm.js','chart.js','data16.js','challenge.js','ui16.js'])vm.runInContext(fs.readFileSync(file,'utf8'),c,{filename:file})
const run=s=>vm.runInContext(s,c)
for(const mode of ['goal','ref','bullet','e','d']){
 elements.mode.value=mode
 for(const t of elements.task.children){
  elements.task.value=t.value;elements.task.onchange()
  for(const n of elements.model.hidden?[{value:'0'}]:elements.model.children){
   elements.model.value=n.value;elements.model.onchange()
   for(let k of [0,run("a.length-1")]){
    elements.seek.value=k;elements.seek.oninput();assert(!elements.joint.textContent.includes('NaN'));if(!elements.photo.hidden)assert(fs.existsSync(elements.photo.src),elements.photo.src)
   }
  }
 }
}
for(const s of elements.metric.children){elements.metric.value=s.value;elements.metric.onchange();assert(!elements.scores.innerHTML.includes('NaN'))}
for(const key of ['approach','carry'])for(const seed of [7014,7015,7016]){elements.seed.value=seed;elements.phase.value=key;elements.seed.onchange()}
console.log('UI OK',elements.summary.textContent,elements.ratio.textContent)
