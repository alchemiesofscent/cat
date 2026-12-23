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

function pane(where,src,name,ready=()=>{}){
  const el=add(where,'div','');el.className='pane';
  const tools=add(el,'div','');tools.className='bar';
  add(tools,'span',name);
  const stage=add(el,'div','');stage.className='stage loading';
  const loaded=()=>{stage.classList.remove('loading');ready()};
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
    img.onload=()=>{if(stage.contains(img))loaded()};
    img.onerror=()=>{if(stage.contains(img)){
      stage.classList.remove('loading');
      img.replaceWith('Image unavailable. Open the library from Details or skip this scan.');
      if(!el.dataset.fixed&&session?.index===session?.home){
        $('reader').hidden=true;$('external').hidden=false;
        session=null;updateAction();$('hint').textContent='Check the scan the library link opens.';
      }
    }};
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
    viewer.addOnceHandler('tile-loaded',()=>{clearTimeout(timer);if(!stopped)loaded()});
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

// Request native image regions so faint foliation survives downsampling.
function cornerUrl(page,bottom=false){
  const {width:w,height:h,src}=page;
  if(![w,h].every(n=>Number.isSafeInteger(n)&&n>=4)||!src)return null;
  const service=serviceOf(src);
  if(!/^https:\/\/(openapi\.bnf\.fr\/iiif\/image\/v3|digi\.vatlib\.it\/iiifimage)\//.test(service))return null;
  const width=Math.floor(w*.39);
  const height=Math.min(Math.floor(h*(bottom ? .23 : .34)),Math.floor(width*.86));
  if(!height)return null;
  const region=[w-width,bottom?h-height:0,width,height].join(',');
  return service+'/'+region+'/'+Math.min(width,bottom?900:1120)+',/0/default.jpg';
}

function showCorners(page){
  const row=$('corners');
  row.replaceChildren();
  link(row,cornerUrl(page),'Top right');
  link(row,cornerUrl(page,true),'Bottom right');
  row.hidden=!row.children.length;
}

function drawScan(index,compare=false){
  const s=session, {r,pages,home}=s, pg=pages[index];
  if(!pg)return say('That scan is unavailable.');
  s.index=index;s.compare=compare;
  s.ready=false;updateAction();
  $('navigation').close();
  $('compare').textContent=compare?'Single scan':'Compare';
  $('scanName').textContent='Scan '+(index+1)+' ▾';
  $('candidates').replaceChildren();
  if(r.alternatives?.length){
    add($('candidates'),'span','Try');
    for(const [pos] of r.alternatives){
      const b=add($('candidates'),'button','Scan '+pos);
      b.disabled=!pages[pos-1];b.dataset.pos=pos;
      b.setAttribute('aria-pressed',String(index+1===pos));
      b.onclick=()=>drawScan(pos-1);
    }
  }
  if(index!==home)add($('candidates'),'button','Original').onclick=()=>drawScan(home);
  $('candidates').hidden=!$('candidates').children.length;
  const linked=index===home;
  choices[0].disabled=!linked;
  $('backScan').disabled=!pages[index-1];
  $('forwardScan').disabled=!pages[index+1];
  $('compare').setAttribute('aria-pressed',String(compare));
  $('frames').classList.toggle('dual',compare);
  $('scan').value='Scan '+(index+1);
  $('canvas').textContent='Linked scan '+r.position+' · Library label '+r.label+
    (r.occurrences>1?' · repeated '+r.occurrences+' times':'');
  const label=pg.label && !/^(NP|\(?\d+\)?)$/.test(pg.label)?' · '+AoSReader.pageLabel(pg.label):'';
  const caption=(linked?'Original':'Scan '+(index+1))+label;
  $('answer').textContent=(compare?'Second scan is ':folio(r)?'This is ':'This is the fragment')+folio(r);
  if(r.workCheck){
    $('answer').textContent=linked?'Confirm opening':'Opening is here';
    $('hint').textContent=r.title;
  }else if(!r.verified)$('hint').textContent=compare?'Check the second scan. The original stays in the first pane.':
    linked&&r.vision?.evidence&&$('filter').value==='vision'?
      (r.vision.kind==='opening'?'Possible opening · '+r.title:'Check the numbering in Witness details.'):
    linked&&r.vision&&$('filter').value==='vision'?
      (folio(r).endsWith('v')?'Likely on the left. ':'Likely on the right. ')+'See both scans in Witness details.':
    linked?'Turn pages with the arrows. Tap below when you find it.':
      pg.dest?'Choosing this scan saves its link as a correction.':
      'No page link available yet. Try the library in Details.';
  const frames=$('frames');
  for(const [el,destroy] of readers){
    if(compare&&el.dataset.fixed)continue;
    destroy();readers.delete(el);el.remove();
  }
  if(compare&&!frames.firstChild){
    pane(frames,r.images[1],'Linked '+r.position);
    frames.firstChild.dataset.fixed='yes';
  }
  pane(frames,pg.src,caption,()=>{
    if(s===session&&index===s.index){s.ready=true;updateAction()}
  });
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
  showCorners(pg);
  const url=pg.dest;
  link($('library'),url||pg.src,url?'Open scan '+(index+1):'Open image');
  const hash=new URLSearchParams({witness:r.id,scan:index+1,compare:compare?1:0});
  history.replaceState(null,'','#'+hash);
  link($('library'),location.href,'Permalink');
  say((s.loaded?pages.length+' scans':'Neighbouring scans')+(linked?'':' · Selecting this scan proposes a correction.'));
}

function compareCandidate(pos,url){
  if(session?.pages[pos-1])drawScan(pos-1,true);
  else flash('Scan unavailable. Use the library link in Details.');
}

async function openReader(r){
  const home=r.position-1, pages=[];
  r.images.forEach((src,i)=>{if(src)pages[home+i-1]={src,label:i===1?r.label:'',dest:i===1?r.url:null}});
  const s=session={r,home,pages};
  $('reader').hidden=false;
  const requested=params.get('witness')===r.id&&params.has('scan')?Number(params.get('scan'))-1:home;
  const pair=params.get('witness')===r.id&&params.get('compare')==='1';
  params.delete('witness');
  s.pending=requested!==home;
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
    if(!s.pages[s.index]){
      s.pending=false;
      drawScan(home);
      return;
    }
    s.loaded=true;
    s.pending=false;
    showCorners(s.pages[s.index]);
    for(const b of $('candidates').querySelectorAll('[data-pos]'))b.disabled=!s.pages[b.dataset.pos-1];
    updateAction();
    observationInfo();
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
      s.pending=false;updateAction();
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
  $('expand').onclick=()=>{$('navigation').close();document.fullscreenElement?document.exitFullscreen():$('reader').requestFullscreen()};
  document.addEventListener('fullscreenchange',()=>{$('expand').textContent=document.fullscreenElement?'Exit':'Expand'});
});
