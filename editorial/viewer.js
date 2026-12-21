// Cat adapter for the AoS Recipe Reader. Indexes here are zero-based scan positions.
let session;
const readers = new Map();
const say = text => $('readerStatus').textContent = text;
const serviceOf = src => src.split('/full/')[0].replace(/^http:/,'https:');

function closeReader(){
  session = null;
  for(const destroy of readers.values())destroy();
  readers.clear();
  $('reader').hidden=true;
  $('frames').replaceChildren();
  $('strip').replaceChildren();
  $('canvas').textContent='';
  choices[0].disabled=false;
}

function pane(where,src,name){
  const el=add(where,'div','');el.className='pane';
  const tools=add(el,'div','');tools.className='bar';
  add(tools,'span',name);
  const stage=add(el,'div','');stage.className='stage';
  let viewer, timer, stopped=false;
  function dispose(){
    clearTimeout(timer);
    stopped=true;
    viewer?.destroy();
    viewer=null;
  }
  readers.set(el,dispose);
  function fallback(){
    if(stopped)return;
    dispose();
    tools.querySelectorAll('button').forEach(b=>b.remove());
    const img=new Image();
    img.alt=name;
    img.onclick=()=>img.classList.toggle('zoom');
    img.onerror=()=>img.replaceWith('Image unavailable. Open the library viewer.');
    img.src=src;stage.replaceChildren(img);
    link(tools,src,'Open image');
  }
  try{
    viewer=OpenSeadragon({element:stage,drawer:'canvas',showNavigationControl:false,
      showNavigator:false,visibilityRatio:0.5,constrainDuringPan:true,crossOriginPolicy:false,
      ajaxWithCredentials:false,animationTime:0.25,gestureSettingsTouch:{pinchToZoom:true}});
    for(const [text,factor] of [['−',0.67],['+',1.5],['Fit',0]]){
      const b=add(tools,'button',text);
      b.setAttribute('aria-label',name+' '+(factor===0?'fit':factor>1?'zoom in':'zoom out'));
      b.onclick=()=>factor?viewer.viewport.zoomBy(factor):viewer.viewport.goHome();
    }
    viewer.addOnceHandler('open-failed',()=>setTimeout(fallback,0));
    viewer.addOnceHandler('tile-loaded',()=>clearTimeout(timer));
    timer=setTimeout(fallback,16000);
    viewer.open(serviceOf(src)+'/info.json');
  }catch{fallback()}
}

function libraryUrl(r,page){
  if(!page?.id)return null;
  const u=new URL(r.url), path=new URL(page.id).pathname;
  const id=path.split('/').pop();
  if(u.hostname==='gallica.bnf.fr' && /\/f\d+\/canvas$/.test(path))
    u.pathname=u.pathname.replace(/\/f\d+.*$/, '/'+path.split('/').at(-2)+'.item');
  else if(u.hostname==='digi.vatlib.it' && /^p\d+$/.test(id))
    u.pathname=u.pathname.replace(/\/\d+$/, '/'+id.slice(1));
  else if(u.hostname==='www.digitale-sammlungen.de' && /^\d+$/.test(id))
    u.searchParams.set('page',id);
  else if(u.hostname==='digital.bodleian.ox.ac.uk' && /^[a-f0-9-]{36}\.json$/.test(id))
    u.pathname=u.pathname.split('/surfaces/')[0]+'/surfaces/'+id.slice(0,-5)+'/';
  else return null;
  return u.href;
}

function drawScan(index,compare=false){
  const s=session, {r,pages,home}=s, pg=pages[index];
  if(!pg)return say('That scan is unavailable.');
  s.index=index;s.compare=compare;
  const linked=index===home;
  choices[0].disabled=!linked;
  $('backScan').disabled=!pages[index-1];
  $('forwardScan').disabled=!pages[index+1];
  $('compare').setAttribute('aria-pressed',String(compare));
  $('frames').classList.toggle('dual',compare);
  $('scan').value='Scan '+(index+1);
  $('canvas').textContent='Linked scan '+r.position+' · Library label '+r.label+
    (r.occurrences>1?' · repeated '+r.occurrences+' times':'');
  const label=pg.label && pg.label!=='NP'?' · '+AoSReader.pageLabel(pg.label):'';
  const caption=(linked?'Linked ':'Preview ')+(index+1)+label;
  const frames=$('frames');
  for(const [el,destroy] of readers){
    if(compare&&el.dataset.fixed)continue;
    destroy();readers.delete(el);el.remove();
  }
  if(compare&&!frames.firstChild){
    pane(frames,r.images[1],'Linked '+r.position);
    frames.firstChild.dataset.fixed='yes';
  }
  pane(frames,pg.src,caption);
  $('strip').replaceChildren();
  for(const j of [index-1,index,index+1]){
    const b=add($('strip'),'button',pages[j]?(j===home?'Linked ':'Scan ')+(j+1):'—');
    b.disabled=!pages[j];b.setAttribute('aria-pressed',String(j===index));
    if(!pages[j])continue;
    const img=new Image();img.alt='';img.onerror=()=>img.remove();
    img.src=serviceOf(pages[j].src)+'/full/220,/0/default.jpg';
    b.prepend(img);b.onclick=()=>drawScan(j,s.compare);
  }
  $('library').replaceChildren();
  const url=pg.dest;
  link($('library'),url||pg.src,url?'Open scan '+(index+1):'Open image');
  if(!linked&&url&&url!==r.url){
    add($('library'),'button','Use as replacement').onclick=()=>{
      if($('url').value&&$('url').value!==url&&!confirm('Replace the proposed correction?'))return;
      $('url').value=url;edit('');$('saved').textContent='Proposed link saved. Choose Correct to record it.';
    };
  }
  const hash=new URLSearchParams({witness:r.id,scan:index+1,compare:compare?1:0});
  history.replaceState(null,'','#'+hash);
  link($('library'),location.href,'Permalink');
  say((s.loaded?pages.length+' scans':'Neighbouring scans')+(linked?'':' · Preview only. Return to Linked to confirm.'));
}

