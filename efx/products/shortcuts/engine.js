'use strict';
const normalize=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9+`'"=:; -]/g,' ').replace(/\s+/g,' ').trim();
const intentMap=[
 ['colar valor',['colar valores','paste special','colar especial']],
 ['fixar',['fixar célula','travar célula','referência absoluta','f4']],
 ['filtro',['filtro','autofiltro','filtrar dados']],
 ['editar celula',['editar célula','entrar na célula','f2']],
 ['fim dos dados',['ir até o fim dos dados','última célula preenchida','navegar base grande']],
 ['soma',['autosoma','soma rápida','inserir soma']],
 ['power query',['power query','editor power query']],
 ['atualizar tudo',['atualizar todos os dados','refresh all']],
 ['quebra linha',['nova linha na célula','quebra linha célula']],
 ['selecionar coluna',['selecionar coluna','coluna inteira']],
 ['selecionar linha',['selecionar linha','linha inteira']],
 ['mostrar formulas',['mostrar fórmulas','ver fórmulas']]
];
function score(row,query){
 const x={keys_display:row.us,title_pt_br:row.title,description_pt_br:row.description,aliases_pt_br:row.aliases};
 const nq=normalize(query), hay=normalize([x.keys_display,x.title_pt_br,x.description_pt_br,...x.aliases_pt_br].join(' '));
 if(!nq) return 1;
 let s=0;if(hay.includes(nq))s+=20;
 nq.split(' ').filter(w=>w.length>1).forEach(w=>{if(hay.includes(w))s+=3});
 if(normalize(x.keys_display)===nq.replace(/ /g,''))s+=40;
 intentMap.forEach(([trigger,adds])=>{if(nq.includes(normalize(trigger)))adds.forEach(a=>{if(hay.includes(normalize(a)))s+=7})});
 return s;
}

function createEngine(items){
  const live=()=>items.filter(x=>x.active===true);
  const get=id=>live().find(x=>x.id===id);
  function related(id){
    return (get(id)?.related || []).map(get).filter(Boolean);
  }
  function find(input='',lang='pt-BR',category=''){
    const query=input.trim().slice(0,160);
    const combo=query.toLowerCase().replaceAll(' ','');
    const key=/^(ctrl\+|shift\+|alt\+|f\d+$|esc$|delete$|pageup$|pagedown$)/.test(combo);
    const rank=x=>{
      if(!query)return 1;
      if(!normalize(query))return 0;
      if(key){
        if(lang==='pt-BR' && x.pt?.toLowerCase()===combo)return 120;
        return x.us.toLowerCase()===combo?100:0;
      }
      return score(x,query);
    };
    return live().filter(x=>!category||x.category===category)
      .map(x=>[x,rank(x)]).filter(([,s])=>s>0).sort((a,b)=>b[1]-a[1]).map(([x])=>x);
  }
  return {get,find,related};
}
if(typeof module!=='undefined')module.exports=createEngine;
