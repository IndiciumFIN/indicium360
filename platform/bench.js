const $=id=>document.getElementById(id);
const entries=new Map();
let dirty=false;
const current=()=>batches[$('batch').value][Number($('case').value)];
function show(){
 const r=current();
 $('info').textContent=[r['Ambiente'],r['Ação'],'Tecla documental · '+r['Referência documental'],r.Contexto,...r.Riscos].join('\n');
 $('result').value='';$('note').value='';$('file').value='';
 $('save').disabled=entries.has(r['Caso ID']);
 $('state').textContent=(entries.size+' de 329 registrados nesta sessão. ')+($('save').disabled?'Este caso já foi registrado.':'');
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
 $('save').disabled=true;
 try{
  const digest=await crypto.subtle.digest('SHA-256',await f.arrayBuffer());
  if(current()!==x||entries.has(id))return;
  data.SHA256=Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('');
  data['Arquivo evidência']=id+(f.name.match(/\.[a-z0-9]{1,10}$/i)?.[0]||'');
  entries.set(id,data);dirty=true;
  $('state').textContent=entries.size+' registrado(s). Guarde o anexo como '+data['Arquivo evidência']+' e exporte a sessão.';
 }catch{
  $('state').textContent='Falha ao calcular o hash local. Nenhum resultado gravado.';
  $('save').disabled=false;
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
