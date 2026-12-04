'use strict';
const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
const source=fs.readFileSync(process.argv[2],'utf8');
function run(saved,browser){
  const topbar={children:[],append(x){this.children.push(x);}};
  const document={documentElement:{},querySelector:s=>s==='.topbar'?topbar:null,querySelectorAll:()=>[],createElement:()=>({children:[],setAttribute(){},append(x){this.children.push(x);}})};
  const stored={};let reloads=0;
  const localStorage={getItem:()=>saved,setItem:(key,value)=>{stored[key]=value;}};
  const context={window:{},document,localStorage,navigator:{language:browser},location:{reload(){reloads++;}}};
  vm.runInNewContext(source,context);
  return {context,topbar,stored,reloads:()=>reloads};
}
let state=run(null,'fr-FR');
assert.equal(state.context.window.NEXTWISE_LANGUAGE,'fr');
assert.equal(state.context.document.documentElement.lang,'fr');
assert.equal(state.context.window.WhatNextI18n.t('demo'),'Explorer la démo');
assert.equal(state.context.window.WhatNextI18n.ui('Your investigation'),'Votre investigation');
assert.equal(state.context.window.WhatNextI18n.ui('This PDF has too much text. Please use a shorter document or paste an excerpt.'),'Ce PDF contient trop de texte. Utilisez un document plus court ou collez un extrait.');
assert.equal(state.context.window.WhatNextI18n.ui('This PDF took too long to read. Please paste a short excerpt instead.'),'La lecture de ce PDF a pris trop de temps. Collez plutôt un court extrait.');
assert.equal(state.context.window.WhatNextI18n.ui('A source quote is never translated.'),'A source quote is never translated.');
let selector=state.topbar.children[0].children[0];selector.value='en';selector.onchange();
assert.equal(state.stored['nextwise.language'],'en');assert.equal(state.reloads(),1);
state=run('en','fr-FR');assert.equal(state.context.window.NEXTWISE_LANGUAGE,'en');
state=run('unknown','de-DE');assert.equal(state.context.window.NEXTWISE_LANGUAGE,'en');
