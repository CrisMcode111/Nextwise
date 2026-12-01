'use strict';
(() => {
  const status=document.querySelector('#admin-status'), overview=document.querySelector('#admin-overview'), shutdown=document.querySelector('#admin-shutdown');
  const fr=window.NEXTWISE_LANGUAGE==='fr';
  const french={'Beta administration':'Administration de la bêta','Return to application':'Retour à l’application',
    'This overview is available only to the configured owner after sign-in.':'Cet aperçu est réservé au propriétaire configuré après connexion.',
    'Refresh':'Actualiser','Stop new discovery stages':'Arrêter les nouvelles étapes de recherche','Loading overview…':'Chargement de l’aperçu…',
    'Overview updated.':'Aperçu actualisé.','Administration is unavailable. Sign in with the configured owner account and try again.':'Administration indisponible. Connectez-vous avec le compte propriétaire configuré et réessayez.',
    'Shutdown could not be confirmed. Refresh and retry.':'L’arrêt n’a pas pu être confirmé. Actualisez et réessayez.',
    'Stop new discovery stages? Already incurred charges cannot be cancelled.':'Arrêter les nouvelles étapes de recherche ? Les frais déjà engagés ne peuvent pas être annulés.',
    'Controls and capacity':'Contrôles et capacité','Registration enabled':'Inscriptions ouvertes','Discovery enabled':'Recherche activée',
    'Financial exposure accepted':'Exposition financière acceptée','Admission capacity':'Capacité d’admission',
    'Individual daily limit':'Limite individuelle quotidienne','Individual monthly limit':'Limite individuelle mensuelle',
    'Global daily limit':'Limite globale quotidienne','Global monthly limit':'Limite globale mensuelle','Quota timezone':'Fuseau horaire des quotas',
    'Access and usage':'Accès et utilisation','admitted':'admis','waiting':'en attente','suspended':'suspendus','revoked':'révoqués',
    'Discoveries today':'Recherches aujourd’hui','Discoveries this month':'Recherches ce mois','Active discoveries':'Recherches actives',
    'Interrupted discoveries':'Recherches interrompues','Usage uncertain':'Utilisation incertaine','Completed discoveries':'Recherches terminées',
    'Recorded cost data':'Données de coût enregistrées','Estimated micro-USD':'Micro-USD estimés','Records with an estimate':'Enregistrements avec estimation',
    'Recorded confirmed micro-USD':'Micro-USD confirmés enregistrés','Records with confirmed cost':'Enregistrements avec coût confirmé',
    'Amounts reflect recorded fields only. Missing records are not zero cost; request quotas are not a monetary cap. Already incurred provider charges cannot be cancelled by shutdown.':'Les montants reflètent uniquement les champs enregistrés. Une donnée absente ne signifie pas un coût nul ; les quotas de requêtes ne sont pas un plafond financier. L’arrêt ne peut pas annuler les frais déjà engagés.',
    'Provider-reported model tokens':'Jetons du modèle déclarés par le fournisseur',
    'Reported tokens are not confirmed billing. Calls without recorded responses or token fields remain unknown.':'Les jetons déclarés ne sont pas une facture confirmée. Les appels sans réponse ou sans champs de jetons enregistrés restent inconnus.',
    'Authorized model calls':'Appels au modèle autorisés','Responses recorded':'Réponses enregistrées','Reported input tokens':'Jetons d’entrée déclarés',
    'Reported output tokens':'Jetons de sortie déclarés','Reported cached input tokens':'Jetons d’entrée en cache déclarés',
    'Responses missing input tokens':'Réponses sans jetons d’entrée','Responses missing output tokens':'Réponses sans jetons de sortie',
    'Responses missing cached tokens':'Réponses sans jetons en cache','Optional feedback':'Avis facultatifs',
    'Responses are voluntary and do not represent overall user satisfaction.':'Les réponses sont facultatives et ne représentent pas la satisfaction globale.',
    'usefulness':'utilité','relevance':'pertinence','novelty':'nouveauté','feasibility':'faisabilité','actionability':'possibilité d’agir',
    'Cases open or under review':'Dossiers ouverts ou en cours d’examen','Not recorded':'Non enregistré','true':'oui','false':'non',
    'Update limits':'Modifier les limites','Save limits':'Enregistrer les limites',
    'Limits must be whole numbers within the indicated ranges.':'Les limites doivent être des nombres entiers dans les plages indiquées.',
    'Limits could not be saved. Refresh and retry.':'Les limites n’ont pas pu être enregistrées. Actualisez et réessayez.',
    'Reducing capacity does not automatically remove admitted users.':'Réduire la capacité ne retire pas automatiquement les utilisateurs admis.',
    'User access':'Accès des utilisateurs','Load users':'Charger les utilisateurs','Showing up to 200 users, oldest queue entries first.':'Affichage de 200 utilisateurs au maximum, par ordre d’arrivée.',
    'Suspend':'Suspendre','Revoke':'Révoquer','Return to queue':'Remettre en attente',
    'Restored users return to the queue; admission still follows capacity and queue order.':'Les utilisateurs rétablis retournent en attente ; l’admission respecte toujours la capacité et l’ordre de la file.',
    'Users could not be loaded.':'Impossible de charger les utilisateurs.','User state could not be changed. Refresh and retry.':'L’état de l’utilisateur n’a pas pu être modifié. Actualisez et réessayez.'};
  const tr=text=>fr?(french[text]||text):text;
  for(const [selector,text] of [['#admin-title','Beta administration'],['#admin-return','Return to application'],
    ['#admin-description','This overview is available only to the configured owner after sign-in.'],['#admin-refresh','Refresh'],
    ['#admin-shutdown','Stop new discovery stages']]){const n=document.querySelector(selector);if(n)n.textContent=tr(text);}
  const add=(tag,text,parent)=>{const node=document.createElement(tag);node.textContent=tr(text);parent.append(node);return node;};
  const row=(parent,label,value)=>add('p',tr(label)+': '+tr(value===null||value===undefined?'Not recorded':String(value)),parent);
  async function load(){
    overview.replaceChildren();shutdown.hidden=true;status.textContent=tr('Loading overview…');
    try{
      const response=await fetch('/api/admin/overview',{method:'POST',credentials:'same-origin',cache:'no-store'});
      if(!response.ok)throw Error();const data=await response.json();
      const s=data.settings,u=data.usage;
      if(!s||!u||!data.feedback)throw Error();
      add('h2','Controls and capacity',overview);
      for(const [label,key] of [['Registration enabled','registration_enabled'],['Discovery enabled','discovery_enabled'],
        ['Financial exposure accepted','financial_exposure_accepted'],['Admission capacity','max_admitted'],['Individual daily limit','user_daily'],
        ['Individual monthly limit','user_monthly'],['Global daily limit','global_daily'],['Global monthly limit','global_monthly'],['Quota timezone','quota_timezone']])row(overview,label,s[key]);
      add('h3','Update limits',overview);
      add('p','Reducing capacity does not automatically remove admitted users.',overview);
      const inputs={};
      for(const [label,key,max] of [['Admission capacity','max_admitted',10000],['Individual daily limit','user_daily',10000],
        ['Individual monthly limit','user_monthly',10000],['Global daily limit','global_daily',100000],['Global monthly limit','global_monthly',100000]]){
        const container=add('label',tr(label)+' (0–'+max+')',overview), input=document.createElement('input');
        input.type='number';input.min='0';input.max=String(max);input.step='1';input.value=String(s[key]);container.append(input);inputs[key]=input;
      }
      const save=add('button','Save limits',overview);save.type='button';save.className='button quiet';
      save.onclick=async()=>{
        const values={version:s.version};for(const [key,input] of Object.entries(inputs)){
          const value=input.valueAsNumber;if(!Number.isInteger(value)||value<0||value>Number(input.max)){status.textContent=tr('Limits must be whole numbers within the indicated ranges.');return;}values[key]=value;
        }
        save.disabled=true;
        try{const response=await fetch('/api/admin/limits',{method:'POST',credentials:'same-origin',cache:'no-store',
          headers:{'Content-Type':'application/json'},body:JSON.stringify(values)});if(!response.ok)throw Error();await load();}
        catch(_){status.textContent=tr('Limits could not be saved. Refresh and retry.');save.disabled=false;}
      };
      add('h2','Access and usage',overview);
      for(const key of ['admitted','waiting','suspended','revoked'])row(overview,key,data.users?.[key]||0);
      add('h3','User access',overview);add('p','Restored users return to the queue; admission still follows capacity and queue order.',overview);
      const users=add('div','',overview),showUsers=add('button','Load users',overview);showUsers.type='button';showUsers.className='button quiet';
      showUsers.onclick=async()=>{
        users.replaceChildren();showUsers.disabled=true;
        try{
          const response=await fetch('/api/admin/users',{method:'POST',credentials:'same-origin',cache:'no-store'});if(!response.ok)throw Error();
          const data=await response.json();if(!Array.isArray(data.users))throw Error();
          add('p','Showing up to 200 users, oldest queue entries first.',users);
          for(const user of data.users){
            const line=add('div','',users);row(line,user.user_id,tr(user.status));
            for(const [state,label] of [['suspended','Suspend'],['revoked','Revoke'],['waiting','Return to queue']]){
              if(state===user.status || (state==='waiting'&&!['suspended','revoked'].includes(user.status)))continue;
              const action=add('button',label,line);action.type='button';action.className='button quiet';
              action.onclick=async()=>{action.disabled=true;try{
                const result=await fetch('/api/admin/user-state',{method:'POST',credentials:'same-origin',cache:'no-store',
                  headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:user.user_id,expected:user.status,state})});
                if(!result.ok)throw Error();await load();
              }catch(_){status.textContent=tr('User state could not be changed. Refresh and retry.');action.disabled=false;}};
            }
          }
        }catch(_){status.textContent=tr('Users could not be loaded.');}finally{showUsers.disabled=false;}
      };
      for(const [label,key] of [['Discoveries today','daily'],['Discoveries this month','monthly'],['Active discoveries','active'],
        ['Interrupted discoveries','interrupted'],['Usage uncertain','uncertain'],['Completed discoveries','completed']])row(overview,label,u[key]);
      add('h2','Recorded cost data',overview);
      add('p','Amounts reflect recorded fields only. Missing records are not zero cost; request quotas are not a monetary cap. Already incurred provider charges cannot be cancelled by shutdown.',overview);
      row(overview,'Estimated micro-USD',u.estimated_cost_microusd);row(overview,'Records with an estimate',u.estimated_cost_records);
      row(overview,'Recorded confirmed micro-USD',u.recorded_confirmed_cost_microusd);row(overview,'Records with confirmed cost',u.recorded_confirmed_cost_records);
      if(data.model_usage){const m=data.model_usage;add('h2','Provider-reported model tokens',overview);
        add('p','Reported tokens are not confirmed billing. Calls without recorded responses or token fields remain unknown.',overview);
        for(const [label,key] of [['Authorized model calls','authorized_model_calls'],['Responses recorded','responses_recorded'],
          ['Reported input tokens','input_tokens_reported'],['Reported output tokens','output_tokens_reported'],
          ['Reported cached input tokens','cached_input_tokens_reported'],['Responses missing input tokens','missing_input_reports'],
          ['Responses missing output tokens','missing_output_reports'],['Responses missing cached tokens','missing_cached_reports']])row(overview,label,m[key]);}
      add('h2','Optional feedback',overview);
      add('p','Responses are voluntary and do not represent overall user satisfaction.',overview);
      for(const key of ['usefulness','relevance','novelty','feasibility','actionability']){const f=data.feedback[key];if(f)row(overview,key,fr?`${f.responses} réponses / ${f.eligible} admissibles ; ${f.missing} manquantes`:`${f.responses} responses / ${f.eligible} eligible; ${f.missing} missing`);}
      row(overview,'Cases open or under review',data.open_investigations);shutdown.hidden=false;shutdown.disabled=!s.discovery_enabled;status.textContent=tr('Overview updated.');
    }catch(_){status.textContent=tr('Administration is unavailable. Sign in with the configured owner account and try again.');}
  }
  shutdown.onclick=async()=>{
    if(!window.confirm(tr('Stop new discovery stages? Already incurred charges cannot be cancelled.')))return;
    shutdown.disabled=true;
    try{const response=await fetch('/api/admin/shutdown',{method:'POST',credentials:'same-origin',cache:'no-store'});if(!response.ok)throw Error();await load();}
    catch(_){status.textContent=tr('Shutdown could not be confirmed. Refresh and retry.');shutdown.disabled=false;}
  };
  document.querySelector('#admin-refresh').onclick=load;load();
})();
