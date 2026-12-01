'use strict';
const assert=require('node:assert/strict'), vm=require('node:vm'), fs=require('node:fs');
function node(){return {textContent:'',children:[],append(x){this.children.push(x);},replaceChildren(){this.children=[];}};}
const elements={'#admin-status':node(),'#admin-overview':node(),'#admin-refresh':node()};
const document={querySelector:s=>elements[s],createElement:()=>node()};
const payload={settings:{quota_timezone:'<untrusted>'},usage:{completed:1,recorded_confirmed_cost_microusd:null},users:{},
  feedback:{feasibility:{responses:0,eligible:1,missing:1}},open_investigations:0};
let calls=0;
const fetch=async (url,options)=>{calls++;assert.equal(url,'/api/admin/overview');assert.equal(options.method,'POST');return {ok:true,json:async()=>payload};};
vm.runInNewContext(fs.readFileSync(process.argv[2],'utf8'),{document,fetch});
setImmediate(()=>{
  assert.equal(calls,1);assert.equal(elements['#admin-status'].textContent,'Overview updated.');
  const text=elements['#admin-overview'].children.map(n=>n.textContent).join('\n');
  assert.match(text,/0 responses \/ 1 eligible; 1 missing/);assert.match(text,/not a monetary cap/);
  assert.match(text,/Quota timezone: <untrusted>/);assert.match(text,/Recorded confirmed micro-USD: Not recorded/);
});
