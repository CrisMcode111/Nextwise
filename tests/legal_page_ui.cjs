const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync(process.argv[2],'utf8');
class Element {
  constructor(){this.textContent='';this.value='';this.children=[];this.handlers={};}
  append(...items){this.children.push(...items);}
  replaceChildren(...items){this.children=items;}
  addEventListener(name,fn){this.handlers[name]=fn;}
}
const ids={};for(const id of ['legal-language','legal-status','legal-heading','legal-content'])ids[id]=new Element();
const legal={en:{privacy:'English <img onerror=alert(1)>',terms:'Terms',beta:'Beta'},fr:{privacy:'Confidentialité',terms:'Conditions',beta:'Bêta'}};
const local={};const label=new Element();const document={documentElement:{},getElementById:id=>ids[id],querySelector:()=>label,createElement:()=>new Element()};
const context={document,navigator:{language:'en'},localStorage:{getItem:k=>local[k],setItem:(k,v)=>{local[k]=v;}},
  fetch:()=>Promise.resolve({ok:true,json:()=>Promise.resolve({available:true,content:legal})})};
vm.runInNewContext(code,context);
setImmediate(()=>{
  assert.equal(document.documentElement.lang,'en');assert.equal(ids['legal-content'].children.length,3);
  assert.equal(label.textContent,'Language');
  assert.equal(ids['legal-content'].children[0].children[1].textContent,legal.en.privacy);
  assert.equal(ids['legal-content'].children[0].children[1].children.length,0);
  ids['legal-language'].value='fr';ids['legal-language'].handlers.change();
  assert.equal(document.documentElement.lang,'fr');assert.equal(local['nextwise.language'],'fr');
  assert.equal(label.textContent,'Langue');
  assert.equal(ids['legal-content'].children[0].children[1].textContent,legal.fr.privacy);
});
