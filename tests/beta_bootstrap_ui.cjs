const fs=require('fs'),vm=require('vm'),crypto=require('crypto');
const code=fs.readFileSync(process.argv[2],'utf8');
const OLD='nextwise.online.workspace.v2', SIGNAL='nextwise.session.change';
class Element {
  constructor(){this.children=[];this.hidden=false;this.textContent='';}
  append(e){this.children.push(e);} replaceChildren(){this.children=[];} setAttribute(){}
}
async function setup({user,status='admitted',data={},storageFails=false,logoutOk=true}){
  const gate=new Element(),layout=new Element(),head=new Element(),events={},docEvents={};layout.hidden=true;
  const reads=[],writes=[],store={...data},loaded=[],calls=[];
  head.append=e=>{loaded.push(e.src);};
  const localStorage={getItem:k=>{reads.push(k);if(storageFails)throw Error();return store[k]||null;},
    setItem:(k,v)=>{writes.push(k);if(storageFails)throw Error();store[k]=v;},removeItem:k=>{delete store[k];}};
  const window={addEventListener:(k,fn)=>events[k]=fn,confirm:()=>true};
  const document={hidden:false,head,addEventListener:(k,fn)=>docEvents[k]=fn,createElement:()=>new Element(),
    querySelector:s=>s==='#account-gate'?gate:s==='.assistant-layout'?layout:null};
  const location={reload:()=>{},assign:()=>{}};
  const fetch=async url=>{calls.push(url);return url==='/api/admission'?{ok:!!user,status:user?200:401,json:async()=>({user_id:user,status})}:
    url==='/api/auth/logout'?{ok:logoutOk,status:logoutOk?200:503,json:async()=>({})}:
    {ok:false,status:503,json:async()=>({})};};
  vm.runInNewContext(code,{document,window,location,localStorage,fetch,crypto,URL});
  await new Promise(resolve=>setImmediate(resolve));await new Promise(resolve=>setImmediate(resolve));
  return {gate,layout,store,reads,writes,loaded,window,events,docEvents,document,calls};
}
function button(gate,label){return gate.children.find(x=>x.textContent===label);}
(async()=>{
  const a='11111111-1111-4111-8111-111111111111',b='22222222-2222-4222-8222-222222222222';
  const unauth=await setup({user:null,data:{[OLD]:'private'}});
  if(!unauth.layout.hidden||unauth.reads.includes(OLD)||unauth.loaded.length)throw Error('unauthenticated workspace exposure');
  const count=unauth.calls.length;button(unauth.gate,'Explore demo').onclick();
  const demoCard=unauth.gate.children.find(x=>x.className==='card recommendation');
  for(const name of ['Remember','Explore','Dismiss','Undo dismissal'])button(demoCard,name).onclick();
  if(unauth.calls.length!==count||!unauth.layout.hidden||unauth.loaded.length)throw Error('demo accessed workspace or network');
  const waiting=await setup({user:a,status:'waiting',data:{[OLD]:'private'}});
  if(!waiting.layout.hidden||waiting.reads.includes(OLD))throw Error('waiting workspace exposure');
  const first=await setup({user:a,data:{[OLD]:'legacy-private'}});
  if(!first.layout.hidden||first.store[OLD+'.user.'+a])throw Error('legacy data imported without choice');
  button(first.gate,'Start a new workspace').onclick();
  if(first.layout.hidden||first.window.NEXTWISE_WORKSPACE_KEY!==OLD+'.user.'+a||first.window.NEXTWISE_IMPORT_LEGACY)throw Error('new workspace isolation');
  first.events.storage({key:SIGNAL});if(!first.layout.hidden)throw Error('account switch left workspace visible');
  const second=await setup({user:b,data:{[OLD+'.user.'+a]:'account-a'}});
  if(second.window.NEXTWISE_WORKSPACE_KEY!==OLD+'.user.'+b||second.reads.includes(OLD+'.user.'+a))throw Error('cross-account read');
  const same=await setup({user:a,data:{'nextwise.session.owner':a}});
  if(same.writes.includes(SIGNAL))throw Error('same-account startup would trigger cross-tab reloads');
  const failure=await setup({user:a,storageFails:true});if(!failure.layout.hidden||failure.loaded.length)throw Error('storage failure opened workspace');
  const logout=await setup({user:a,logoutOk:false});await button(logout.gate,'Sign out').onclick();
  if(!logout.layout.hidden)throw Error('failed logout left workspace visible');
  const imported=await setup({user:a,data:{[OLD]:'legacy-private'}});button(imported.gate,'Import earlier workspace').onclick();
  if(imported.store[OLD+'.user.'+a]!=='legacy-private'||imported.store[OLD]!=='legacy-private')throw Error('explicit import failed');
  console.log('PASS: account gate isolates workspaces and preserves legacy records');
})().catch(error=>{console.error(error);process.exitCode=1;});
