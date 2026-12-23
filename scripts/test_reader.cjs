// Offline smoke tests for the ported Recipe Reader, run with node scripts/test_reader.cjs.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const context = {URL};
for (const file of ['aos-reader.js','viewer.js']) {
  vm.runInNewContext(fs.readFileSync('editorial/'+file,'utf8'), Object.assign(context, {
    window:{addEventListener(){}}
  }));
}
const {manifestPages,resolvePageEntry} = vm.runInNewContext('AoSReader',context);
const v2={sequences:[{canvases:['1r','1v','1r'].map((label,i)=>({
  label,'@id':'https://digi.vatlib.it/iiif/MSS_X/canvas/p000'+(i+1),
  images:[{resource:{service:{'@id':'https://example.org/'+i}}}]
}))}]};
const v3={items:[{label:{fr:['147r','147r']},id:'https://openapi.bnf.fr/iiif/presentation/v3/ark:/12148/test/f319/canvas',
  items:[{items:[{body:{service:[{id:'https://example.org/image'}]}}]}]}]};
const pages=manifestPages(v2,{imageSource:{}});
assert.equal(resolvePageEntry('1r',pages,2),2);
assert.equal(resolvePageEntry('scan 3',pages,0),2);
assert.equal(resolvePageEntry('scan 4',pages,0),null);
assert.equal(resolvePageEntry('4v',[null,...pages],0),null);
assert.equal(context.libraryUrl({url:'https://digi.vatlib.it/view/MSS_X/0001'},pages[2]),
  'https://digi.vatlib.it/view/MSS_X/0003');
const paris=manifestPages(v3,{imageSource:{}});
assert.equal(resolvePageEntry('147r',paris,0),0);
assert.equal(context.libraryUrl({url:'https://gallica.bnf.fr/ark:/12148/test/f1.item'},paris[0]),
  'https://gallica.bnf.fr/ark:/12148/test/f319.item');
console.log('Reader checks passed');

const service='https://openapi.bnf.fr/iiif/image/v3/ark:/12148/test/f129';
const canvas={src:service+'/full/1200,/0/default.jpg',width:4000,height:3000};
assert.equal(context.cornerUrl(canvas),service+'/2440,0,1560,1020/1120,/0/default.jpg');
assert.equal(context.cornerUrl(canvas,true),service+'/2440,2310,1560,690/900,/0/default.jpg');
const vat='https://digi.vatlib.it/iiifimage/MSS_X/0139.jp2';
assert.equal(context.cornerUrl({src:vat+'/full/1200,/0/default.jpg',width:1000,height:2000},true),
  vat+'/610,1665,390,335/390,/0/default.jpg');
assert.equal(context.cornerUrl({...canvas,width:null}),null);
assert.equal(context.cornerUrl({...canvas,src:'https://example.org/image'}),null);
console.log('IIIF corner regions passed');

// A shared scan may contain two different sides. Reuse an answer only for the same side.
const template=fs.readFileSync('editorial/review.html','utf8');
const witness={id:'a',city:'Paris',shelf:'Grec 1',target:'72',url:'https://example.org/a'};
const records=[witness, ...[{target:'72r'},{target:'72v'},{shelf:'Grec 2'},{verified:true},{replacement:{}},{workCheck:{}},
  {url:'https://example.org/b'},{id:'protected'}].map((x,i)=>({...witness,id:String(i),...x}))];
const test={records,decisions:new Map([['protected',{status:'wrong'}]])};
for(const name of ['resolved','folio','related']){
  vm.runInNewContext(template.match(new RegExp('function '+name+'\\([^]*?\\n}'))[0],test);
}
assert.deepEqual(test.related(witness).map(x=>x.id),['a','0']);
console.log('Shared-scan checks passed');

vm.runInNewContext(fs.readFileSync('editorial/observations.js','utf8'),context);
const jump=context.suggestedScan;
assert.equal(jump('72v','73r',10,1),11);
assert.equal(jump('72v','73r',10,2),10);
assert.equal(jump('72r','72v',10,2),11);
assert.equal(jump('72r','70v',10,1),7);
assert.equal(jump('72r','70v',10,2),9);
assert.equal(jump('72r','70v',2,1),null);
assert.equal(jump('iiir','70v',10,2),null);
assert.equal(jump('2bisr','4r',10,2),null);
assert.equal(jump('2','3v',10,1),null);
console.log('Folio suggestion checks passed');
assert.equal(jump('1v-2r','3r',4,2),5);
assert.equal(jump('1v–2r','1v',4,2),4);
assert.equal(jump('1v-3r','5r',4,2),null);
assert.equal(jump('1v-2r','5r',4,1),null);

