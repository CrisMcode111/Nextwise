'use strict';
// Only this gate loads the private workspace script. No project content is
// transmitted during sign-in, admission checks, or local migration.
(() => {
  const gate=document.querySelector('#account-gate'), layout=document.querySelector('.assistant-layout');
  const OLD='nextwise.online.workspace.v2', LEGACY='nextwise.online.project.v1', SIGNAL='nextwise.session.change', OWNER='nextwise.session.owner';
  const validId=id=>typeof id==='string' && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id);
  let currentUser=null, loaded=false;
  const say=message=>{gate.replaceChildren();const p=document.createElement('p');p.textContent=message;p.setAttribute('role','status');gate.append(p);};
  const button=(label,fn)=>{const b=document.createElement('button');b.type='button';b.className='button quiet';b.textContent=label;b.onclick=fn;gate.append(b);};
  async function post(url){const response=await fetch(url,{method:'POST',credentials:'same-origin',cache:'no-store'});return {response,data:await response.json()};}
  function signal(){localStorage.setItem(SIGNAL,crypto.randomUUID());}
  function hide(){layout.hidden=true;}
  async function signIn(){
    try {const {response,data}=await post('/api/auth/start');if(!response.ok)throw Error();
      const target=new URL(data.authorization_url);if(target.protocol!=='https:')throw Error();location.assign(target.href);
    }catch(_){say('Sign-in is unavailable. Please try again later.');button('Sign in with Google',signIn);}
  }
  async function signOut(){
    hide();currentUser=null;try{localStorage.removeItem(OWNER);signal();}catch(_){}
    try{const result=await post('/api/auth/logout');if(result.response.ok){location.reload();return;}}catch(_){}
    say('Sign-out could not be confirmed. This workspace remains hidden; please retry.');button('Retry sign out',signOut);
  }
  function startWorkspace(key,legacy){
    window.NEXTWISE_WORKSPACE_KEY=key;window.NEXTWISE_IMPORT_LEGACY=legacy;
    const access=document.querySelector('#access-code'),accessLabel=document.querySelector('label[for="access-code"]');
    if(access)access.hidden=true;if(accessLabel)accessLabel.hidden=true;
    say('Your workspace is stored in this browser profile and is not encrypted or synchronized across devices.');
    button('Sign out',signOut);
    button('Delete this local workspace',()=>{
      if(!window.confirm('Delete this account’s workspace from this browser?'))return;
      hide();try{localStorage.removeItem(key);signal();location.reload();}
      catch(_){say('The local workspace could not be deleted.');}
    });
    if(!loaded){const script=document.createElement('script');script.src='/demo.js';script.defer=true;
      script.onerror=()=>{hide();say('The workspace could not be loaded.');};document.head.append(script);loaded=true;}
    layout.hidden=false;
  }
  function prepare(user){
    currentUser=user;const key=OLD+'.user.'+user;
    try{
      if(localStorage.getItem(OWNER)!==user){localStorage.setItem(OWNER,user);signal();}
      const own=localStorage.getItem(key), old=localStorage.getItem(OLD), legacy=localStorage.getItem(LEGACY);
      if(!own&&(old||legacy)){
        say('Earlier workspace data exists in this browser. Import it into this account only if it belongs to you. The original data will be preserved.');
        button('Import earlier workspace',()=>{try{if(old)localStorage.setItem(key,old);startWorkspace(key,!old&&!!legacy);}catch(_){hide();say('Browser storage is unavailable; the earlier data was left intact.');}});
        button('Start a new workspace',()=>startWorkspace(key,false));
      }else startWorkspace(key,false);
    }catch(_){hide();say('Browser storage is unavailable. Your workspace was not opened.');}
  }
  async function check(){
    hide();say('Checking beta access…');
    try{
      let result=await post('/api/admission');
      if(result.response.status===401){const refresh=await post('/api/auth/refresh');if(refresh.response.ok)result=await post('/api/admission');}
      if(!result.response.ok||!validId(result.data.user_id))throw Error();
      if(result.data.status!=='admitted'){
        say(result.data.status==='waiting'?'You are on the beta waiting list. Sign in again to check for an available place.':'This account does not currently have beta access.');
        button('Check again',check);button('Sign out',signOut);return;
      }
      prepare(result.data.user_id);
    }catch(_){say('Sign in to check beta access.');button('Sign in with Google',signIn);}
  }
  window.addEventListener('storage',event=>{if(event.key===SIGNAL&&currentUser){hide();currentUser=null;say('The session changed in another tab. Reload to continue.');}});
  // A background tab must revalidate before revealing a previously loaded workspace.
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&currentUser)hide();else if(!document.hidden&&currentUser)location.reload();});
  check();
})();
