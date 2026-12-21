// A navigation suggestion is never a catalogue decision.
function leafIndex(value){
  const m=/^0*([1-9]\d{0,4})([rv])$/i.exec(value.trim());
  return m?2*(Number(m[1])-1)+(m[2].toLowerCase()==='v'?1:0):null;
}
function suggestedScan(from,to,scan,sides){
  const a=leafIndex(from),b=leafIndex(to);
  if(a===null||b===null||!scan||![1,2].includes(sides))return null;
  // A normal opening pairs the verso of leaf n with the recto of n+1.
  const slot=n=>sides===2?Math.floor((n+1)/2):n;
  const result=scan+slot(b)-slot(a);
  return result>0?result:null;
}
function observationsOf(r){return decisions.get(r.id)?.observations||[]}
function canObserve(){
  return !current?.verified && (session?session.ready&&!session.pending:opened);
}
function currentImage(){
  return session?.pages[session.index]?.src||'';
}
function observationInfo(){
  const o=observationsOf(current);
  $('observed').replaceChildren();
  if(!o.length)return;
  add($('observed'),'strong','Recorded folios');
  for(const entry of o){
    const row=add($('observed'),'div','');row.className='row';
    const name=(entry.scan?'Scan '+entry.scan:'Library page')+' · '+entry.folio;
    if(entry.url||entry.image)link(row,entry.url||entry.image,name);
    else add(row,'span',name);
    add(row,'button','Remove').onclick=()=>{
      setObservations(o.filter(v=>v!==entry));observationInfo();
    };
  }
}
function setObservations(items){
  const old=decisions.get(current.id);
  previous={id:current.id,entries:[[current.id,old]]};
  const d={status:'',note:'',url:'',...old,observations:items};
  if(!items.length&&!d.note&&!d.status&&!d.url)decisions.delete(current.id);
  else decisions.set(current.id,d);
  save();
}
function beginObservation(){
  if(!canObserve())return;
  const scan=session?session.index+1:null;
  const prior=observationsOf(current).find(o=>o.scan===scan);
  $('actual').value=prior?.folio||'';
  $('observing').textContent=current.shelf+' · '+(scan?'Scan '+scan:'Original library link');
  $('layout').value=String(prior?.sides||observationsOf(current).at(-1)?.sides||1);
  $('layoutBox').hidden=!session;
  $('reading').showModal();$('actual').focus();
}
function jumpFrom(entry){
  if(!session||!session.loaded)return false;
  const t=folio(current), pages=session.pages;
  const hits=pages.filter(p=>p&&AoSReader.pageLabel(p.label).toLowerCase()===t.toLowerCase());
  let candidate=hits.length===1?hits[0].index+1:suggestedScan(entry.folio,t,entry.scan,entry.sides);
  if(!candidate||candidate===entry.scan||!pages[candidate-1]?.dest)return false;
  drawScan(candidate-1);
  $('hint').textContent='From '+entry.folio+' on scan '+entry.scan+'. Check this suggestion before confirming.';
  return true;
}
function recordActual(e){
  e.preventDefault();
  if(!canObserve())return;
  const value=$('actual').value.trim().toLowerCase();
  if(!/^[a-z0-9 .()\[\]-]{1,24}$/i.test(value)){
    $('actual').setCustomValidity('Enter a folio such as 72v, IIr or 3bisr.');$('actual').reportValidity();return;
  }
  const entry={folio:value,scan:session?session.index+1:null,sides:Number($('layout').value),
               url:activeScan()||'',image:currentImage(),at:new Date().toISOString()};
  const others=observationsOf(current).filter(o=>o.scan!==entry.scan);
  setObservations([...others,entry]);
  $('reading').close();observationInfo();
  if(!jumpFrom(entry)){
    $('hint').textContent='Recorded '+value+'. '+(session?'Continue browsing or skip.':'The original link is still open for review.');
    if(session&&!session.loaded)session.waiting=entry;
  }
  flash('Recorded '+value);
}
