'use strict';
const $=s=>document.querySelector(s), project=$('#project-text'), status=$('#status');
const tr=text=>window.WhatNextI18n?.ui(text)||text;
const STORE=window.NEXTWISE_WORKSPACE_KEY, LEGACY='nextwise.online.project.v1';
const MAX_PROJECTS=10, MAX_RECORDS=100, MAX_NOTES=4000, MAX_BYTES=1500000;
const decisions=['seen','remember','explore','dismiss'];
const fields=['innovation','project_area','improvement','relevance','feasibility','cost','effort','uncertainty','next_action','source_id','source_quote','novelty','novelty_status','application','comparison','classification','source_url','source_title','publication_date','date_status','recommendation_id','discovery_id'];
const clone=value=>JSON.parse(JSON.stringify(value));
const stamp=()=>new Date().toISOString();
const utcTime=v=>typeof v==='string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$/.test(v) && !Number.isNaN(Date.parse(v))?v:'';
const localTime=v=>new Date(v).toLocaleString(window.NEXTWISE_LANGUAGE||undefined,{dateStyle:'long',timeStyle:'short'});
function newId(){return crypto.randomUUID();}
function freshProject(description=''){return {id:newId(),description,updatedAt:stamp(),understanding:'',clarifications:[],latest:[],records:[]};}
function validId(value){return typeof value==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value);}
function validUrl(value){try{if(typeof value!=='string'||/[\u0000-\u001f\u007f]/.test(value))return false;const u=new URL(value);return u.protocol==='https:'&&!u.username&&!u.password&&value.length<=2048;}catch(_){return false;}}
function cleanItem(item){
  if(!item||typeof item!=='object'||!validUrl(item.source_url)||typeof item.innovation!=='string')return null;
  const result={};for(const key of fields){const v=item[key];if(typeof v==='string')result[key]=key==='source_url'?v:v.slice(0,1200);else if(key==='publication_date'&&v===null)result[key]=null;}
  return result;
}
function cleanRecord(r){
  if(!r||typeof r!=='object'||!validUrl(r.id))return null;
  const item=cleanItem(r.item);
  return {id:r.id,item,innovation:typeof r.innovation==='string'?r.innovation.slice(0,300):(item?.innovation||'Previously reviewed opportunity').slice(0,300),
    defaultInnovation:(r.defaultInnovation===true&&r.innovation==='Previously reviewed opportunity')||(typeof r.innovation!=='string'&&!item?.innovation),
    decision:decisions.includes(r.decision)?r.decision:'seen',remembered:r.remembered===true,
    previousDecision:decisions.includes(r.previousDecision)&&r.previousDecision!=='dismiss'?r.previousDecision:'seen',
    notes:typeof r.notes==='string'?r.notes.slice(0,MAX_NOTES):'',progress:['not_started','investigating','completed'].includes(r.progress)?r.progress:'not_started',
    updatedAt:typeof r.updatedAt==='string'?r.updatedAt.slice(0,40):'', discoveredAt:utcTime(r.discoveredAt), rediscoveredAt:utcTime(r.rediscoveredAt)};
}
function cleanState(raw){
  if(!raw||raw.version!==2||!Array.isArray(raw.projects)||raw.projects.length>MAX_PROJECTS||!raw.projects.length)throw Error('Invalid workspace');
  const ids=new Set();
  const projects=raw.projects.map(p=>{
    if(!p||typeof p.id!=='string'||p.id.length>100||ids.has(p.id)||typeof p.description!=='string'||p.description.length>12000||!Array.isArray(p.records)||p.records.length>MAX_RECORDS)throw Error('Invalid project');
    ids.add(p.id);const seen=new Set(),records=[];
    for(const r of p.records){const clean=cleanRecord(r);if(!clean)throw Error('Invalid opportunity');if(!seen.has(clean.id)){records.push(clean);seen.add(clean.id);}}
    return {id:p.id,description:p.description,updatedAt:typeof p.updatedAt==='string'?p.updatedAt.slice(0,40):'',
      latestDiscoveryAt:utcTime(p.latestDiscoveryAt),latestDiscoveryId:validId(p.latestDiscoveryId)?p.latestDiscoveryId:'', understanding:typeof p.understanding==='string'?p.understanding.slice(0,3000):'',
      clarifications:Array.isArray(p.clarifications)?p.clarifications.filter(x=>typeof x==='string').slice(0,2).map(x=>x.slice(0,300)):[],
      latest:Array.isArray(p.latest)?p.latest.filter(x=>typeof x==='string'&&seen.has(x)).slice(0,3):[],records};
  });
  return {version:2,current:ids.has(raw.current)?raw.current:projects[0].id,projects,
    unassigned:Array.isArray(raw.unassigned)?raw.unassigned.map(cleanRecord).filter(Boolean).slice(-100):[]};
}
function migrate(old){
  const description=typeof old?.project==='string'?old.project.slice(0,12000):'';
  const first=freshProject(description), state={version:2,current:first.id,projects:[first],unassigned:[]};
  const byDescription=new Map([[description.trim(),first]]);
  if(old?.choices&&typeof old.choices==='object'&&!Array.isArray(old.choices))for(const [key,decision] of Object.entries(old.choices)){
    const at=key.lastIndexOf('\n');if(at<0||!decisions.includes(decision)||!validUrl(key.slice(at+1)))continue;
    const text=key.slice(0,at).trim();if(text.length>12000)continue;
    let p=byDescription.get(text);if(!p&&state.projects.length<MAX_PROJECTS){p=freshProject(text);state.projects.push(p);byDescription.set(text,p);}
    if(!p||p.records.length>=MAX_RECORDS)continue;
    const id=key.slice(at+1);if(!p.records.some(r=>r.id===id))p.records.push(cleanRecord({id,decision,remembered:decision==='remember'}));
  }
  if(Array.isArray(old?.history))for(const h of old.history.slice(-100)){
    if(!h||!validUrl(h.source_url)||!decisions.includes(h.decision))continue;
    // v1 history was global, so its project cannot be established safely.
    if(!state.unassigned.some(r=>r.id===h.source_url))state.unassigned.push(cleanRecord({id:h.source_url,innovation:h.innovation,decision:h.decision}));
  }
  return state;
}
let state,storageAvailable=true, busy=false, ingesting=false,clarificationPending=null;
try{
  const stored=localStorage.getItem(STORE);
  if(stored)state=cleanState(JSON.parse(stored));
  else {const legacy=window.NEXTWISE_IMPORT_LEGACY?localStorage.getItem(LEGACY):null;state=legacy?migrate(JSON.parse(legacy)):{version:2,current:null,projects:[freshProject()],unassigned:[]};if(!state.current)state.current=state.projects[0].id;try{localStorage.setItem(STORE,JSON.stringify(state));}catch(_){storageAvailable=false;status.textContent=tr('Browser storage is unavailable. Existing data has been left intact; changes cannot be saved.');}}
}catch(_){state={version:2,current:null,projects:[freshProject()],unassigned:[]};state.current=state.projects[0].id;storageAvailable=false;status.textContent=tr('Saved workspace could not be read. Existing browser data has been left intact; changes cannot be saved.');}
function current(){return state.projects.find(p=>p.id===state.current);}
function commit(change){
  if(!storageAvailable){status.textContent=tr('Browser storage is unavailable. This change was not saved.');return false;}
  try{const next=clone(state);change(next);const raw=JSON.stringify(next);if(raw.length>MAX_BYTES)throw Error('Workspace limit');localStorage.setItem(STORE,raw);state=next;return true;}
  catch(_){status.textContent=tr('Browser storage is full or unavailable. This change was not saved; your existing workspace is unchanged.');return false;}
}
function add(tag,text,parent){const e=document.createElement(tag);e.textContent=text;parent.append(e);return e;}
function button(label,parent,action){const b=add('button',label,parent);b.type='button';b.className='button quiet';b.onclick=action;return b;}
async function submitFeedback(discoveryId,recommendationId,eventType,evaluation,comment,message){
  if(!validId(discoveryId)||(recommendationId&&!validId(recommendationId)))return;
  message.textContent=tr('Sending feedback…');
  try{
    const response=await fetch('/api/feedback',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({discovery_id:discoveryId,recommendation_id:recommendationId||null,event_type:eventType,
        evaluation,comment:comment||null,idempotency_key:crypto.randomUUID()})});
    if(!response.ok)throw Error();message.textContent=tr('Thank you. Your feedback was saved.');
  }catch(_){message.textContent=tr('Feedback could not be saved. Your discovery remains available.');}
}
function recommendationFeedback(item,parent){
  if(!validId(item?.discovery_id)||!validId(item?.recommendation_id))return;
  const form=add('details','',parent);add('summary',tr('Share optional feedback'),form);
  add('p',tr('Please do not include confidential project information in feedback.'),form).className='meta';
  const label=add('label',tr('Reason'),form),choice=add('select','',label);
  for(const [value,text] of [['',tr('Choose a reason')],['already_known',tr('Already known')],['already_implemented',tr('Already implemented')],
    ['not_relevant',tr('Not relevant')],['too_expensive',tr('Too expensive')],['too_complex',tr('Too complex')],
    ['insufficient_evidence',tr('Insufficient evidence')],['insufficient_novelty',tr('Insufficient novelty')],['valuable',tr('Valuable and worth exploring')]]){
    const option=add('option',text,choice);option.value=value;
  }
  const commentLabel=add('label',tr('Optional comment (up to 500 characters)'),form),comment=add('textarea','',commentLabel);comment.maxLength=500;
  const message=add('p','',form);message.setAttribute('role','status');
  button(tr('Send feedback'),form,()=>{if(!choice.value){message.textContent=tr('Choose a reason or skip feedback.');return;}
    submitFeedback(item.discovery_id,item.recommendation_id,'reason',choice.value,comment.value,message);});
}
function discoveryFeedback(discoveryId,parent){
  if(!validId(discoveryId))return;
  const section=add('details','',parent);add('summary',tr('Rate this discovery (optional)'),section);
  add('p',tr('Rate any dimension from 1 to 5, or skip it. Please do not include confidential information.'),section).className='meta';
  for(const [type,title] of [['usefulness',tr('Overall usefulness')],['relevance',tr('Relevance')],['novelty',tr('Novelty to you')],['feasibility',tr('Feasibility')],['actionability',tr('Actionability')]]){
    const row=add('div','',section),label=add('label',title,row),choice=add('select','',label);
    for(const value of ['','1','2','3','4','5']){const option=add('option',value||tr('Skip'),choice);option.value=value;}
    const message=add('span','',row);message.setAttribute('role','status');
    button(tr('Save'),row,()=>{if(choice.value)submitFeedback(discoveryId,null,type,choice.value,null,message);});
  }
}
function projectFor(s){return s.projects.find(p=>p.id===s.current);}
function findRecord(s,id){return projectFor(s).records.find(r=>r.id===id);}
function discoveryHistory(p=current()){
  return p.records.filter(r=>r.id.length<=300&&r.innovation.length<=300&&decisions.includes(r.decision)).slice(-10)
    .map(r=>({innovation:r.innovation,source_url:r.id,decision:r.decision}));
}
function updateDescription(value){
  const next=value.slice(0,12000);if(next===current().description)return true;
  return commit(s=>{const p=projectFor(s);p.description=next;p.updatedAt=stamp();});
}
function setProjectText(value){project.value=value.slice(0,12000);const saved=updateDescription(project.value);refreshProjects();return saved;}
function refreshProjects(){
  const select=$('#project-select');select.replaceChildren();
  for(const p of state.projects){const o=add('option',p.description.trim().replace(/\s+/g,' ').slice(0,55)||tr('Untitled project'),select);o.value=p.id;o.selected=p.id===state.current;}
  select.disabled=busy||ingesting;$('#new-project').disabled=busy||ingesting;
}
function mutateRecord(id,action,message,location){
  if(commit(s=>{const r=findRecord(s,id);if(!r)throw Error('Missing opportunity');action(r);r.updatedAt=stamp();})){
    render();const dismissed=current().records.find(r=>r.id===id)?.decision==='dismiss';
    if(dismissed){const history=$('#workspace-content .dismissed-history');if(history)history.open=true;}
    const scope=dismissed||location==='workspace'?$('#workspace-content'):$('#recommendations');
    const node=Array.from(scope.querySelectorAll('[data-opportunity-id]')).find(e=>e.dataset.opportunityId===id);
    if(node){const note=node.querySelector('.decision-feedback');if(note)note.textContent=message;node.tabIndex=-1;node.focus();}status.textContent=message;
  }
}
function safeLink(parent,url,title){if(!validUrl(url))return;const link=add('a',title||tr('Source'),parent);link.href=url;link.target='_blank';link.rel='noopener noreferrer';}
function renderCard(r,parent,location){
  const card=add('article','',parent);card.className='card recommendation';card.dataset.opportunityId=r.id;
  const item=r.item;
  if(item?.project_area){const area=add('p',item.project_area,card);area.className='opportunity-area';}
  add('h2',item?.innovation||(r.defaultInnovation?tr('Previously reviewed opportunity'):r.innovation),card);
  const badge=add('p',r.decision==='dismiss'?tr('Dismissed'):r.decision==='explore'?(r.remembered?tr('Remembered · Exploring'):tr('Exploring')):r.remembered?tr('Remembered'):tr('Active'),card);badge.className='decision-badge';
  if(!item){add('p',tr('An earlier decision was preserved, but the original recommendation and evidence are not available.'),card);safeLink(card,r.id,tr('Original source'));}
  else {
    const noveltyLabels={recent_development:tr('Recent development (source claim; not independently verified)'),established_opportunity:tr('Established opportunity'),novelty_unverified:tr('Novelty not established')};
    const novelty=add('p',noveltyLabels[item.novelty_status]||tr('Novelty not established'),card);novelty.className='meta';
    for(const [label,key] of [[tr('What it could improve'),'improvement'],[tr('How'),'application']])if(item[key]){add('h3',label,card);add('p',item[key],card);}
    const details=add('details','',card);details.className='lens-details';add('summary',tr('View full analysis'),details);
    add('p',r.discoveredAt?tr('First discovered: ')+localTime(r.discoveredAt):tr('First discovery time unavailable.'),details);
    if(r.rediscoveredAt)add('p',tr('Current assessment rediscovered: ')+localTime(r.rediscoveredAt),details);
    for(const [label,key] of [[tr('Novelty'),'novelty'],[tr('Why it matters'),'relevance'],[tr('How to apply'),'application'],[tr('Why this opportunity'),'comparison'],[tr('Feasibility'),'feasibility'],[tr('Cost'),'cost'],[tr('Integration effort'),'effort'],[tr('Uncertainty'),'uncertainty'],[tr('Next action'),'next_action']])if(item[key]){add('h3',label,details);add('p',item[key],details);}
    add('p',item.publication_date?tr('Publication date reported by search provider: ')+item.publication_date+tr(' (not independently verified).'):tr('Publication date: not verified.'),details);
    if(item.source_quote)add('blockquote',item.source_quote,details);safeLink(details,r.id,item.source_title||tr('Source'));
    if(r.decision==='explore'){
      const exploration=add('section','',details);exploration.className='exploration';add('h3',tr('Your investigation'),exploration);
      add('p',tr('Use the existing evidence and next action above to investigate. Notes stay in this browser.'),exploration);
      add('h4',tr('Prerequisites'),exploration);add('p',tr('No separate prerequisites were supplied. Review feasibility and integration effort above.'),exploration);
      const label=add('label',tr('Investigation notes'),exploration),note=add('textarea','',exploration);note.value=r.notes;note.maxLength=MAX_NOTES;label.append(note);
      const progressLabel=add('label',tr('Progress'),exploration),progress=add('select','',exploration);
      for(const [v,t] of [['not_started',tr('Not started')],['investigating',tr('Investigating')],['completed',tr('Completed')]]){const option=add('option',t,progress);option.value=v;option.selected=r.progress===v;}progressLabel.append(progress);
      button(tr('Save notes and progress'),exploration,()=>{const text=note.value,level=progress.value;mutateRecord(r.id,x=>{x.notes=text.slice(0,MAX_NOTES);x.progress=level;},tr('Investigation notes saved.'),location);});
    }
  }
  const actions=add('div','',card);actions.className='lens-actions';
  if(r.decision==='dismiss')button(tr('Undo dismissal'),actions,()=>mutateRecord(r.id,x=>{x.decision=x.previousDecision;if(!current().latest.includes(x.id))x.remembered=true;},tr('Dismissal undone.'),location));
  else {
    const remember=button(r.remembered?tr('Remembered'):tr('Remember'),actions,()=>mutateRecord(r.id,x=>{x.remembered=true;if(x.decision!=='explore')x.decision='remember';},tr('Remembered in this browser.'),location));remember.setAttribute('aria-pressed',String(r.remembered));
    if(item){const explore=button(tr('Explore'),actions,()=>mutateRecord(r.id,x=>{x.decision='explore';},tr('Exploration opened.'),location));explore.setAttribute('aria-pressed',String(r.decision==='explore'));}
    button(tr('Dismiss'),actions,()=>mutateRecord(r.id,x=>{x.previousDecision=x.decision;x.decision='dismiss';},tr('Dismissed. You can undo this in Dismissed opportunities.'),location));
    if(location==='workspace'&&r.remembered)button(tr('Remove from saved'),actions,()=>mutateRecord(r.id,x=>{x.remembered=false;if(x.decision==='remember')x.decision='seen';},tr('Removed from saved opportunities.'),location));
  }
  if(item)recommendationFeedback(item,card);
  const feedback=add('p','',card);feedback.className='decision-feedback';feedback.setAttribute('role','status');
  return card;
}
function render(){
  refreshProjects();const p=current(),under=$('#understanding'),recommendations=$('#recommendations'),workspace=$('#workspace-content');
  under.replaceChildren();recommendations.replaceChildren();workspace.replaceChildren();$('#clarifications').replaceChildren();
  if(p.understanding){add('h2',tr('Project understanding'),under);add('p',p.understanding,under);}
  for(const q of p.clarifications)add('p',q,$('#clarifications'));
  if(clarificationPending&&clarificationPending.projectId===p.id){const label=add('label',tr('Your clarification'),$('#clarifications'));const answer=add('textarea','',label);answer.id='clarification-answer';answer.maxLength=2000;add('p',tr('Answer the questions above, then select Discover to continue this discovery. The continuation expires after 30 minutes.'),$('#clarifications'));}
  const active=p.latest.map(id=>p.records.find(r=>r.id===id)).filter(r=>r&&r.decision!=='dismiss');
  add('h2',tr('Discovery results')+(p.latestDiscoveryAt?' - '+localTime(p.latestDiscoveryAt):''),recommendations);
  if(p.latestDiscoveryAt)add('p',tr('Discovery reflects the information available at the time of research. Results may differ when a new discovery is performed.'),recommendations).className='meta';
  discoveryFeedback(p.latestDiscoveryId,recommendations);
  if(!p.latest.length)add('p',p.latestDiscoveryAt?tr('No supported opportunities found in this discovery.'):tr('Your latest discovery results will appear here.'),recommendations).className='meta';
  else if(!active.length)add('p',tr('No active opportunities in the latest discovery.'),recommendations).className='meta';
  for(const r of active)renderCard(r,recommendations,'active');
  const saved=p.records.filter(r=>r.decision!=='dismiss'&&(r.remembered||r.decision==='explore'));
  add('h3',tr('Saved & exploring (')+saved.length+')',workspace);
  add('p',tr('Remembered: ')+saved.filter(r=>r.remembered).length+tr(' · Exploring: ')+saved.filter(r=>r.decision==='explore').length,workspace).className='meta';
  if(!saved.length)add('p',tr('No saved or exploring opportunities yet.'),workspace).className='meta';
  for(const r of saved)renderCard(r,workspace,'workspace');
  const dismissed=p.records.filter(r=>r.decision==='dismiss');
  const history=add('details','',workspace);history.className='dismissed-history';add('summary',tr('Dismissed opportunities (')+dismissed.length+')',history);
  if(!dismissed.length)add('p',tr('No dismissed opportunities.'),history).className='meta';
  for(const r of dismissed)renderCard(r,history,'history');
  if(state.unassigned.length){const old=add('details','',workspace);add('summary',tr('Earlier unassigned history (')+state.unassigned.length+')',old);add('p',tr('These older decisions could not be reliably associated with a project. Their original details are unavailable.'),old);for(const r of state.unassigned){const line=add('p',(r.defaultInnovation?tr('Previously reviewed opportunity'):r.innovation)+' — '+tr(r.decision)+' ',old);safeLink(line,r.id,tr('Source'));}}
}
project.addEventListener('input',()=>{if(updateDescription(project.value))refreshProjects();});
$('#project-select').onchange=e=>{const id=e.target.value;if(commit(s=>{s.current=id;})){clarificationPending=null;project.value=current().description;status.textContent=tr('Project changed.');render();}else refreshProjects();};
$('#new-project').onclick=()=>{if(state.projects.length>=MAX_PROJECTS){status.textContent=tr('This browser workspace holds up to ')+MAX_PROJECTS+tr(' projects.');return;}if(commit(s=>{const p=freshProject();s.projects.push(p);s.current=p.id;})){clarificationPending=null;project.value='';status.textContent=tr('New project created.');render();project.focus();}};
$('#project-file').onchange=async e=>{const file=e.target.files?.[0];if(!file||busy||ingesting)return;ingesting=true;$('#discover').disabled=true;refreshProjects();try{if(setProjectText(await readProjectFile(file)))status.textContent=tr('Review the extracted text before discovery.');}catch(error){status.textContent=tr(error.message);}finally{e.target.value='';ingesting=false;$('#discover').disabled=false;refreshProjects();}};
$('#read-github').onclick=async()=>{if(busy||ingesting)return;ingesting=true;const b=$('#read-github');b.disabled=true;$('#discover').disabled=true;refreshProjects();status.textContent=tr('Reading public repository…');try{const r=await fetch('/api/github',{method:'POST',headers:{'Content-Type':'application/json','X-Nextwise-Access':$('#access-code').value},body:JSON.stringify({url:$('#github-url').value})});const data=await r.json();if(!r.ok)throw new Error(data.message);if(setProjectText(data.text))status.textContent=tr(data.notice);}catch(error){status.textContent=tr(['TypeError','SyntaxError'].includes(error.name)?'Repository could not be read.':error.message||'Repository could not be read.');}finally{ingesting=false;b.disabled=false;$('#discover').disabled=false;refreshProjects();}};
$('#discover').onclick=async()=>{
  if(busy||ingesting)return;if(project.value.trim().length<20){status.textContent=tr('Describe your project in at least 20 characters.');return;}
  if(!$('#processing-acknowledgment').checked){status.textContent=tr('Acknowledge external processing before discovery.');$('#processing-acknowledgment').focus();return;}
  if(!storageAvailable){status.textContent=tr('Browser storage is unavailable. Discovery was not started.');return;}
  if(!updateDescription(project.value))return;
  const projectId=current().id, description=project.value, history=discoveryHistory(), b=$('#discover');
  let continuation=null;
  if(clarificationPending&&clarificationPending.projectId===projectId){
    if(description!==clarificationPending.description||JSON.stringify(history)!==JSON.stringify(clarificationPending.history)){status.textContent=tr('The project or history changed. Start a new discovery instead of continuing this one.');clarificationPending=null;render();return;}
    const answer=$('#clarification-answer')?.value?.trim();if(!answer||answer.length>2000){status.textContent=tr('Enter a clarification of up to 2,000 characters.');return;}
    continuation={discovery_id:clarificationPending.discoveryId,clarification:answer};clarificationPending=null;
  }
  busy=true;b.disabled=true;b.textContent=tr('Discovering opportunities…');$('#discovery-activity').hidden=false;project.disabled=true;$('#project-file').disabled=true;$('#read-github').disabled=true;if($('#language-select'))$('#language-select').disabled=true;refreshProjects();status.textContent=tr('Discovery is in progress…');
  try{
    const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),155000);let response;
    try{response=await fetch('/api/discover',{method:'POST',headers:{'Content-Type':'application/json','X-Nextwise-Access':$('#access-code').value},body:JSON.stringify({project:description,history,language:window.NEXTWISE_LANGUAGE||'en',processing_acknowledged:true,idempotency_key:crypto.randomUUID(),...(continuation||{})}),signal:controller.signal});}finally{clearTimeout(timer);}
    const result=await response.json();if(!response.ok)throw new Error((result.reason==='search_query_blocked'?tr('Discovery stopped before search. Review the project for sensitive information; the planning call may have used your allowance.'):tr(result.message||'Discovery did not complete.'))+(result.request_id?tr(' Reference: ')+result.request_id:''));
    if(!result||typeof result.understanding!=='string'||!Array.isArray(result.clarifications)||!Array.isArray(result.recommendations)||result.recommendations.length>3)throw Error(tr('Discovery returned an invalid result.'));
    if(!result.clarifications.length&&!utcTime(result.completed_at))throw Error(tr('Discovery returned an invalid completion time.'));
    const items=result.recommendations.map(item=>cleanItem({...item,discovery_id:result.discovery_id}));if(items.some(x=>!x))throw Error(tr('Discovery returned an invalid opportunity.'));
    if(result.clarifications.length&&typeof result.discovery_id==='string')clarificationPending={projectId,discoveryId:result.discovery_id,description,history};
    if(!commit(s=>{const p=s.projects.find(x=>x.id===projectId);if(!p)throw Error('Missing project');
      const additions=items.filter(x=>!p.records.some(r=>r.id===x.source_url));
      while(p.records.length+additions.length>MAX_RECORDS){const index=p.records.findIndex(r=>r.decision==='seen'&&!r.remembered&&!r.notes&&!items.some(item=>item.source_url===r.id));if(index<0)throw Error('Workspace limit');p.records.splice(index,1);}
      if(!result.clarifications.length)for(const item of items){let r=p.records.find(x=>x.id===item.source_url);if(!r){r=cleanRecord({id:item.source_url,item,innovation:item.innovation,decision:'seen',discoveredAt:result.completed_at});p.records.push(r);}else{r.item=item;r.innovation=item.innovation.slice(0,300);r.rediscoveredAt=result.completed_at;}}
      p.clarifications=result.clarifications.filter(x=>typeof x==='string').slice(0,2).map(x=>x.slice(0,300));
      if(!p.clarifications.length){p.understanding=result.understanding.slice(0,3000);p.latest=items.map(x=>x.source_url);p.latestDiscoveryAt=result.completed_at;p.latestDiscoveryId=validId(result.discovery_id)?result.discovery_id:'';}p.updatedAt=stamp();}))return;
    render();status.textContent=result.notice|| (result.clarifications.length?tr('More context is needed.'):items.length?tr('Potential opportunities are ready to review.'):tr('No supported opportunities found.'));
  }catch(error){status.textContent=(['TypeError','SyntaxError','AbortError'].includes(error.name)?tr('Discovery failed.'):(error.message||tr('Discovery failed.')))+tr(' Previous successful discovery results remain visible.');}
  finally{busy=false;b.disabled=false;b.textContent=tr('Discover AI opportunities');$('#discovery-activity').hidden=true;project.disabled=false;$('#project-file').disabled=false;$('#read-github').disabled=false;if($('#language-select'))$('#language-select').disabled=false;refreshProjects();}
};
project.value=current().description;render();

