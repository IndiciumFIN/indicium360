const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('dist/index.html','utf8');
class Element {
  constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.value='';}
  append(c){this.children.push(c)}
  add(c){this.append(c)}
  replaceChildren(...children){this.children=children;this.value=''}
  setAttribute(k,v){this[k]=v}
  focus(){}
}
const nodes=Object.fromEntries([...html.matchAll(/ id="([^"]+)"/g)].map(m=>[m[1],new Element(m[1])]));
const document={getElementById:id=>nodes[id],createElement:tag=>new Element(tag)};
nodes.locale.value='pt-BR';nodes.product.value='excel';
vm.runInNewContext(html.match(/<script>([^]*?)<\/script>/)[1],{document,Option:Element});
const size=()=>nodes.list.children.length;
assert.equal(size(),73);
for(const profile of ['pt-BR','en-US','pt-US','en-BR']){
  nodes.locale.value=profile;nodes.locale.onchange();
  for(const view of ['smart','efx','familiar']){
    nodes.view.value=view;nodes.view.onchange();assert.equal(size(),73);
    nodes.query.value='Ctrl+A';nodes.query.oninput();
    assert.equal(size(),profile.startsWith('pt')?2:1);
    nodes.reset.onclick();
  }
}
nodes.query.value='zzqx77891';nodes.query.oninput();assert.equal(size(),0);
nodes.product.value='python';nodes.product.onchange();assert.equal(size(),38);
nodes.product.value='learning';nodes.product.onchange();assert.equal(size(),4);
const tasks=JSON.parse(fs.readFileSync('products/learning/lessons.json'));
for(const card of nodes.list.children){
 const el=t=>card.children.find(x=>x.tag===t);
 const note=card.children.find(x=>x.role==='status');
 el('button').onclick();assert.match(note.textContent,/Revise/);
 el('label').children[0].value=tasks.find(x=>x.id===card.dataset.id).answer;
 el('button').onclick();assert.equal(note.textContent,'Correto.');
}
console.log('DOM simulado: 12 perfis de exibição, busca, filtros e 4 exercícios.');
