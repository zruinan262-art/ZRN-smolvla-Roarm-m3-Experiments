const fs=require('fs'),vm=require('vm'),assert=require('assert')
const path='../M2-014/'
const elements={}
function node(type){
 return {type,children:[],value:'',dataset:{},append(...items){this.children.push(...items)},setAttribute(){},getAttribute(){return null},replaceChildren(...items){this.children=items;this.value=items[0]?.value},querySelector(){return {parentNode:{},width:650,height:546,getContext:()=>null,nextElementSibling:{getContext:()=>new Proxy({},{get:()=>()=>{}})}}}}
}
const doc={getElementById(id){return elements[id]??=node('tag')},createElement:node,createElementNS:node}
const c=vm.createContext({console,atob,Option:function(s,v){this.value=String(v)},document:doc,window:{},performance,innerWidth:1500,requestAnimationFrame(){}})
for(const file of ['../M2-013/plots/chart.js','scene.js','arm.js','data.js','extra.js','contrast.js','desk.js','results.js'])vm.runInContext(fs.readFileSync(path+file,'utf8'),c,{filename:file})
const run=s=>vm.runInContext(s,c)
for(const t of elements.task.children){
 elements.task.value=t.value;elements.task.onchange()
 for(const s of elements.sample.children){
  elements.sample.value=s.value;elements.sample.onchange()
  for(const n of elements.ck.children){
   elements.ck.value=n.value;elements.ck.onchange()
   for(let k of [0,5,run("last")]){
    elements.seek.value=k;elements.seek.oninput();assert(!elements.s2.innerHTML.includes('NaN'))
   }
  }
 }
}
console.log('UI OK',run('items.length'),elements.task.children.length,elements.count.textContent)
