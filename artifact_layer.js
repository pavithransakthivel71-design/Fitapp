/* ---------- storage & AI (Claude artifact edition, injected by build_artifact.py) ---------- */
const SKD=JSON.parse(document.getElementById('skillData').textContent);
SK=SKD.list;
const LS='ironfuel-state',HAS_CLAUDE=!!window.claude?.use;
let DB=null,BASE='',store='local',savedDocs={},mine={},wroteAt={},chain=Promise.resolve(),sampleFn,loaded=false;
const within=(p,ms)=>Promise.race([p,new Promise(r=>setTimeout(()=>r(null),ms))]);
function storeNote(){
 if(store==='db')return '';
 return `<div class="note err"><span>${HAS_CLAUDE?"<b>Your saved data didn't load.</b> Changes are kept in this browser only. Reload to try again.":'<b>Open this page in Claude</b> to save to your account and use AI. For now changes stay in this browser.'}</span></div>`;
}
/* Each top-level section and each day is its own document, so the phone and the PC
   editing different things never overwrite each other. */
const emptyDay=d=>!d.meals?.length&&!d.water&&!d.workouts?.length&&!d.cardio?.length&&d.sleep==null&&d.steps==null;
/* A day only opened on screen is not saved, so it can't hide a day another device filled in. */
function docsOf(s){const o={};for(const k in s){if(k==='days')continue;if(s[k]!==undefined)o['k-'+k]=s[k]}for(const d in s.days||{}){const k='d-'+d;if(!(k in savedDocs)&&emptyDay(s.days[d]))continue;o[k]=s.days[d]}return o}
/* Both devices changed the same day: keep both sides' meals, workouts and cardio. */
function mergeList(l=[],r=[],b=[]){const L=new Set(l.map(x=>x.id)),B=new Set(b.map(x=>x.id));return [...l,...r.filter(x=>!L.has(x.id)&&!B.has(x.id))]}
function mergeDay(l,r,b){const o={...r,...l};for(const f of ['meals','workouts','cardio'])o[f]=mergeList(l[f],r[f],b?.[f]);for(const f of ['water','sleep','steps'])o[f]=b?(JSON.stringify(l[f])!==JSON.stringify(b[f])?l[f]:r[f]):(l[f]||r[f]||l[f]);return o}
function putDoc(k,v){if(k.startsWith('d-'))(S.days??={})[k.slice(2)]=v;else if(k.startsWith('k-'))S[k.slice(2)]=v}
function dropDoc(k){if(k.startsWith('d-'))delete S.days?.[k.slice(2)];else if(k.startsWith('k-'))delete S[k.slice(2)]}
function trimState(){
 if(S.chat?.length>40)S.chat=S.chat.slice(-40);
 const cut=shift(dkey(),-400);for(const k in S.habits?.done||{})if(k<cut)delete S.habits.done[k];
 if(S.weights?.length>400)S.weights=S.weights.slice(-400);
}
function readSnap(sn){const m={};for(const d of sn.docs){const k=d.id??d.ref?.id,j=d.data()?.json;if(k&&typeof j==='string')m[k]=j}return m}
/* Changes saved by another device arrive here while the page is open. */
function applyRemote(sn){
 if(!loaded||sn.metadata?.fromCache||sn.metadata?.hasPendingWrites)return;
 const R=readSnap(sn),local=docsOf(S);let changed=false,merged=false;
 for(const k in R){
  if(k==='core'||R[k]===savedDocs[k]||mine[k]?.includes(R[k]))continue;
  let rv;try{rv=JSON.parse(R[k])}catch{continue}
  const lj=local[k]===undefined?undefined:JSON.stringify(local[k]);
  if(lj===undefined||lj===savedDocs[k]){putDoc(k,rv);savedDocs[k]=R[k];changed=true;continue}
  if(k.startsWith('d-')){let b=null;try{b=savedDocs[k]?JSON.parse(savedDocs[k]):null}catch{}putDoc(k,mergeDay(local[k],rv,b));savedDocs[k]=R[k];changed=merged=true}
  /* any other section edited on both devices at once: this device's unsaved edit wins and is written next */
 }
 for(const k in savedDocs)if(!(k in R)&&Date.now()-(wroteAt[k]||0)>15000){dropDoc(k);delete savedDocs[k];changed=true}
 if(changed){normalise();softRender();if(merged)save()}
}
async function openDb(){
 if(!HAS_CLAUDE)return null;
 const [db,user]=await within(Promise.all([claude.use('db'),claude.use('user')]),20000)||[];
 if(!db||!user)return null;
 const id=await user.id();if(!id)return null;
 const base='data/users/'+id;
 const snap=await new Promise((res,rej)=>{
  let first=true;
  const t=setTimeout(()=>{if(first){first=false;rej(new Error('timeout'))}},12000);
  db.collection(base).onSnapshot(sn=>{
   if(first){if(sn.metadata?.fromCache&&!sn.docs.length)return;first=false;clearTimeout(t);res(sn);return}
   applyRemote(sn);
  },e=>{if(first){first=false;clearTimeout(t);rej(e)}});
 });
 return {db,base,snap};
}
async function load(){
 let got=null;
 try{got=await openDb()}catch{got=null}
 if(got){
  DB=got.db;BASE=got.base;store='db';const R=readSnap(got.snap);S={days:{}};
  if(R.core){try{const c=JSON.parse(R.core);delete c.days;Object.assign(S,c)}catch{}savedDocs.core=R.core} /* first edition kept one big document */
  for(const k in R){if(k==='core')continue;try{putDoc(k,JSON.parse(R[k]));savedDocs[k]=R[k]}catch{}}
 }else{try{S=JSON.parse(localStorage.getItem(LS)||'{}')}catch{S={}}}
 if(!S.profile)S=seed();
 normalise();
 loaded=true;
 await flush();
 go(location.hash.slice(1)||'today');
 fetch('foods.json').then(r=>r.json()).then(a=>{FOODS=a.map(x=>({n:x[0],s:x[1],k:x[2],p:x[3],c:x[4],f:x[5],cat:x[6]}))}).catch(()=>{});
}
function save(){clearTimeout(saveT);saveT=setTimeout(flush,600)}
function flush(){
 clearTimeout(saveT);trimState();
 if(store!=='db'){try{localStorage.setItem(LS,JSON.stringify(S))}catch{}return Promise.resolve()}
 const docs=docsOf(S),jobs=[];
 for(const k in docs){const j=JSON.stringify(docs[k]);if(savedDocs[k]!==j){savedDocs[k]=j;(mine[k]??=[]).push(j);mine[k]=mine[k].slice(-5);wroteAt[k]=Date.now();jobs.push([k,j])}}
 for(const k in savedDocs)if(!(k in docs)){delete savedDocs[k];wroteAt[k]=Date.now();jobs.push([k,null])}
 if(!jobs.length)return chain;
 chain=chain.then(()=>Promise.all(jobs.map(([k,j])=>{const ref=DB.doc(BASE+'/'+k);return j===null?ref.delete():ref.set({json:j})})))
  .catch(()=>{for(const [k] of jobs)delete savedDocs[k];toast('Could not save to your account. It will retry on your next change.')});
 return chain;
}

