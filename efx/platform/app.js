const $=id=>document.getElementById(id);
const engine=createEngine(db.excel);
const el=(tag,parent,text,cls)=>{
  const child=document.createElement(tag);
  if(text!==undefined)child.textContent=text;
  if(cls)child.className=cls;
  parent.append(child);return child;
};
function link(box,url,label){
  const a=el('a',box,label);
  a.href=url;a.target='_blank';a.rel='noopener noreferrer';
}
function shortcut(card,x,lang){
  const local=lang==='pt-BR';
  el('kbd',card,'Referência US · '+x.us);
  if(local&&x.pt)el('kbd',card,'Candidata PT-BR · '+x.pt);
  for(const w of x.warnings)el('p',card,w,'risk');
  const d=el('details',card);
  d.open=$('view').value==='efx';
  el('summary',d,'Aplicação e fontes').setAttribute('aria-label','Aplicação e fontes · '+x.title);
  el('p',d,x.description);
  el('small',d,x.id+' · '+x.section);
  link(el('p',d),x.source,'Microsoft · EN-US');
  if(x.localSource)link(el('p',d),x.localSource,'Microsoft · PT-BR');
  if(engine.related(x.id).length)el('h3',d,'Tarefas relacionadas');
  for(const r of engine.related(x.id)){
    el('button',d,r.title).onclick=()=>{
      $('group').value='';$('query').value=r.title;render();$('query').focus();
    };
  }
}
function lesson(card,x){
  if(x.views){
    const mode=$('view').value;
    el('p',card,x.views[mode]||x.goal);
  }else el('p',card,x.goal);
  el('pre',card,x.code);
  el('p',card,x.check);
  if(x.source)link(el('p',card),x.source,'Consultar referência');
  if(!x.question)return;
  const entry=el('input',el('label',card,x.question));
  entry.inputMode='numeric';
  const reply=el('p',card);reply.setAttribute('role','status');
  const check=el('button',card,'Conferir resposta');check.setAttribute('aria-label','Conferir resposta · '+x.title);check.onclick=()=>{
    reply.textContent=entry.value.trim()===x.answer?'Correto.':'Revise os critérios e tente novamente.';
  };
}
function categories(){
  const group=$('group');group.replaceChildren(new Option('Todas',''));
  const names=db[$('product').value].filter(x=>x.active===true).map(x=>x.category);
  for(const n of [...new Set(names)].sort())group.add(new Option(n,n));
}
function render(){
  const q=$('query').value.trim(), kind=$('product').value, cat=$('group').value;
  const excel=kind==='excel',lang=$('locale').value.startsWith('pt')?'pt-BR':'en-US';
  $('profile').hidden=!excel;
  $('note').textContent=excel?'O idioma e o teclado podem alterar a função das teclas. As variantes são documentais. Confirme o contexto no aplicativo.':'Conteúdo experimental para dados fictícios. O código é exibido como texto e não é executado.';
  const rows=excel?engine.find(q,lang,cat):db[kind].filter(x=>x.active===true&&(!cat||cat===x.category)&&normalize([x.title,x.goal,x.category,...x.aliases].join(' ')).includes(normalize(q)));
  if($('view').value==='familiar')rows.sort((a,b)=>a.category.localeCompare(b.category,'pt-BR'));
  $('list').replaceChildren();
  $('count').textContent=rows.length?rows.length+' resultado(s)':'Nenhum resultado. Tente outro termo ou limpe os filtros.';
  for(const x of rows){
    const card=el('article',$('list'));card.dataset.id=x.id;
    el('small',card,x.category);el('h2',card,x.title);
    if(excel)shortcut(card,x,lang);else lesson(card,x);
  }
}
function clearFilters(){$('query').value='';categories();render()}
$('product').onchange=clearFilters;
$('reset').onclick=()=>{clearFilters();$('query').focus()};
$('query').oninput=render;
for(const id of ['locale','view','group'])$(id).onchange=render;
clearFilters();