// Ambient sculpture: no project data, requests, or application-state dependencies.
(() => {
  const canvas = document.querySelector('#intelligence-field');
  if (!canvas || typeof canvas.getContext !== 'function') return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  canvas.parentElement.classList.add('field-ready');
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let width = 0, height = 0, frame = 0, previous = 0, time = 0, visible = true;
  let seed = 74193;
  const random = () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; };
  // A folded, open membrane, rather than nodes joined by proximity or orbital paths.
  const threads = Array.from({length:76}, (_, i) => ({v:i / 75, phase:random()*6.28, weight:.35+random()*.5}));
  const motes = Array.from({length:29}, () => ({x:random(),y:random(),phase:random()*6.28,speed:.025+random()*.035}));
  const bridges = Array.from({length:3}, (_, i) => ({from:.12+random()*.25,to:.61+random()*.28,birth:-i*8,life:15+random()*12}));
  function point(u, v, t) {
    u = .035 + .93*u + .035*Math.sin(v*7.1+1.2)*(1-2*u);
    const envelope = .18+.82*Math.pow(Math.sin(Math.PI*u),.5);
    const fold = Math.sin(v*5.8+u*3.4+t*.075);
    const wave = Math.sin(u*8.2-v*3.7-t*.16)*Math.sin(Math.PI*u);
    return [width*(.06+.87*u+.045*Math.sin(v*6.1+t*.047)*Math.sin(Math.PI*u)),
      height*(.51+(v-.5)*(.16+.65*Math.pow(Math.abs(u-.49)*2, .7))*envelope+
        .21*Math.sin(u*6.3+v*2.7+t*.06)*Math.sin(Math.PI*u)+.06*fold+.025*wave)];
  }
  function draw(t) {
    ctx.clearRect(0,0,width,height);
    const core = [width*.485,height*.515];
    const aura = ctx.createRadialGradient(...core,0,...core,width*.4);
    aura.addColorStop(0,'rgba(224,207,157,.105)'); aura.addColorStop(.3,'rgba(126,172,135,.055)'); aura.addColorStop(1,'rgba(126,172,135,0)');
    ctx.fillStyle=aura;ctx.fillRect(0,0,width,height);
    threads.forEach(({v,phase,weight}, i) => {
      const selected = Math.pow(Math.max(0, Math.sin(t*.17+phase)),18);
      ctx.beginPath();
      for(let j=0;j<=42;j++) {
        const u=j/42, p=point(u,v,t);
        if(j===0)ctx.moveTo(...p);else ctx.lineTo(...p);
      }
      ctx.strokeStyle=i%4===0 ? `rgba(140,186,156,${.09+selected*.13})` : `rgba(222,202,158,${.10+selected*.25})`;
      ctx.lineWidth=weight;ctx.stroke();
    });
    // Rare cross-fold connections grow, persist and dissolve at independent intervals.
    bridges.forEach(b => {
      if(t-b.birth>b.life){b.birth=t;b.life=17+random()*18;b.from=.08+random()*.35;b.to=.6+random()*.3;}
      const age=Math.max(0,(t-b.birth)/b.life), light=Math.pow(Math.sin(Math.PI*Math.min(1,age)),3);
      const a=point(b.from,.15,t), z=point(b.to,.85,t);
      ctx.beginPath();ctx.moveTo(...a);ctx.bezierCurveTo(width*.36,height*.04,width*.66,height*.94,...z);
      ctx.strokeStyle=`rgba(232,214,175,${light*.34})`;ctx.lineWidth=.65;ctx.stroke();
    });
    // A second veil interrupts the main fold, creating depth and asymmetric tension.
    for(let i=0;i<16;i++) {
      const v=i/15;ctx.beginPath();
      ctx.moveTo(width*(.16+v*.16),height*(.20+v*.11));
      ctx.bezierCurveTo(width*(.75-v*.2),height*(.06+v*.18),width*(.19+v*.18),height*(.85-v*.19),width*(.86-v*.13),height*(.68+v*.08));
      ctx.strokeStyle=`rgba(200,185,145,${.045+Math.sin(t*.09+v*2)*.018})`;ctx.lineWidth=.45;ctx.stroke();
    }
    motes.forEach(m => {
      const x=width*(.07+m.x*.86+.015*Math.sin(t*m.speed+m.phase));
      const y=height*(.12+m.y*.75+.022*Math.sin(t*m.speed*.71+m.phase*2));
      ctx.beginPath();ctx.arc(x,y,.45+.45*m.x,0,Math.PI*2);
      ctx.fillStyle=`rgba(231,215,176,${.18+.32*(.5+.5*Math.sin(t*.11+m.phase))})`;ctx.fill();
    });
    const glow=ctx.createRadialGradient(...core,0,...core,22);
    glow.addColorStop(0,'rgba(247,232,195,.8)');glow.addColorStop(.12,'rgba(232,210,161,.32)');glow.addColorStop(1,'rgba(232,210,161,0)');
    ctx.fillStyle=glow;ctx.fillRect(core[0]-22,core[1]-22,44,44);
    ctx.save();ctx.translate(...core);ctx.rotate(-.38);ctx.beginPath();ctx.ellipse(0,0,2.3,4.8,0,0,Math.PI*2);ctx.fillStyle='#f3e6c5';ctx.fill();ctx.restore();
  }
  function tick(now) {
    frame=0;
    if(document.hidden || !visible || motion.matches)return;
    if(now-previous>=1000/30){time+=Math.min((now-previous)/1000,.06);previous=now;draw(time);}
    frame=requestAnimationFrame(tick);
  }
  function sync() {
    cancelAnimationFrame(frame);frame=0;previous=performance.now();
    if(motion.matches)draw(0);
    else if(visible && !document.hidden)frame=requestAnimationFrame(tick);
  }
  function resize() {
    const bounds=canvas.getBoundingClientRect(), ratio=Math.min(window.devicePixelRatio||1,1.5);
    width=bounds.width;height=bounds.height;
    canvas.width=Math.round(width*ratio);canvas.height=Math.round(height*ratio);
    ctx.setTransform(ratio,0,0,ratio,0,0);draw(motion.matches?0:time);sync();
  }
  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(entries => {visible=entries[0].isIntersecting;sync();}).observe(canvas);
  document.addEventListener('visibilitychange',sync);
  motion.addEventListener('change',sync);
  resize();
})();
