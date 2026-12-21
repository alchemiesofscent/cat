// Enabled only by the owner-private Sites build. Public Pages never sends reviews.
const hosted=false;
const versions=new Map(), baseline=new Map(), pending=new Set();
let syncing=false, ready=false, syncTimer, conflict;
const empty=()=>({status:'',url:'',note:'',observations:[]});
function localRow(id){
  const d=decisions.get(id)||empty();
  return {status:d.status,url:d.url,note:d.note,observations:d.observations||[]};
}
function encoded(id){return JSON.stringify(localRow(id))}
function syncLabel(text){
  $('sync').textContent=text;
  $('storage').textContent=text==='Saved'?'Saved to your private database.':text;
}
function checkpoint(){
  try{
    localStorage.setItem(key,JSON.stringify(snapshot()));
    if(hosted)localStorage.setItem(key+'.sync',JSON.stringify({versions:[...versions],pending:[...pending]}));
  }catch{fault=true;$('message').textContent='Browser storage unavailable. Export JSON before closing.'}
}
function queueSync(){
  if(!hosted)return;
  for(const id of new Set([...baseline.keys(),...decisions.keys()])){
    const value=encoded(id);
    if(baseline.get(id)!==value){pending.add(id);baseline.set(id,value)}
  }
  if(pending.size){
    syncLabel('Pending');
    clearTimeout(syncTimer);syncTimer=setTimeout(synchronize,200);
  }
}
async function synchronize(){
  if(!hosted||syncing||conflict)return;
  syncing=true;
  clearTimeout(syncTimer);
  try{
    if(!ready||!pending.size){
      const res=await fetch('/api/reviews',{cache:'no-store'});
      if(!res.ok)throw Error('offline');
      const {records:remote}=await res.json();
      const changed=[];
      for(const row of remote){
        if(!byId.has(row.id)||pending.has(row.id)||versions.get(row.id)===row.revision)continue;
        changed.push(row);
      }
      restore(changed);
      for(const row of changed){
        versions.set(row.id,row.revision);
        if(encoded(row.id)===JSON.stringify(empty()))decisions.delete(row.id);
        baseline.set(row.id,encoded(row.id));
      }
      const initial=!ready;ready=true;
      checkpoint();progress();
      if(changed.length){
        if(initial&&!shared&&!pending.size&&decisions.get(current?.id)?.status)refresh();
        else if(current){
          observationInfo();
          if(!$('info').open){
            const d=decisions.get(current.id);
            $('note').value=d?.note||'';$('url').value=d?.url||'';
          }
        }
      }
    }
    while(pending.size){
      const id=pending.values().next().value;
      const row=localRow(id);
      syncLabel('Saving…');
      const res=await fetch('/api/reviews',{method:'POST',headers:{'Content-Type':'application/json','X-Cat-Review':'1'},
        body:JSON.stringify({id,revision:versions.get(id)||0,...row})});
      if(res.status===409){
        const other=(await (await fetch('/api/reviews',{cache:'no-store'})).json()).records.find(r=>r.id===id);
        if(!other)throw Error('conflict');
        const {id:ignore,revision,...fields}=other;
        if(JSON.stringify({...empty(),...fields})!==encoded(id)){
          conflict=other;syncLabel('Conflict');$('resolve').hidden=false;
          $('clash').textContent=byId.get(id).shelf+' · '+byId.get(id).work+' changed on another device.';
          $('localCopy').textContent=JSON.stringify(localRow(id),null,2);
          $('cloudCopy').textContent=JSON.stringify(fields,null,2);return;
        }
        versions.set(id,revision);pending.delete(id);
      }else{
        if(!res.ok)throw Error('save');
        const {revision}=await res.json();
        versions.set(id,revision);
        if(encoded(id)===JSON.stringify(row))pending.delete(id);
      }
      checkpoint();
    }
    syncLabel('Saved');
  }catch{
    syncLabel('Retry sync');
    syncTimer=setTimeout(synchronize,30000);
  }finally{syncing=false}
}
function startSync(){
  if(!hosted)return;
  $('sync').hidden=false;$('privateLink').hidden=true;
  $('saveHelp').textContent='Reviews sync to your private Cat database. Import JSON here to transfer decisions from GitHub Pages.';
  for(const id of decisions.keys())baseline.set(id,encoded(id));
  try{
    const state=JSON.parse(localStorage.getItem(key+'.sync')||'{}');
    for(const [id,n] of state.versions||[])versions.set(id,n);
    for(const id of state.pending||[])pending.add(id);
  }catch{}
  $('sync').onclick=()=>{if(!$('tools').open)$('tools').showModal();synchronize()};
  for(const button of ['keepMine','keepCloud'])$(button).onclick=()=>{
    const row=conflict;
    if(button==='keepCloud'){
      restore([row]);pending.delete(row.id);baseline.set(row.id,encoded(row.id));previous=null;
      refresh(current?.id);
    }
    versions.set(row.id,row.revision);conflict=null;$('resolve').hidden=true;
    checkpoint();synchronize();
  };
  window.addEventListener('online',synchronize);
  document.addEventListener('visibilitychange',()=>{if(document.hidden?pending.size:!$('info').open)synchronize()});
  synchronize();
}
