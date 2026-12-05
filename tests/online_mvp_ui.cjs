const fs=require('fs'),vm=require('vm'),crypto=require('crypto');
const payload=JSON.parse(fs.readFileSync(0,'utf8'));
class Element {
  constructor(tag){this.tag=tag;this.children=[];this.value='';this.textContent='';this.dataset={};this.hidden=false;this.disabled=false;this.className='';}
  append(e){this.children.push(e);} replaceChildren(){this.children=[];} addEventListener(){} setAttribute(){} focus(){}
  querySelectorAll(s){const out=[];const walk=e=>{for(const c of e.children){if(s==='[data-opportunity-id]'&&c.dataset.opportunityId)out.push(c);walk(c);}};walk(this);return out;}
  querySelector(s){const walk=e=>{for(const c of e.children){if(s.startsWith('.')&&c.className.split(' ').includes(s.slice(1)))return c;const match=walk(c);if(match)return match;}return null;};return walk(this);}
}
const elements={};for(const id of ['project-text','status','project-file','github-url','read-github','discover','access-code','recommendations','understanding','clarifications','workspace-content','project-select','new-project','discovery-activity','processing-acknowledgment'])elements[id]=new Element(id);
elements['processing-acknowledgment'].checked=true;
elements['access-code'].value='x'.repeat(32);
let stored={},request=null,response={...payload.result,discovery_id:'11111111-1111-4111-8111-111111111111',
  recommendations:payload.result.recommendations.map(x=>({...x,recommendation_id:'22222222-2222-4222-8222-222222222222'}))},fail=false,calls=0,feedbackRequest=null;
const context={document:{querySelector:s=>s==='#intelligence-field'?null:elements[s.slice(1)],createElement:t=>new Element(t)},
  window:{NEXTWISE_WORKSPACE_KEY:'nextwise.online.workspace.v2',NEXTWISE_IMPORT_LEGACY:true},
  crypto,URL,localStorage:{getItem:k=>stored[k]||null,setItem:(k,v)=>{stored[k]=v;}},AbortController,setTimeout,clearTimeout,
  fetch:async(url,options)=>{if(url==='/api/feedback'){feedbackRequest=JSON.parse(options.body);return {ok:true,json:async()=>({event_id:'fixture'})};}calls++;request=JSON.parse(options.body);return {ok:!fail,json:async()=>fail?{message:'Synthetic failure'}:response};},readProjectFile:async()=>'',console};
