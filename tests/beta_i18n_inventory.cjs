'use strict';
// Inventory fixed interface copy. User-generated text is deliberately excluded.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const root=process.argv[2];
const read=name=>fs.readFileSync(`${root}/deploy/vercel_demo/${name}`,'utf8');
const context={window:{},document:{documentElement:{},querySelector:()=>null},localStorage:{getItem:()=>null},navigator:{language:'fr'}};
const translations=read('translations.js').replace('  window.WhatNextI18n={',
  '  window.__inventory={resources,workspaceFr}; return;\n  window.WhatNextI18n={');
vm.runInNewContext(translations,context);
const {resources,workspaceFr}=context.window.__inventory;
const literal="'((?:\\\\.|[^'\\\\])*)'";
function collect(source,pattern){
  return [...source.matchAll(new RegExp(pattern,'g'))].map(match=>vm.runInNewContext("'"+match[1]+"'"));
}
const keys=new Set(collect(read('bootstrap.js'),String.raw`\bt\(`+literal));
for(const key of keys)for(const lang of ['en','fr'])
  assert(Object.hasOwn(resources[lang],key)&&resources[lang][key],`${lang} bootstrap key: ${key}`);
const workspace=new Set(collect(read('online.js'),String.raw`\btr\(`+literal));
for(const message of workspace)
  assert(Object.hasOwn(workspaceFr,message),`workspace translation: ${message}`);
const project=read('project.js').split('async function readPdfText')[1];
const fileErrors=new Set(collect(project,String.raw`new Error\(`+literal));
for(const message of fileErrors)
  assert(Object.hasOwn(workspaceFr,message),`file error translation: ${message}`);
const adminContext={window:{NEXTWISE_LANGUAGE:'fr'},document:{querySelector:()=>null}};
vm.runInNewContext(read('privacy_review.js'),adminContext);
const admin=read('admin.js').replace('  const tr=text=>',
  '  window.__inventory={french,auditActions}; return;\n  const tr=text=>');
vm.runInNewContext(admin,adminContext);
const {french,auditActions}=adminContext.window.__inventory;
const adminMessages=new Set([
  ...collect(read('admin.js'),String.raw`\btr\(`+literal),
  ...collect(read('admin.js'),String.raw`\b(?:add|row)\([^,]+,\s*`+literal),
  ...collect(read('privacy_review.js'),String.raw`\btr\(`+literal),
  ...collect(read('privacy_review.js'),String.raw`\b(?:add|row)\([^,]+,\s*`+literal),
]);
// Labels passed through loops are not literal arguments to row()/add().
const tupleLists=[...read('admin.js').matchAll(/for\(const \[label,key(?:,max)?\] of (\[(?:\[[^\]]+\],?|\s)+\])\)/g)];
for(const list of tupleLists)
  for(const label of collect(list[1],String.raw`\[`+literal+String.raw`\s*,`)) adminMessages.add(label);
assert(tupleLists.length>=8,'administration tuple-label inventory unexpectedly incomplete');
for(const message of adminMessages)
  if(message)assert(Object.hasOwn(french,message),`admin translation: ${message}`);
for(const [code,labels] of Object.entries(auditActions))
  assert(labels.length===2&&labels.every(Boolean),`audit labels: ${code}`);
assert(keys.size>20&&workspace.size>50&&adminMessages.size>50&&fileErrors.size>5);
console.log(`PASS: ${keys.size} bootstrap keys, ${workspace.size} workspace strings, ${fileErrors.size} file errors, ${adminMessages.size} admin strings, ${Object.keys(auditActions).length} audit actions`);
