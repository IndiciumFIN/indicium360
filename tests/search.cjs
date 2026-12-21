const assert=require('node:assert/strict');
const create=require('../products/shortcuts/engine.js');
const data=JSON.parse(require('node:fs').readFileSync(process.argv[2],'utf8'));
const engine=create(data);
const cases=require('./queries.json');
for(const q of cases)assert.equal(engine.find(q.query)[0]?.action,q.expected_action_ref,q.query);
for(const q of ['zzqx77891','Ctrl+Alt+ZZZ','Ctrl+XX','🦊'])assert.equal(engine.find(q).length,0);
for(const x of data){
  assert(engine.find(x.us,'en-US').includes(x));
  if(x.pt)assert(engine.find(x.pt)[0]===x);
  x.active=false;
  assert(!engine.get(x.id));
  assert(!engine.find(x.us).includes(x));
  assert(!engine.find('').includes(x));
  assert(!data.some(y=>engine.related(y.id).includes(x)));
  assert.equal(engine.related(x.id).length,0);
  x.active=true;
}
assert.equal(engine.find('F4').length,2);
assert(engine.find('Ctrl+A').some(x=>x.id.endsWith('030')));
assert(engine.find('Ctrl+A').some(x=>x.id.endsWith('013')));
assert.equal(engine.find('Ctrl+A','en-US').length,1);
assert.equal(engine.find('Ctrl+F5').length,1);
console.log('Busca:',cases.length,'consultas, 4 negativas,',data.length,'desativações e 5 variantes');