function compareCandidate(pos,url){
  if(session?.pages[pos-1])drawScan(pos-1,true);
  else say('Scan not available yet. Open the candidate link or retry when the manifest loads.');
}

async function openReader(r){
  const home=r.position-1, pages=[];
  r.images.forEach((src,i)=>{if(src)pages[home+i-1]={src,label:i===1?r.label:'',dest:i===1?r.url:null}});
  const s=session={r,home,pages};
  $('reader').hidden=false;
  const requested=params.get('witness')===r.id&&params.has('scan')?Number(params.get('scan'))-1:home;
  const pair=params.get('witness')===r.id&&params.get('compare')==='1';
  params.delete('witness');
  drawScan(home);
  say('Loading the manuscript…');
  try{
    const response=await fetch(r.metadata,{signal:AbortSignal.timeout(20000)});
    if(!response.ok)throw Error('Manifest unavailable');
    const all=AoSReader.manifestPages(await response.json(),{imageSource:{}});
    if(session!==s)return;
    for(const p of all){
      if(!p.imageService)continue;
      p.src=serviceOf(p.imageService.replace(/\/$/,''))+'/full/1200,/0/default.jpg';
      p.dest=libraryUrl(r,p);
    }
    if(!all[home]?.src || serviceOf(all[home].src)!==serviceOf(r.images[1]))throw Error('Linked scan changed');
    s.pages=all.map(p=>p.src?p:null);
    if(!s.pages[s.index])s.index=home;
    s.loaded=true;
    if(s.index===home && !s.compare && (requested!==home||pair) && s.pages[requested])
      drawScan(requested,pair);
    else {
      $('backScan').disabled=!s.pages[s.index-1];
      $('forwardScan').disabled=!s.pages[s.index+1];
      say(all.length+' scans · Search by scan number or labelled folio.');
      if(s.index!==home)drawScan(s.index,s.compare);
    }
  }catch{
    if(session===s){
      if(s.index===home&&!s.compare&&pages[requested]&&(requested!==home||pair))drawScan(requested,pair);
      say('Full sequence unavailable or changed. Showing saved neighbours only.');
    }
  }
}
window.addEventListener('DOMContentLoaded',()=>{
  $('seek').onsubmit=e=>{
    e.preventDefault();
    const text=$('scan').value.trim(), pages=session.pages;
    const q=/^\d+$/.test(text)?'scan '+text:text;
    const idx=AoSReader.resolvePageEntry(q,pages,session.index);
    if(idx===null||!pages[idx])return say('No matching scan or labelled folio. Try “scan 12”.');
    drawScan(idx,session.compare);
    if(!/^scan /i.test(q)&&pages.filter(p=>p&&AoSReader.pageLabel(p.label).toLowerCase()===q.toLowerCase()).length>1)
      say('Repeated label. Showing the nearest occurrence. Check the surrounding scans.');
  };
  $('backScan').onclick=()=>drawScan(session.index-1,session.compare);
  $('forwardScan').onclick=()=>drawScan(session.index+1,session.compare);
  $('homeScan').onclick=()=>drawScan(session.home);
  $('compare').onclick=()=>{
    const s=session;
    const alt=s.r.alternatives?.find(([n])=>s.pages[n-1]);
    const next=alt?alt[0]-1:s.pages[s.home+1]?s.home+1:s.home-1;
    drawScan(!s.compare&&s.index===s.home?next:s.index,!s.compare);
  };
  $('expand').hidden=!document.fullscreenEnabled;
  $('expand').onclick=()=>document.fullscreenElement?document.exitFullscreen():$('reader').requestFullscreen();
  document.addEventListener('fullscreenchange',()=>{$('expand').textContent=document.fullscreenElement?'Exit':'Expand'});
});
