const fs=require('fs'),vm=require('vm'),assert=require('assert');
const nodes={'#app':{innerHTML:''}};
const ctx=vm.createContext({console,Intl,URLSearchParams,localStorage:{getItem:()=>null},location:{pathname:'/',search:''},document:{addEventListener:()=>{},querySelector:s=>nodes[s],querySelectorAll:()=>[]}});
const src=fs.readFileSync('static/app.js','utf8');
vm.runInContext(src.slice(0,src.indexOf("document.addEventListener('click'")),ctx);
vm.runInContext('products='+fs.readFileSync('tools/test-products.json','utf8'),ctx);
vm.runInContext('home()',ctx);
assert(nodes['#app'].innerHTML.includes('campaign-hero'));
assert(!nodes['#app'].innerHTML.includes('gaming.svg'));
assert.equal((nodes['#app'].innerHTML.match(/class="campaign-group"/g)||[]).length,3);
ctx.location.pathname='/offers';vm.runInContext('catalog()',ctx);
assert.equal((nodes['#app'].innerHTML.match(/class="campaign-banner /g)||[]).length,3);
const id=vm.runInContext('campaignGroups()[0].id',ctx);
ctx.location.search='?campaign='+id;vm.runInContext('catalog()',ctx);
assert.equal((nodes['#app'].innerHTML.match(/class="campaign-banner /g)||[]).length,1);
ctx.location.search='?campaign=expired';vm.runInContext('catalog()',ctx);assert(nodes['#app'].innerHTML.includes('có thể đã kết thúc'));
vm.runInContext('products=[];home()',ctx);assert(!nodes['#app'].innerHTML.includes('data-banner='));
console.log('Campaign rendering: homepage, 3 groups, selection, expired and empty states OK');

