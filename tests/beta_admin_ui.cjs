'use strict';
const assert=require('node:assert/strict'), vm=require('node:vm'), fs=require('node:fs'),path=require('node:path');
const adminSource=fs.readFileSync(path.join(path.dirname(process.argv[2]),'privacy_review.js'),'utf8')+'\n'+fs.readFileSync(process.argv[2],'utf8');
function node(){return {textContent:'',children:[],append(x){this.children.push(x);},replaceChildren(){this.children=[];},get valueAsNumber(){return Number(this.value);}};}
const elements={'#admin-status':node(),'#admin-overview':node(),'#admin-refresh':node(),'#admin-shutdown':node()};
const document={querySelector:s=>elements[s],createElement:()=>node()};
const payload={settings:{quota_timezone:'<untrusted>',discovery_enabled:true,version:4,max_admitted:5,user_daily:1,user_monthly:10,global_daily:5,global_monthly:50},usage:{completed:1,recorded_confirmed_cost_microusd:null},users:{},
  feedback:{feasibility:{responses:0,eligible:1,missing:1}},open_investigations:0};
let calls=[];
const fetch=async (url,options)=>{calls.push(url);assert.equal(options.method,'POST');return {ok:true,json:async()=>url==='/api/admin/users-page'?{users:[{user_id:'fixture-id',status:'admitted'}]}:payload};};
vm.runInNewContext(adminSource,{document,fetch,window:{confirm:()=>true}});
setImmediate(async()=>{
  assert.deepEqual(calls,['/api/admin/overview']);assert.equal(elements['#admin-status'].textContent,'Overview updated.');
  const text=elements['#admin-overview'].children.map(n=>n.textContent).join('\n');
  assert.match(text,/0 responses \/ 1 eligible; 1 missing/);assert.match(text,/not a monetary cap/);
  assert.match(text,/Quota timezone: <untrusted>/);assert.match(text,/Recorded confirmed micro-USD: Not recorded/);
  await elements['#admin-shutdown'].onclick();
  assert.deepEqual(calls,['/api/admin/overview','/api/admin/shutdown','/api/admin/overview']);
  const save=elements['#admin-overview'].children.find(n=>n.textContent==='Save limits');await save.onclick();
  assert.deepEqual(calls.slice(-2),['/api/admin/limits','/api/admin/overview']);
  const loadUsers=elements['#admin-overview'].children.find(n=>n.textContent==='Load users');await loadUsers.onclick();
  const container=elements['#admin-overview'].children.find(n=>n.children.some(c=>c.children.some(x=>x.textContent.includes('fixture-id'))));
  const line=container.children.find(c=>c.children.some(x=>x.textContent.includes('fixture-id')));
  const suspend=line.children.find(c=>c.textContent==='Suspend');await suspend.onclick();
  assert.deepEqual(calls.slice(-2),['/api/admin/user-state','/api/admin/overview']);
  const french={'#admin-status':node(),'#admin-overview':node(),'#admin-refresh':node(),'#admin-shutdown':node()};
  vm.runInNewContext(adminSource,{document:{querySelector:s=>french[s],createElement:()=>node()},
    fetch,window:{NEXTWISE_LANGUAGE:'fr',confirm:()=>true}});
  setImmediate(()=>{const body=french['#admin-overview'].children.map(n=>n.textContent).join('\n');
    assert.match(body,/0 réponses \/ 1 admissibles ; 1 manquantes/);
    assert.match(body,/Fuseau horaire des quotas: <untrusted>/);});
});
