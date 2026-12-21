// Exercises the search layer for every planned desktop case without modifying any observations.
const assert=require('node:assert/strict');
const catalog=JSON.parse(require('node:fs').readFileSync('dist/search.json'));
const engine=require('../products/shortcuts/engine.js')(catalog);
for (const gate of ['g2','g3','g4']){
 const tests=require('../gestao/registros/'+gate+'_casos.json');
 for(const row of tests){
   const id=row.atalho||row['Atalho ID'];
   const profile=row.ambiente||row.Ambiente;
   const x=engine.get(id);
   assert(x,id);
   const lang=['E01','E03'].includes(profile)?'pt-BR':'en-US';
   const k=lang==='pt-BR'&&x.pt?x.pt:x.us;
   assert(engine.find(k,lang).some(y=>y.id===id),id+' / '+k);
   assert(engine.find(x.title,lang,x.category).some(y=>y.id===id),id);
 }
 console.log(gate,tests.length,'consultas sintéticas. Excel Desktop não executado.');
}
