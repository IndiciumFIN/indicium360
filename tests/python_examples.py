"""Semantic regression of the reviewed original examples with synthetic local inputs."""
import hashlib,json,sys,tempfile,subprocess,os
from pathlib import Path

catalog=Path('products/python/finance_python_core_catalog.v1.0.0.json')
if hashlib.sha256(catalog.read_bytes()).hexdigest()!='3de9bcc9ec25f7bc1d96311a09785ff8c6d3059897404ddceefe7d0ef7e9b4d8':
    raise SystemExit('Requires reviewed snapshot')
items=json.loads(catalog.read_text(encoding='utf8'))['items']
checks={
    'FIN-PY-JSON-LOAD-001': 'taxa_cambio == 5.1',
    'FIN-PY-JSON-DUMP-002': 'json.loads(Path("resultado.json").read_text()) == {"periodo":"2026-09","receita":1250000,"status":"validado"}',
    'FIN-PY-OS-WALK-003': "out == [str(_root/'Fechamento'/'sub'/'base.csv')]",
    'FIN-PY-OS-GETENV-004': "pasta_entrada == str(_root/'Finance'/'Input') and ambiente == 'QA'",
    'FIN-PY-OS-MAKEDIRS-005': "(_root/'Finance'/'Output'/'2026-09'/'reconciliacao').is_dir()",
    'FIN-PY-PATH-RGLOB-006': "out == [str(_root/'Finance'/'Input'/'mock.xlsx')]",
    'FIN-PY-PATH-STAT-007': 'out == ["21",str(datetime.fromtimestamp(1700000000))]',
    'FIN-PY-RE-FINDALL-008': 'centros == ["CC-1042","CC-1050"]',
    'FIN-PY-RE-SUB-009': 'limpa == "NF 00123 / Fornecedor-X"',
    'FIN-PY-UNICODE-010': 'out == ["sao jose servicos"] and normalizar("AÇÃO") == "acao"',
    'FIN-PY-DATE-FROMISO-011': 'out == ["2026 9"]',
    'FIN-PY-DATE-DIFF-012': 'dias == 10',
    'FIN-PY-COUNTER-013': 'freq.most_common() == [("software",3),("viagem",2),("frete",1)]',
    'FIN-PY-DEFAULTDICT-014': 'dict(totais) == {"CC10":150,"CC20":70}',
    'FIN-PY-ACCUMULATE-015': 'saldos == [500000,600000,575000,563000,608000]',
    'FIN-PY-PAIRWISE-016': 'variacoes == [10,-5,25]',
    'FIN-PY-BATCHED-017': 'out == ["100"]*10',
    'FIN-PY-PRODUCT-018': 'len(set(cenarios)) == len(cenarios) == 27 and cenarios[0] == (90,900,4.8) and cenarios[-1] == (110,1100,5.2)',
    'FIN-PY-GROUPBY-019': 'out == ["CC10 30","CC20 30"]',
    'FIN-PY-STATS-MEAN-020': 'close(float(out[0]),0.215)',
    'FIN-PY-STATS-MEDIAN-021': 'out == ["102"]',
    'FIN-PY-STATS-STDEV-022': 'close(float(out[0]),0.007791020472313)',
    'FIN-PY-STATS-QUANT-023': 'list(map(float,out[0].split())) == [12.5,18,27.5]',
    'FIN-PY-STATS-CORR-024': 'close(float(out[0]),0.996615895540124)',
    'FIN-PY-STATS-REG-025': 'close(modelo.slope,3.5) and close(modelo.intercept,147)',
    'FIN-PY-RANDOM-TRI-026': 'len(amostras)==10 and all(90<=n<=120 for n in amostras) and close(amostras[0],105.2913653,abs_tol=1e-6)',
    'FIN-PY-DATACLASS-027': 'Titulo.__dataclass_params__.frozen and Titulo("A",date(2026,1,1),12).valor == 12',
    'FIN-PY-ASDICT-028': 'registro == {"nome":"margem","valor":0.23}',
    'FIN-PY-ENUM-029': '[s.value for s in Status] == ["pendente","conciliado","excecao"]',
    'FIN-PY-TYPEDDICT-030': 'Lancamento.__required_keys__ == {"conta","centro_custo","valor"}',
    'FIN-PY-NAMEDTUPLE-031': 'tuple(item) == ("Caixa",150000)',
    'FIN-PY-TEMPLATE-032': 'texto == "Período: 2026-09 | Receita: 1.250.000 | EBITDA: 210.000"',
    'FIN-PY-TEXTWRAP-033': '" ".join(out) == texto and len(out)>1 and max(map(len,out))<=60',
    'FIN-PY-SYS-EXEC-034': 'out[0] == sys.executable and out[1:] == sys.version.splitlines()',
    'FIN-PY-CONTEXT-035': 'total == 60 and len(out)==2 and out[0].startswith("INICIO conciliacao ") and out[1].startswith("FIM conciliacao ")',
    'FIN-PY-CACHE-036': 'out == ["AB"] and regra_classificacao("AB1234")=="AB" and regra_classificacao.cache_info().hits==1',
    'FIN-PY-CHAINMAP-037': 'out == ["5.2 0.04"] and padrao["fx"]==5',
    'FIN-PY-ZIPLONGEST-038': 'out == ["A100 A100","A200 A300","A300 <ausente>"]',
}
if len(checks)!=len(items) or set(checks)!={x['canonical_id'] for x in items}:
    raise ValueError("Missing semantic checks")
for x in items:
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        (root/'premissas.json').write_text('{"taxa_cambio":5.1}')
        (root/'relatorio.xlsx').write_bytes(b'fixture-for-stat-only')
        inputs=root/'Finance'/'Input'
        closing=root/'Fechamento'
        output=root/'Finance'/'Output'/'2026-09'/'reconciliacao'
        inputs.mkdir(parents=True)
        (inputs/'mock.xlsx').touch()
        (inputs/'ignore.csv').touch()
        (closing/'sub').mkdir(parents=True)
        (closing/'sub'/'base.csv').touch()
        os.utime(root/'relatorio.xlsx',(1700000000,1700000000))
        key=x['canonical_id']
        example=x['python']['code_example']
        expected=checks[key]
        for literal,target in [(r'C:\Finance\Input',inputs),(r'C:\Fechamento',closing),
                               (r'C:\Finance\Output\2026-09\reconciliacao',output)]:
            example=example.replace('r"'+literal+'"',repr(str(target.relative_to(root))))
        if 'C:' in example:
            raise ValueError('Unmapped drive path')
        code=("import io,sys\nsys.stdout=io.StringIO()\n"+example+
              "\nout=sys.stdout.getvalue().splitlines()\nfrom math import isclose as close\nfrom pathlib import Path\n_root=Path()\n"+
              "if not ("+expected+"): raise AssertionError('Unexpected result')\n")
        p=subprocess.run([sys.executable,'-IS','-c',code],cwd=root,
                         env={**{k:os.environ[k] for k in ('SystemRoot','WINDIR','TEMP','TMP') if k in os.environ},'FIN_ENV':'QA','TZ':'UTC'},capture_output=True,timeout=4)
        if p.returncode:
            raise RuntimeError((key,p.stderr[-300:]))
print(len(items),'semantic checks passed with synthetic inputs')
