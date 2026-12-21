const $=id=>document.getElementById(id);
const entries=new Map();
let dirty=false;
const current=()=>batches[$('batch').value][Number($('case').value)];
function progress(){
 const active=batches[$('batch').value];
 const pending=active.filter(x=>!entries.has(x['Caso ID'])).length;
 $('progress').textContent=(active.length-pending)+' de '+active.length+' registros no lote · '+entries.size+' de 346 no total';
 $('next').disabled=pending===0;
}
function show(){
 progress();
 const r=current();
 $('info').textContent=[r['Ambiente'],r['Ação'],'Tecla documental · '+r['Referência documental'],r.Contexto,...(notes[r["Atalho ID"]] || r.Riscos)].join('\n');
 $('result').value='';$('note').value='';$('file').value='';
 $('save').disabled=entries.has(r['Caso ID']);
 $('state').textContent=(entries.size+' de 346 registrados nesta sessão. ')+($('save').disabled?'Este caso já foi registrado.':'');
}
function selectBatch(){
 $('case').replaceChildren();
 batches[$('batch').value].forEach((r,i)=>$('case').add(new Option(r['Caso ID']+' · '+r['Ação'],i)));
 show();
}
for(const [k,v] of Object.entries(batches))$('batch').add(new Option(k+' · '+v[0].Ambiente+' · '+v.length+' casos',k));
$('batch').onchange=selectBatch;$('case').onchange=show;selectBatch();
$('save').onclick=async()=>{
 const x=current(),id=x['Caso ID'],f=$('file').files[0];
 const data={...x,Executor:$('who').value.trim(),'Versão/build':$('build').value.trim(),
  'Resultado observado':$('note').value.trim(),'Status funcional':$('result').value};
 if(!data.Executor||!data['Versão/build']||!data['Resultado observado']||!data['Status funcional']||!f?.size||f.size>20971520){
   $('state').textContent='Preencha todos os campos e escolha um arquivo válido.';return;
 }
 if(entries.has(id))return;
 for(const k of ['batch','case','next','restore','save','export','file','who','build','result','note'])$(k).disabled=true;
 try{
  const digest=await crypto.subtle.digest('SHA-256',await f.arrayBuffer());
  if(current()!==x||entries.has(id))return;
  data.SHA256=Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('');
  data['Arquivo evidência']=id+(f.name.match(/\.[a-z0-9]{1,10}$/i)?.[0]||'');
  entries.set(id,data);dirty=true;
  $('state').textContent=entries.size+' registrado(s). Guarde o anexo como '+data['Arquivo evidência']+' e exporte a sessão.';
 }catch{
  $('state').textContent='Falha ao calcular o hash local. Nenhum resultado gravado.';
 }finally{
  for(const k of ['batch','case','restore','export','file','who','build','result','note'])$(k).disabled=false;
  $('save').disabled=entries.has(id);progress();
 }
};
$('export').onclick=()=>{
 if(!entries.size){$('state').textContent='Registre um ensaio antes de exportar.';return}
 const a=document.createElement('a');
 const url=URL.createObjectURL(new Blob([JSON.stringify([...entries.values()],null,2)],{type:'application/json'}));
 a.href=url;a.download='EFX-sessao-'+Date.now()+'.json';a.click();dirty=false;
 setTimeout(()=>URL.revokeObjectURL(url),2000);
};
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=true}});
$('next').onclick=()=>{
 const batch=batches[$('batch').value];
 for(let n=1;n<=batch.length;n++){
  const i=(Number($('case').value)+n)%batch.length;
  if(!entries.has(batch[i]['Caso ID'])){
   $('case').value=String(i);show();$('case').focus();return;
  }
 }
};
const fields=['Executor','Versão/build','Resultado observado','Status funcional','Arquivo evidência','SHA256'];
function loadSession(rows){
 if(!Array.isArray(rows)||!rows.length||rows.length>346)throw Error();
 const cases=new Map(Object.values(batches).flat().map(x=>[x['Caso ID'],x]));
 const fresh=new Map();
 for(const r of rows){
  const id=r['Caso ID'],expected=cases.get(id);
  if(!expected||entries.has(id)||fresh.has(id))throw Error();
  for(const k of Object.keys(expected)){
   if(!fields.includes(k)&&JSON.stringify(r[k])!==JSON.stringify(expected[k]))throw Error();
  }
  if(fields.some(k=>typeof r[k]!=='string'||!r[k].trim()))throw Error();
  if(!['PASSOU','FALHOU','BLOQUEADO'].includes(r['Status funcional'])||
    !/^[0-9a-f]{64}$/.test(r.SHA256)||
    !new RegExp('^'+id+'([.][a-z0-9]{1,10})?$','i').test(r['Arquivo evidência']))throw Error();
  fresh.set(id,{...expected,...Object.fromEntries(fields.map(k=>[k,r[k]]))});
 }
 for(const [id,r] of fresh)entries.set(id,r);
 return fresh.size;
}
$('restore').onchange=async()=>{
 const f=$('restore').files[0];if(!f)return;
 try{
  if(f.size>4000000)throw Error();
  const count=loadSession(JSON.parse(await f.text()));
  $('restored').textContent=count+' registro(s) retomado(s). Confira os anexos separadamente.';
  show();
 }catch{
  $('restored').textContent='Importação recusada. Verifique o formato, o lote e casos repetidos. Nenhum registro importado.';
 }finally{$('restore').value=''}
};
