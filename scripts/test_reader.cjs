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

// A shared scan may contain two different sides. Reuse an answer only for the same side.
const template=fs.readFileSync('editorial/review.html','utf8');
const witness={id:'a',city:'Paris',shelf:'Grec 1',target:'72',url:'https://example.org/a'};
const records=[witness, ...[{target:'72r'},{target:'72v'},{shelf:'Grec 2'},{verified:true},
  {url:'https://example.org/b'},{id:'protected'}].map((x,i)=>({...witness,id:String(i),...x}))];
const test={records,decisions:new Map([['protected',{status:'wrong'}]])};
for(const name of ['folio','related']){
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