/* AI through the artifact's Claude access, on your own Claude plan */
const TIER={food_estimate:'quick',form_tips:'quick'};
function summarise(n){
 const ks=Object.keys(S.days).sort().slice(-n),slim={};
 for(const k of ks){const v=S.days[k],ms=v.meals||[];slim[k]={kcal:ms.reduce((a,m)=>a+num(m.kcal),0),protein:ms.reduce((a,m)=>a+num(m.p),0),meals:ms.map(m=>m.name).slice(0,8),water_ml:v.water||0,sleep_h:v.sleep??null,steps:v.steps??null,workouts:(v.workouts||[]).map(w=>({name:w.name,sets_done:w.exercises.reduce((a,x)=>a+x.sets.filter(s=>s.done).length,0)})),cardio:(v.cardio||[]).map(c=>({type:c.type,min:c.min}))}}
 const o={profile:S.profile,targets:S.targets,weights:S.weights.slice(-(n+3)),[`last_${ks.length}_days`]:slim};
 if(S.fast?.history?.length)o.recent_fasts_h=S.fast.history.slice(-10).map(f=>+((f.end-f.start)/36e5).toFixed(1));
 if(S.body?.length)o.body_measurements=S.body.slice(-6);
 if(S.habits?.list?.length){const D=S.habits.done,last=Object.keys(D).sort().slice(-7);o.habits=Object.fromEntries(S.habits.list.map(h=>[h.name,last.filter(d=>(D[d]||[]).includes(h.id)).length]))}
 return JSON.stringify(o);
}
function dataUrlBlob(u){const [h,b]=u.split(','),t=(h.match(/data:([^;]+)/)||[])[1]||'image/jpeg',s=atob(b),a=new Uint8Array(s.length);for(let i=0;i<s.length;i++)a[i]=s.charCodeAt(i);return new Blob([a],{type:t})}
function aiError(e){
 const c=e?.code;
 if(c==='not_granted'||c==='sampling_disabled'||c==='not_declared'||c==='capability_disabled'){authBad=true;render();return 'Claude access is off for this page. Reload and choose Allow to use AI features.'}
 if(c==='rate_limited')return e.reason==='usage_limit'?'You have reached your Claude usage limit. Try again later.':'Too many AI requests at once. Wait a moment and try again.';
 if(c==='session_expired')return 'Your Claude session expired. Sign in again and reload.';
 if(c==='images_unavailable')return 'Photos cannot be sent to Claude in this view. Describe the food instead.';
 if(c==='image_rejected')return 'That image could not be used. Try a clearer JPG or PNG photo.';
 if(c==='invalid_json'||c==='empty_completion')return "Claude's answer could not be read. Try again.";
 if(c==='refused')return 'Claude declined that request. Try rephrasing it.';
 if(c==='cancelled')return 'Stopped.';
 return 'Claude could not answer just now. Try again.';
}
async function ai(skill,payload={},onText){
 await flush();
 const sp=SKD.skills[skill];if(!sp)throw new Error('Unknown AI feature');
 if(sampleFn===undefined)sampleFn=HAS_CLAUDE?await within(claude.use('sample'),20000):null;
 if(!sampleFn){authBad=true;render();throw new Error('Claude is not available here. Open this page in Claude.')}
 const P=[SKD.guard,''];
 for(const n of sp.uses)if(SKD.docs[n])P.push(`=== EXPERT SKILL: ${n} (follow this playbook) ===`,SKD.docs[n],`=== END ${n} ===`,'');
 P.push('TASK: '+sp.task,'','PERSON CONTEXT (JSON):',summarise(skill==='weekly_review'&&payload.days===30?30:7),'');
 const opt={modelTier:TIER[skill]||'default',cache:false};
 if(skill==='coach')P.push('CONVERSATION SO FAR:',(payload.messages||[]).slice(-12).map(m=>`${m.role.toUpperCase()}: ${m.content}`).join('\n'));
 else if(sp.image){
  if(!/^data:image\/(png|jpe?g|webp|gif);base64,/.test(payload.image||''))throw new Error('Please choose a JPG, PNG or WebP photo.');
  opt.images=[dataUrlBlob(payload.image)];P.push('The photo is attached.');
  if(payload.note)P.push('User note about the photo: '+String(payload.note).slice(0,300));
 }else P.push('REQUEST:',JSON.stringify(payload));
 if(sp.json)P.push('','Respond with ONLY the JSON object, no prose, no code fences.');
 const clean=t=>t.trim().replace(/\*\*(.+?)\*\*|__(.+?)__/g,(m,a,b)=>a||b).replace(/^#{1,6}\s*/gm,'');
 if(onText&&!sp.json)opt.onText=({text})=>{try{onText(clean(text))}catch{}};
 try{
  if(sp.json){const r=await sampleFn.json(P.join('\n'),opt);authBad=false;return r}
  const {text}=await sampleFn(P.join('\n'),opt);authBad=false;
  return clean(text);
 }catch(e){throw new Error(aiError(e))}
}
