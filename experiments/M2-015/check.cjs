const fs=require('fs'),vm=require('vm'),assert=require('assert')
let page=fs.readFileSync('index.html','utf8'),cols={split:{value:'train'},type:{value:'touch'},mode:{value:'10'},matrix:{}}
vm.runInNewContext(page.split('<script>')[1].split('</script>')[0],{document:{getElementById:n=>cols[n]}})
for(let [s,n] of Object.entries({train:24,validation:6,test:6,all:36}))for(let m of ['5','8','10','尾10','段10'])for(let k of ['touch','inside','covered','starts']){
 cols.split.value=s;cols.mode.value=m;cols.type.value=k;cols.type.onchange()
 assert((cols.matrix.innerHTML.match(/<tr>/g)||[]).length==n+1)
 assert(!/NaN|undefined/.test(cols.matrix.innerHTML))
}
for(let [,p] of page.matchAll(/(?:href|src)="([^"]+)"/g))if(p[0]!='#')assert(fs.existsSync(p),p)
console.log('80 tables and links OK')
