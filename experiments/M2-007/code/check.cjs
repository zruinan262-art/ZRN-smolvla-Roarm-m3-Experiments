const fs=require('fs'),vm=require('vm'),assert=require('assert');
const h=fs.readFileSync('index.html','utf8'), js=h.split('<script>')[1].split('</script>')[0];
const elems={};for(const [,id] of h.matchAll(/id="([^"]+)"/g))elems[id]={};
elems.h.value=5;elems.seek.value=18;
vm.runInNewContext(js+`
for(const [k,total] of [[1,407],[5,312],[10,244],[50,8]]){
 h.value=k;let count=0;
 for(let i=0;i<479;i++){
 seek.value=i;show();
 if(rows[i].n>=k){count++;assert.equal(rows[i+k].s-rows[i].s,k)}
 assert(!/undefined|NaN/.test(el('body').innerHTML))
 }
 assert.equal(count,total)
}
el('gap').onclick();assert(el('body').innerHTML.split('—').length===19)
el('long').onclick();assert(!el('body').innerHTML.includes('—'))
el('clip').onclick();assert(el('status').textContent.includes('限幅'))`,{document:{getElementById:id=>elems[id]},assert});
console.log('479 rows × 4 horizons checked')