// Use the real submit, advance and undo paths with two synthetic witnesses.
const nodes={};
const $=id=>nodes[id]??={value:'',setCustomValidity(){},showModal(){},close(){},focus(){}};
const first={...witness,target:'1v'},second={...witness,id:'b',target:'2r'};
const queue=[first,second];
const review={$,records:queue,list:queue,byId:new Map(queue.map(r=>[r.id,r])),decisions:new Map(),
  skipped:new Set(),current:first,cursor:0,previous:null,save(){},flash(){},resetFilters(){},
  refresh(id){review.current=review.byId.get(id);review.cursor=queue.indexOf(review.current)},
  finish(){review.current=null},
  session:{ready:true,index:3,home:3,pages:[null,null,null,{width:1200,height:800,src:'https://example.org/i',dest:first.url}]}};
vm.runInNewContext(fs.readFileSync('editorial/observations.js','utf8'),review);
for(const name of ['resolved','folio','activeScan','related','accept','advance','inQueue']){
  vm.runInNewContext(template.match(new RegExp('function '+name+'\\([^]*?\\n}'))[0],review);
}
vm.runInNewContext(template.slice(template.indexOf("$('undo').onclick="),template.indexOf("$('restart').onclick=")),review);
function record(left,right=''){
  $('actual').value=left;$('rightPage').value=right;
  review.recordActual({preventDefault(){}});
}
review.beginObservation();
assert.equal($('spread').checked,true);
record('1v','2r');
assert.equal(review.current,second);
assert.equal(review.decisions.get('a').status,'confirm');
assert.equal(review.decisions.get('a').observations[0].folio,'1v-2r');
assert.equal(review.decisions.has('b'),false);
$('undo').onclick();
assert.equal(review.current,first);
assert.equal(review.decisions.size,0);
$('spread').checked=false;
record('12V – 13R');
assert.equal(review.current,second);
assert.equal(review.decisions.get('a').status,'');
assert.equal(review.decisions.get('a').observations[0].sides,2);
assert.equal(review.skipped.has('a'),true);
review.session.home=2;
review.session.pages[3].dest='https://example.org/b';
record('','2r');
assert.equal(review.decisions.get('b').status,'correct');
assert.equal(review.decisions.get('b').url,'https://example.org/b');
assert.equal(review.current,null); // no looping back to skipped entries
$('undo').onclick();
assert.equal(review.current,second);
record('1v'); // a plausible facing side cannot verify an unread side
assert.equal(review.decisions.get('b').status,'');
assert.equal(review.current,null);
console.log('Spread, advance, exact matches and undo passed');

for(const row of [{},{vision:{right:12}},{verified:true}]){
  const has=filter=>review.inQueue(row,filter);
  assert.equal(has('check')||has('vision'),has('open'));
  assert.ok(!(has('check')&&has('vision')));
  assert.equal(has('vision'),!!row.vision);
  assert.equal(has('check'),!row.vision&&!row.verified);
}
console.log('Vision and human review queues are disjoint and cover the manual queue');

const opening={...witness,workCheck:{label:'293bisv',url:'https://example.org/candidate'}};
Object.assign(review,{current:opening,session:null,opened:false,proposedLink:null});
vm.runInNewContext(template.match(/function updateAction\(\)[^]*?\n}/)[0],review);
vm.runInNewContext(template.slice(template.indexOf("$('extLink').onclick="),template.indexOf("$('otherLink').onclick=")),review);
assert.ok(review.inQueue(opening,'opening') && review.inQueue(opening,'check'));
assert.equal(review.inQueue(witness,'opening'),false);
assert.equal(review.activeScan(),null);
$('compareOpening').onclick();
assert.equal(review.activeScan(),opening.workCheck.url);
assert.equal(review.related(opening).length,1);
$('extLink').onclick();
assert.equal(review.activeScan(),opening.url);
console.log('Opening checks keep the proposed and original links separate');

for(const filter of ['open','check','opening','vision']){
  assert.equal(review.inQueue({replacement:{start:'388r'}},filter),false);
}
review.decisions.clear();
$('actual').value='72r';$('rightPage').value='';
assert.equal(review.updateReading().confirmLink,false);
console.log('Corrected links stay out of manual queues and a leaf alone cannot confirm a disputed opening');
