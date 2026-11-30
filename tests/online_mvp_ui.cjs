const fs=require('fs'),vm=require('vm'),crypto=require('crypto');
const payload=JSON.parse(fs.readFileSync(0,'utf8'));
class Element {
  constructor(tag){this.tag=tag;this.children=[];this.value='';this.textContent='';this.dataset={};this.hidden=false;this.disabled=false;this.className='';}
  append(e){this.children.push(e);} replaceChildren(){this.children=[];} addEventListener(){} setAttribute(){} focus(){}
  querySelectorAll(s){const out=[];const walk=e=>{for(const c of e.children){if(s==='[data-opportunity-id]'&&c.dataset.opportunityId)out.push(c);walk(c);}};walk(this);return out;}
  querySelector(s){const walk=e=>{for(const c of e.children){if(s.startsWith('.')&&c.className.split(' ').includes(s.slice(1)))return c;const match=walk(c);if(match)return match;}return null;};return walk(this);}
}
const elements={};for(const id of ['project-text','status','project-file','github-url','read-github','discover','access-code','recommendations','understanding','clarifications','workspace-content','project-select','new-project'])elements[id]=new Element(id);
elements['access-code'].value='x'.repeat(32);
let stored={},request=null;
const context={document:{querySelector:s=>s==='#intelligence-field'?null:elements[s.slice(1)],createElement:t=>new Element(t)},
  crypto,URL,localStorage:{getItem:k=>stored[k]||null,setItem:(k,v)=>{stored[k]=v;}},AbortController,setTimeout,clearTimeout,
  fetch:async(url,options)=>{request=JSON.parse(options.body);return {ok:true,json:async()=>payload.result};},readProjectFile:async()=>'',console};
vm.runInNewContext(fs.readFileSync(payload.script,'utf8'),context);
elements['project-text'].value='A small clinic needs help with appointment scheduling.';
(async()=>{await elements.discover.onclick();
 const card=elements.recommendations.children[0];
 if(card.children[0].textContent!=='Synthetic scheduling innovation')throw Error('Recommendation did not render');
 const details=card.children.find(e=>e.tag==='details');
 if(!details||!details.children.some(e=>e.tag==='a'&&e.href==='https://example.com/source'))throw Error('Expandable source link missing');
 const actions=card.children.find(e=>e.className==='lens-actions');
 for(const label of ['Remember','Explore','Dismiss'])if(!actions.children.some(e=>e.textContent===label))throw Error('Missing '+label);
 actions.children.find(e=>e.textContent==='Remember').onclick();
 const saved=JSON.parse(stored['nextwise.online.workspace.v2']);
 if(!saved.projects[0].records[0].remembered||!saved.projects[0].records[0].item.source_quote)throw Error('Complete opportunity not saved');
 if(saved.projects[0].records[0].item.novelty_status!=='novelty_unverified')throw Error('Novelty label not persisted');
 if(!card.children.some(e=>e.textContent==='Novelty not established'))throw Error('Novelty label not displayed');
 await elements.discover.onclick();
 if(request.history[0].decision!=='remember'||request.history[0].source_url!=='https://example.com/source')throw Error('Decision history not sent');
 console.log('PASS: packaged frontend renders and preserves opportunity history');
})().catch(e=>{console.error(e);process.exitCode=1});
