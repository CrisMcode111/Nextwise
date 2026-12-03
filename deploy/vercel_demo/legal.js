'use strict';
(() => {
  const select=document.getElementById('legal-language'), status=document.getElementById('legal-status');
  const heading=document.getElementById('legal-heading'), target=document.getElementById('legal-content');
  const labels={en:{language:'Language',heading:'Legal information',unavailable:'Approved legal information is not available yet.',titles:['Privacy policy','Terms of use','Beta notice']},
    fr:{language:'Langue',heading:'Informations légales',unavailable:'Les informations légales approuvées ne sont pas encore disponibles.',titles:['Politique de confidentialité','Conditions d’utilisation','Informations relatives à la bêta']}};
  let content=null;
  let saved=null;try{saved=localStorage.getItem('nextwise.language');}catch(_){}
  select.value=['en','fr'].includes(saved)?saved:((navigator.language||'').toLowerCase().startsWith('fr')?'fr':'en');
  function render(){
    const language=select.value==='fr'?'fr':'en', text=labels[language];
    document.documentElement.lang=language;document.title=text.heading+' | WhatNext Lens';document.querySelector('label[for="legal-language"]').textContent=text.language;heading.textContent=text.heading;target.replaceChildren();
    status.textContent=content?'':text.unavailable;
    if(!content)return;
    ['privacy','terms','beta'].forEach((key,i)=>{
      const section=document.createElement('section'),title=document.createElement('h2'),body=document.createElement('p');
      title.textContent=text.titles[i];body.textContent=content[language][key];body.className='legal-text';
      section.append(title,body);target.append(section);
    });
  }
  select.addEventListener('change',()=>{try{localStorage.setItem('nextwise.language',select.value);}catch(_){}render();});
  render();fetch('/api/legal',{credentials:'omit',cache:'no-store'}).then(r=>r.ok?r.json():null).then(value=>{
    if(value&&value.available&&value.content)content=value.content;render();
  }).catch(()=>{content=null;render();});
})();
