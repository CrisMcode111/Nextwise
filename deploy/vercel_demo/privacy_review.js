'use strict';
(() => {
  const french={};
  Object.assign(french,{'Inspect shared text':'Examiner le texte partagé','Select the exact unique fragment belonging to this request. Preserve other people’s evidence; the review remains pending until a final decision.':'Sélectionnez le fragment exact et unique associé à cette demande. Préservez les preuves des autres personnes ; l’examen reste en attente jusqu’à une décision finale.','Field':'Champ','Exact fragment':'Fragment exact','Reason for change':'Motif de la modification','Redact fragment':'Caviarder le fragment','Erase fragment':'Effacer le fragment','Apply this change to shared text? The review remains pending.':'Appliquer cette modification au texte partagé ? L’examen reste en attente.','Shared text changed. Review it again before the final decision.':'Texte partagé modifié. Examinez-le à nouveau avant la décision finale.','Text could not be changed. Check the fragment and reload the review.':'Impossible de modifier le texte. Vérifiez le fragment et rechargez l’examen.','Observation':'Observation','Hypothesis':'Hypothèse','Resolution':'Résolution','Generalized finding':'Constat généralisé','Affected component':'Composant concerné','Baseline version':'Version de référence','Candidate version':'Version candidate','Evaluation criteria':'Critères d’évaluation','Experiment outcome':'Résultat de l’expérience','Rollback reference':'Référence de retour arrière'});
  Object.assign(french,{'Redacted after review':'Caviardé après examen','Erased after review':'Effacé après examen','Record final review decision':'Enregistrer la décision finale d’examen'});
  Object.assign(french,{'Previous text changes':'Modifications précédentes du texte','Redacted':'Caviardé','Erased':'Effacé'});
  window.NextwisePrivacy={translations:french,mount:({overview,eraseUser,add,tr,status})=>{
      add('h3','Privacy review',overview);
      add('p','Review each referenced case or evolution before recording a justified retention decision. An optional excerpt is disclosed to this account only.',overview);
      const reviewArea=add('div','',overview),reviewLoad=add('button','Load privacy review',overview);reviewLoad.type='button';reviewLoad.className='button quiet';let reviewCursor=null,reviewIdentity=null;
      reviewLoad.onclick=async()=>{reviewLoad.disabled=true;reviewArea.replaceChildren();try{
        if(reviewIdentity!==eraseUser.value){reviewCursor=null;reviewIdentity=eraseUser.value;}
        const response=await fetch('/api/admin/privacy-review',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({user_id:eraseUser.value,after_time:reviewCursor?.after_time||null,after_user:reviewCursor?.after_user||null})});
        if(!response.ok)throw Error();const result=await response.json();if(!Array.isArray(result.items))throw Error();
        for(const entry of result.items){const section=add('section','',reviewArea);const reviewStatuses={pending:'Review pending',retained:'Retained after review',redacted:'Redacted after review',erased:'Erased after review'};add('p',tr(entry.kind==='case'?'Investigation case':'Evolution record')+' '+entry.item_id+' — '+tr(reviewStatuses[entry.status]||'Review pending'),section);
          const inspect=add('button','Inspect shared text',section);inspect.type='button';const textArea=add('div','',section);
          inspect.onclick=async()=>{inspect.disabled=true;textArea.replaceChildren();try{
            if(eraseUser.value!==reviewIdentity)throw Error();
            const response=await fetch('/api/admin/privacy-text',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},
              body:JSON.stringify({user_id:reviewIdentity,kind:entry.kind,id:entry.item_id})});
            if(!response.ok)throw Error();const textResult=await response.json();if(!textResult.fields||!textResult.fingerprint)throw Error();
            add('p','Select the exact unique fragment belonging to this request. Preserve other people’s evidence; the review remains pending until a final decision.',textArea);
            const labels={observation:'Observation',hypothesis:'Hypothesis',resolution:'Resolution',generalized_finding:'Generalized finding',affected_component:'Affected component',baseline_version:'Baseline version',candidate_version:'Candidate version',evaluation_criteria:'Evaluation criteria',experiment_outcome:'Experiment outcome',rollback_reference:'Rollback reference'};
            if(Array.isArray(textResult.actions)&&textResult.actions.length){add('h4','Previous text changes',textArea);for(const action of textResult.actions){
              const history=add('p','',textArea);history.textContent=tr(action.action==='redact'?'Redacted':'Erased')+' — '+tr(labels[action.field]||action.field)+' — '+action.reviewer+' — '+action.created_at+' — '+action.rationale;}}
            const selector=document.createElement('select');for(const [field,value] of Object.entries(textResult.fields))if(typeof value==='string'){
              const block=add('section','',textArea);add('strong',labels[field],block);const raw=document.createElement('pre');raw.textContent=value;block.append(raw);
              const option=add('option',labels[field],selector);option.value=field;}
            add('label','Field',textArea).append(selector);
            const fragment=document.createElement('textarea');fragment.maxLength=500;add('label','Exact fragment',textArea).append(fragment);
            const reason=document.createElement('textarea');reason.maxLength=2000;add('label','Reason for change',textArea).append(reason);
            for(const [action,label] of [['redact','Redact fragment'],['erase','Erase fragment']]){const change=add('button',label,textArea);change.type='button';change.onclick=async()=>{
              if(!window.confirm(tr('Apply this change to shared text? The review remains pending.')))return;change.disabled=true;try{
                if(eraseUser.value!==reviewIdentity)throw Error();
                const applied=await fetch('/api/admin/privacy-apply-text',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},
                  body:JSON.stringify({user_id:reviewIdentity,kind:entry.kind,id:entry.item_id,action,field:selector.value,fragment:fragment.value,rationale:reason.value,fingerprint:textResult.fingerprint})});
                if(!applied.ok)throw Error();textArea.replaceChildren();status.textContent=tr('Shared text changed. Review it again before the final decision.');await reviewLoad.onclick();
              }catch(_){status.textContent=tr('Text could not be changed. Check the fragment and reload the review.');change.disabled=false;}};}
          }catch(_){status.textContent=tr('Privacy review could not be loaded or recorded.');}finally{inspect.disabled=false;}};
          const rationale=document.createElement('textarea');rationale.maxLength=2000;add('label','Retention justification',section).append(rationale);
          const date=document.createElement('input');date.type='date';add('label','Review date',section).append(date);
          const excerpt=document.createElement('textarea');excerpt.maxLength=4000;add('label','Approved excerpt (optional)',section).append(excerpt);
          const decide=add('button','Record final review decision',section);decide.type='button';decide.onclick=async()=>{decide.disabled=true;try{
            if(eraseUser.value!==reviewIdentity)throw Error();
            const saved=await fetch('/api/admin/privacy-decide',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},
              body:JSON.stringify({user_id:reviewIdentity,kind:entry.kind,id:entry.item_id,rationale:rationale.value,review_date:date.value,fingerprint:entry.fingerprint,excerpt:excerpt.value||null})});
            if(!saved.ok)throw Error();await reviewLoad.onclick();
          }catch(_){status.textContent=tr('Privacy review could not be loaded or recorded.');decide.disabled=false;}};
        }
        if(result.next){const next=add('button','Next page',reviewArea);next.type='button';next.onclick=()=>{reviewCursor=result.next;return reviewLoad.onclick();};}
      }catch(_){status.textContent=tr('Privacy review could not be loaded or recorded.');}finally{reviewLoad.disabled=false;}};
  }};
})();
