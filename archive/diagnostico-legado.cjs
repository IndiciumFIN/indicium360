const fs=require('fs'),vm=require('vm'),html=fs.readFileSync(process.argv[2],'utf8'),cases=JSON.parse(fs.readFileSync(process.argv[3]));
let cards=[],document={getElementById:()=>({appendChild:b=>cards.push(b),append:b=>cards.push(b)}),createElement:()=>({addEventListener(){}})};
let ctx=vm.createContext({document});vm.runInContext(html.slice(html.indexOf('const DATA='),html.indexOf('function openShortcut'))+';this.data=DATA;this.input=q',ctx);
function run(q){cards=[];ctx.input.value=q;ctx.search();let x=ctx.data.find(x=>cards[0]?.innerHTML.includes('>'+x.title_pt_br+'<'));return [q,cards.length,x?.id,x?.keys_display,x?.action_ref]}
const rows=cases.map(t=>run(t.query));console.log('regressao',cases.filter((t,i)=>rows[i][4]===t.expected_action_ref).length);
for(let q of ['zzqx77891','Ctrl+A','Ctrl+B','Ctrl+S','F4','Ctrl+F5','Ctrl+Alt+ZZZ','selecionar tudo']) console.log(run(q).slice(0,4).join('|'));
let n=0;for(let x of ctx.data){x.governance.status='INACTIVE';run(x.keys_display);if(cards.some(b=>b.innerHTML.includes('>'+x.title_pt_br+'<'))) n++;x.governance.status='ACTIVE'}console.log('inativos exibidos',n)
