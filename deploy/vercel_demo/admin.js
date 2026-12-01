'use strict';
(() => {
  const status=document.querySelector('#admin-status'), overview=document.querySelector('#admin-overview'), shutdown=document.querySelector('#admin-shutdown');
  const add=(tag,text,parent)=>{const node=document.createElement(tag);node.textContent=text;parent.append(node);return node;};
  const row=(parent,label,value)=>add('p',label+': '+(value===null||value===undefined?'Not recorded':String(value)),parent);
  async function load(){
    overview.replaceChildren();shutdown.hidden=true;status.textContent='Loading overview…';
    try{
      const response=await fetch('/api/admin/overview',{method:'POST',credentials:'same-origin',cache:'no-store'});
      if(!response.ok)throw Error();const data=await response.json();
      const s=data.settings,u=data.usage;
      if(!s||!u||!data.feedback)throw Error();
      add('h2','Controls and capacity',overview);
      for(const [label,key] of [['Registration enabled','registration_enabled'],['Discovery enabled','discovery_enabled'],
        ['Financial exposure accepted','financial_exposure_accepted'],['Admission capacity','max_admitted'],['Individual daily limit','user_daily'],
        ['Individual monthly limit','user_monthly'],['Global daily limit','global_daily'],['Global monthly limit','global_monthly'],['Quota timezone','quota_timezone']])row(overview,label,s[key]);
      add('h2','Access and usage',overview);
      for(const key of ['admitted','waiting','suspended','revoked'])row(overview,key,data.users?.[key]||0);
      for(const [label,key] of [['Discoveries today','daily'],['Discoveries this month','monthly'],['Active discoveries','active'],
        ['Interrupted discoveries','interrupted'],['Usage uncertain','uncertain'],['Completed discoveries','completed']])row(overview,label,u[key]);
      add('h2','Recorded cost data',overview);
      add('p','Amounts reflect recorded fields only. Missing records are not zero cost; request quotas are not a monetary cap. Already incurred provider charges cannot be cancelled by shutdown.',overview);
      row(overview,'Estimated micro-USD',u.estimated_cost_microusd);row(overview,'Records with an estimate',u.estimated_cost_records);
      row(overview,'Recorded confirmed micro-USD',u.recorded_confirmed_cost_microusd);row(overview,'Records with confirmed cost',u.recorded_confirmed_cost_records);
      add('h2','Optional feedback',overview);
      add('p','Responses are voluntary and do not represent overall user satisfaction.',overview);
      for(const key of ['usefulness','relevance','novelty','feasibility','actionability']){const f=data.feedback[key];if(f)row(overview,key,`${f.responses} responses / ${f.eligible} eligible; ${f.missing} missing`);}
      row(overview,'Cases open or under review',data.open_investigations);shutdown.hidden=false;shutdown.disabled=!s.discovery_enabled;status.textContent='Overview updated.';
    }catch(_){status.textContent='Administration is unavailable. Sign in with the configured owner account and try again.';}
  }
  shutdown.onclick=async()=>{
    if(!window.confirm('Stop new discovery stages? Already incurred charges cannot be cancelled.'))return;
    shutdown.disabled=true;
    try{const response=await fetch('/api/admin/shutdown',{method:'POST',credentials:'same-origin',cache:'no-store'});if(!response.ok)throw Error();await load();}
    catch(_){status.textContent='Shutdown could not be confirmed. Refresh and retry.';shutdown.disabled=false;}
  };
  document.querySelector('#admin-refresh').onclick=load;load();
})();