vm.runInNewContext(fs.readFileSync(payload.script,'utf8'),context);
elements['project-text'].value='A small clinic needs help with appointment scheduling.';
(async()=>{await elements.discover.onclick();
 const card=elements.recommendations.children.find(e=>e.tag==='article');
 if(!card.children.some(e=>e.tag==='h2'&&e.textContent==='Synthetic scheduling innovation'))throw Error('Recommendation did not render');
 const details=card.children.find(e=>e.tag==='details');
 if(!details||details.open||details.children[0].textContent!=='View full analysis'||!details.children.some(e=>e.tag==='a'&&e.href==='https://example.com/source'))throw Error('Expandable source link missing');
 if(!card.children.some(e=>e.textContent==='Bookings')||!card.children.some(e=>e.textContent==='Review appointment reminders')||!card.children.some(e=>e.textContent==='Compare reminders'))throw Error('Compact fields missing');
 const form=card.children.find(e=>e.tag==='details'&&e.children[0].textContent==='Share optional feedback');
 if(!form||!form.children.some(e=>e.textContent.includes('do not include confidential')))throw Error('Feedback confidentiality reminder missing');
 form.children.find(e=>e.tag==='label').children[0].value='not_relevant';
 form.children.find(e=>e.textContent==='Send feedback').onclick();await new Promise(resolve=>setTimeout(resolve,0));
 if(!feedbackRequest||feedbackRequest.discovery_id!=='11111111-1111-4111-8111-111111111111'||feedbackRequest.recommendation_id!=='22222222-2222-4222-8222-222222222222'||feedbackRequest.evaluation!=='not_relevant')throw Error('Feedback references were not submitted');
 const snapshot=JSON.stringify(stored);const readingCalls=calls;details.open=true;details.open=false;
 if(JSON.stringify(stored)!==snapshot||calls!==readingCalls)throw Error('Reading changed state or requested providers');
 const actions=card.children.find(e=>e.className==='lens-actions');
 for(const label of ['Remember','Explore','Dismiss'])if(!actions.children.some(e=>e.textContent===label))throw Error('Missing '+label);
 actions.children.find(e=>e.textContent==='Remember').onclick();
 const saved=JSON.parse(stored['nextwise.online.workspace.v2']);
 if(!saved.projects[0].latestDiscoveryAt||!saved.projects[0].records[0].discoveredAt)throw Error('Discovery timestamps missing');
 if(!saved.projects[0].records[0].remembered||!saved.projects[0].records[0].item.source_quote)throw Error('Complete opportunity not saved');
 if(saved.projects[0].records[0].item.novelty_status!=='novelty_unverified')throw Error('Novelty label not persisted');
 if(!card.children.some(e=>e.textContent==='Novelty not established'))throw Error('Novelty label not displayed');
 await elements.discover.onclick();
 const again=JSON.parse(stored['nextwise.online.workspace.v2']).projects[0].records[0];
 if(again.discoveredAt!==saved.projects[0].records[0].discoveredAt||!again.rediscoveredAt)throw Error('Rediscovery timestamps incorrect');
 if(request.history[0].decision!=='remember'||request.history[0].source_url!=='https://example.com/source')throw Error('Decision history not sent');
 const before=JSON.parse(stored['nextwise.online.workspace.v2']).projects[0];
 response={understanding:'Needs clarification',clarifications:['What is the goal?'],recommendations:[]};await elements.discover.onclick();
 if(!elements['discovery-activity'].hidden)throw Error('Clarification left activity running');
 let after=JSON.parse(stored['nextwise.online.workspace.v2']).projects[0];
 if(after.latestDiscoveryAt!==before.latestDiscoveryAt||after.latest[0]!==before.latest[0])throw Error('Clarification replaced discovery');
 fail=true;await elements.discover.onclick();after=JSON.parse(stored['nextwise.online.workspace.v2']).projects[0];
 if(!elements['discovery-activity'].hidden)throw Error('Failure left activity running');
 if(after.latestDiscoveryAt!==before.latestDiscoveryAt||after.latest[0]!==before.latest[0])throw Error('Failure replaced discovery');
 fail=false;response={understanding:'No evidence',clarifications:[],recommendations:[],completed_at:'2026-11-30T12:48:00Z'};await elements.discover.onclick();
 after=JSON.parse(stored['nextwise.online.workspace.v2']).projects[0];
 if(after.latestDiscoveryAt!==response.completed_at||after.latest.length||!elements.recommendations.children.some(e=>e.textContent.includes('No supported opportunities')))throw Error('Zero result not recorded');
 for(const count of [1,2,3]){
   response={...payload.result,recommendations:Array.from({length:count},(_,i)=>({...payload.result.recommendations[0],source_url:'https://example.com/count'+i}))};
   await elements.discover.onclick();
   if(elements.recommendations.children.filter(e=>e.tag==='article').length!==count)throw Error('Incorrect recommendation count '+count);
 }
 const heading=elements.recommendations.children.find(e=>e.tag==='h2').textContent;
 const formatted=new Date(response.completed_at).toLocaleString(undefined,{dateStyle:'long',timeStyle:'short'});
 if(!heading.includes(formatted))throw Error('Discovery time is not local formatted');
 console.log('PASS: packaged frontend renders and preserves opportunity history');
})().catch(e=>{console.error(e);process.exitCode=1});
