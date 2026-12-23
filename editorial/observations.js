// A navigation suggestion is never a catalogue decision.
function leafIndex(value){
  const m=/^0*([1-9]\d{0,4})([rv])$/i.exec(value.trim());
  return m?2*(Number(m[1])-1)+(m[2].toLowerCase()==='v'?1:0):null;
}
function suggestedScan(from,to,scan,sides){
  const [left,right]=splitReading(from);
  const a=leafIndex(left),b=leafIndex(to);
  if(right&&(sides!==2||a===null||a%2!==1||leafIndex(right)!==a+1))return null;
  if(a===null||b===null||!scan||![1,2].includes(sides))return null;
  // A normal opening pairs the verso of leaf n with the recto of n+1.
  const slot=n=>sides===2?Math.floor((n+1)/2):n;
  const result=scan+slot(b)-slot(a);
  return result>0?result:null;
}
function observationsOf(r){return decisions.get(r.id)?.observations||[]}
function canObserve(){
  return !resolved(current) && (session?session.ready&&!session.pending:opened);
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
    const candidate=scanSuggestion(entry);
    if(candidate)add(row,'button','Try scan '+candidate).onclick=()=>{
      $('info').close();drawScan(candidate-1);
      $('hint').textContent='Suggested from '+entry.folio+'. Check this scan before confirming.';
    };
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
function splitReading(text){
  const value=text.trim().toLowerCase().replace(/[–—−]/g,'-');
  const pair=value.split(/\s*-\s*/);
  return pair.length===2&&pair.every(Boolean)?pair:[value];
}
function beginObservation(){
  if(!canObserve())return;
  const scan=session?session.index+1:null, page=session?.pages[session.index];
  const prior=observationsOf(current).find(o=>o.scan===scan);
  const [left,right]=splitReading(prior?.folio||'');
  const sides=prior?.sides||observationsOf(current).at(-1)?.sides;
  const spread=!!right||(sides?sides===2:!!(page?.height&&page.width>page.height));
  $('spread').checked=spread;$('single').checked=!spread;
  const rightOnly=spread&&!right&&/r$/.test(left);
  $('actual').value=rightOnly?'':left;
  $('rightPage').value=rightOnly?left:right||'';
  $('observing').textContent=current.shelf+' · '+(scan?'Scan '+scan:'Original library link');
  updateReading();
  $('reading').showModal();$('actual').focus();
}
function scanSuggestion(entry){
  if(!session?.loaded||!entry.scan)return null;
  const t=folio(current), pages=session.pages;
  if(!t)return null;
  const hits=pages.filter(p=>p&&AoSReader.pageLabel(p.label).toLowerCase()===t.toLowerCase());
  const candidate=hits.length===1?hits[0].index+1:suggestedScan(entry.folio,t,entry.scan,entry.sides);
  return candidate&&candidate!==entry.scan&&pages[candidate-1]?.dest?candidate:null;
}
function updateReading(){
  const left=$('actual'),right=$('rightPage');
  left.setCustomValidity('');right.setCustomValidity('');
  const [first,second]=splitReading(left.value);
  if(second&&/[rv]$/.test(second)){
    $('spread').checked=true;left.value=first;right.value=second;
  }
  const spread=$('spread').checked;
  if(!spread&&!left.value&&right.value){left.value=right.value;right.value=''}
  $('rightBox').hidden=!spread;
  $('sideLabel').textContent=spread?'Left page':'Folio and side';
  left.placeholder=spread?'e.g. 1v':'e.g. 72v';
  $('sideHelp').textContent=spread?'Enter one or both visible sides. You can also paste 1v–2r.':'r is the front, v is the back.';
  const sides=spread?2:1;
  const parts=[left.value,spread?right.value:''].map(x=>x.trim().toLowerCase()).filter(Boolean);
  const target=leafIndex(folio(current)),old=decisions.get(current.id);
  const match=target!==null&&parts.some(p=>leafIndex(p)===target);
  const url=activeScan();
  const confirmLink=!current.workCheck&&match&&url&&!old?.status&&!old?.url;
  $('outcome').textContent=confirmLink?
    (url===current.url?'Confirms this link':'Proposes this scan as a correction')+' and moves to the next witness.':
    'Saves the reading and moves to the next witness.';
  return {parts,sides,confirmLink};
}
function recordActual(e){
  e.preventDefault();
  if(!canObserve())return;
  const {parts,sides,confirmLink}=updateReading();
  const value=parts.join('-');
  if(!value||value.length>24||parts.some(p=>!/^[a-z0-9 .()\[\]]+$/i.test(p)||!/[a-z0-9]/i.test(p))){
    const input=$('actual');
    input.setCustomValidity('Enter a folio such as 72v, IIr or 3bisr. Use up to 24 characters in total.');
    input.reportValidity();return;
  }
  const entry={folio:value,scan:session?session.index+1:null,sides,
               url:activeScan()||'',image:currentImage(),at:new Date().toISOString()};
  const others=observationsOf(current).filter(o=>o.scan!==entry.scan);
  if(others.length>=100){
    $('outcome').textContent='This witness has 100 readings. Remove one in Witness details before adding another.';
    return;
  }
  const items=[...others,entry];
  $('reading').close();
  if(confirmLink){accept(items);return}
  setObservations(items);
  skipped.add(current.id);
  advance();
  flash('Recorded '+value);
}
