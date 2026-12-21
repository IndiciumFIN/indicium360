# Python aplicado a Finanças — Core Catalog v1.0.0

## Objetivo

Transformar recursos Python em respostas rápidas para problemas recorrentes de profissionais de finanças. A unidade editorial é a **tarefa financeira**, não a biblioteca.

## Regra de origem

- `CORE_EXTRACTED`: o símbolo Python está presente nos arquivos fornecidos.
- `FINANCE_EXTENSION`: backlog proposto; não é tratado como extraído do inventário atual.
- A aplicabilidade financeira é conteúdo editorial e deve passar por revisão antes da publicação.

## Como a página deve responder

1. **O que você quer fazer?** Ex.: “calcular variação mês contra mês”.
2. **Comando recomendado** Ex.: `itertools.pairwise`.
3. **Código mínimo copiável**.
4. **Quando usar / quando não usar**.
5. **Controle de validação** para evitar erro silencioso.
6. **Ponte com Excel** quando fizer sentido.

## Primeiros casos canônicos

### `json`

#### Carregar parâmetros financeiros de um arquivo JSON — `FIN-PY-JSON-LOAD-001`

Transforma um arquivo de configuração em dados que o Python consegue usar.

**Pergunta de busca:** Carregar parâmetros financeiros de um arquivo JSON

**Aplicação:** Ler taxas de câmbio de cenário, Carregar metas, limites e parâmetros de orçamento, Separar configuração de lógica.

```python
import json
from pathlib import Path

with Path("premissas.json").open("r", encoding="utf-8") as f:
    premissas = json.load(f)

taxa_cambio = premissas["taxa_cambio"]
```

**Validação:** Comparar contagem de registros e totais de controle antes/depois.

**Ponte com Excel:** Equivale a separar uma aba de premissas da lógica principal.

#### Exportar resultado financeiro auditável em JSON — `FIN-PY-JSON-DUMP-002`

Salva um dicionário/lista em um arquivo estruturado.

**Pergunta de busca:** Exportar resultado financeiro auditável em JSON

**Aplicação:** Salvar resumo de conciliação, Registrar métricas de fechamento, Gerar artefato intermediário.

```python
import json
from pathlib import Path

resultado = {"periodo": "2026-09", "receita": 1250000.0, "status": "validado"}
with Path("resultado.json").open("w", encoding="utf-8") as f:
    json.dump(resultado, f, indent=2, ensure_ascii=False)
```

**Validação:** Reler o JSON gerado; Comparar totais com a fonte

### `os`

#### Inventariar arquivos do fechamento financeiro — `FIN-PY-OS-WALK-003`

Percorre uma pasta e todas as subpastas, devolvendo o que existe em cada nível.

**Pergunta de busca:** Inventariar arquivos do fechamento financeiro

**Aplicação:** Inventário de suportes do fechamento, Localizar arquivos de múltiplas áreas, Checar presença de evidências.

```python
import os

for pasta, subpastas, arquivos in os.walk(r"C:\Fechamento"):
    for nome in arquivos:
        print(os.path.join(pasta, nome))
```

**Validação:** Comparar quantidade com expectativa; Registrar raiz pesquisada

#### Ler configuração financeira por variável de ambiente — `FIN-PY-OS-GETENV-004`

Busca um valor configurado no sistema sem precisar editar o script.

**Pergunta de busca:** Ler configuração financeira por variável de ambiente

**Aplicação:** Definir pasta por ambiente, Selecionar TEST/HML/PROD, Evitar caminho fixo no código.

```python
import os

pasta_entrada = os.getenv("FIN_INPUT_DIR", r"C:\Finance\Input")
ambiente = os.getenv("FIN_ENV", "TEST")
```

**Validação:** Verificar se variável obrigatória está preenchida; Registrar ambiente utilizado

#### Criar estrutura padronizada de saídas financeiras — `FIN-PY-OS-MAKEDIRS-005`

Cria a pasta final e, se necessário, as pastas intermediárias.

**Pergunta de busca:** Criar estrutura padronizada de saídas financeiras

**Aplicação:** Separar outputs por período, Criar pasta para evidências, Preparar execução automatizada.

```python
import os

os.makedirs(r"C:\Finance\Output\2026-09\reconciliacao", exist_ok=True)
```

**Validação:** Confirmar caminho absoluto; Verificar existência após criação

### `pathlib`

#### Localizar arquivos financeiros por padrão em subpastas — `FIN-PY-PATH-RGLOB-006`

Procura arquivos inclusive dentro das subpastas usando um padrão como *.xlsx.

**Pergunta de busca:** Localizar arquivos financeiros por padrão em subpastas

**Aplicação:** Encontrar planilhas Excel, Localizar arquivos de um período, Montar fila de processamento.

```python
from pathlib import Path

arquivos = list(Path(r"C:\Finance\Input").rglob("*.xlsx"))
for arquivo in arquivos:
    print(arquivo)
```

**Validação:** Validar quantidade encontrada; Exibir amostra dos caminhos antes de processar

#### Medir tamanho e data de modificação de arquivos de suporte — `FIN-PY-PATH-STAT-007`

Lê metadados do arquivo sem abrir seu conteúdo.

**Pergunta de busca:** Medir tamanho e data de modificação de arquivos de suporte

**Aplicação:** Detectar arquivo vazio, Comparar horário de atualização, Inventariar evidências.

```python
from pathlib import Path
from datetime import datetime

p = Path("relatorio.xlsx")
info = p.stat()
print(info.st_size)
print(datetime.fromtimestamp(info.st_mtime))
```

**Validação:** Não interpretar mtime como prova de autoria; Registrar timezone quando relevante

### `re`

#### Extrair códigos financeiros de textos com expressão regular — `FIN-PY-RE-FINDALL-008`

Procura todas as ocorrências que atendem a um padrão.

**Pergunta de busca:** Extrair códigos financeiros de textos com expressão regular

**Aplicação:** Extrair centro de custo, Extrair número de projeto, Extrair identificador de lote.

```python
import re

texto = "CC-1042 | Projeto PRJ-8821 | CC-1050"
centros = re.findall(r"CC-\d{4}", texto)
print(centros)
```

**Validação:** Testar falsos positivos e falsos negativos; Versionar o padrão regex

#### Padronizar descrições e remover ruído textual — `FIN-PY-RE-SUB-009`

Substitui partes do texto que casam com um padrão.

**Pergunta de busca:** Padronizar descrições e remover ruído textual

**Aplicação:** Reduzir espaços duplicados, Remover caracteres padronizados, Preparar descrições para matching.

```python
import re

descricao = "NF  00123 / Fornecedor-X"
limpa = re.sub(r"\s+", " ", descricao).strip()
print(limpa)
```

**Validação:** Comparar amostras antes/depois; Checar se números relevantes não foram removidos

### `unicodedata`

#### Normalizar nomes de fornecedores para comparação — `FIN-PY-UNICODE-010`

Cria uma representação mais uniforme do texto para comparação.

**Pergunta de busca:** Normalizar nomes de fornecedores para comparação

**Aplicação:** Comparar fornecedores, Deduplicar cadastros para análise, Normalizar chaves textuais.

```python
import unicodedata

def normalizar(texto):
    base = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in base if not unicodedata.combining(c)).casefold()

print(normalizar("São José Serviços"))
```

**Validação:** Revisar colisões entre nomes distintos que virem a mesma chave

**Limitações:** Normalização textual não prova identidade jurídica da contraparte.

### `datetime`

#### Converter datas ISO de relatórios em objetos de data — `FIN-PY-DATE-FROMISO-011`

Converte uma data escrita no padrão ISO em um objeto próprio para cálculos.

**Pergunta de busca:** Converter datas ISO de relatórios em objetos de data

**Aplicação:** Vencimentos, Períodos de forecast, Datas de contratos.

```python
from datetime import date

vencimento = date.fromisoformat("2026-09-30")
print(vencimento.year, vencimento.month)
```

**Validação:** Rejeitar datas inválidas; Não assumir formato local diferente de ISO

#### Calcular dias até o vencimento ou atraso — `FIN-PY-DATE-DIFF-012`

Subtrair duas datas devolve um intervalo; .days entrega a quantidade de dias corridos.

**Pergunta de busca:** Calcular dias até o vencimento ou atraso

**Aplicação:** Aging simples, Dias até vencimento, Dias de atraso.

```python
from datetime import date

referencia = date(2026, 9, 20)
vencimento = date(2026, 9, 30)
dias = (vencimento - referencia).days
print(dias)
```

**Validação:** Documentar data de referência; Validar timezone quando usar datetime

**Limitações:** Dias corridos não equivalem a dias úteis; feriados exigem calendário próprio.

### `collections`

#### Contar ocorrências por categoria financeira — `FIN-PY-COUNTER-013`

É um dicionário especializado em contar quantas vezes cada item aparece.

**Pergunta de busca:** Contar ocorrências por categoria financeira

**Aplicação:** Top categorias por ocorrência, Motivos de rejeição, Erros recorrentes.

```python
from collections import Counter

categorias = ["viagem","software","software","frete","software","viagem"]
freq = Counter(categorias)
print(freq.most_common())
```

**Validação:** Distinguir frequência de valor financeiro; mais ocorrências não significa maior impacto monetário

#### Agregar valores por centro de custo sem inicialização manual — `FIN-PY-DEFAULTDICT-014`

Cria automaticamente o valor inicial quando uma chave ainda não existe.

**Pergunta de busca:** Agregar valores por centro de custo sem inicialização manual

**Aplicação:** Total por centro de custo, Total por conta, Total por unidade.

```python
from collections import defaultdict

totais = defaultdict(float)
movimentos = [("CC10", 120.0), ("CC20", 70.0), ("CC10", 30.0)]

for cc, valor in movimentos:
    totais[cc] += valor

print(dict(totais))
```

**Validação:** Reconciliar soma dos grupos com soma total da origem

#### Criar estrutura leve para pares chave-valor financeiros — `FIN-PY-NAMEDTUPLE-031`

É uma tupla com nomes para cada posição.

**Pergunta de busca:** Criar estrutura leve para pares chave-valor financeiros

**Aplicação:** Saldo por conta, Par período-valor, Resumo de KPI.

```python
from collections import namedtuple

Saldo = namedtuple("Saldo", ["conta", "valor"])
item = Saldo("Caixa", 150000.0)
print(item.conta, item.valor)
```

**Validação:** Comparar contagem de registros e totais de controle antes/depois.

#### Combinar camadas de premissas sem copiar dicionários — `FIN-PY-CHAINMAP-037`

Procura primeiro no dicionário de maior prioridade e depois nos demais.

**Pergunta de busca:** Combinar camadas de premissas sem copiar dicionários

**Aplicação:** Base + cenário, Configuração local + padrão, Override temporário.

```python
from collections import ChainMap

padrao = {"fx": 5.0, "inflacao": 0.04}
cenario = {"fx": 5.2}
premissas = ChainMap(cenario, padrao)

print(premissas["fx"], premissas["inflacao"])
```

**Validação:** Documentar ordem de precedência

### `itertools`

#### Construir saldo acumulado de caixa — `FIN-PY-ACCUMULATE-015`

Vai somando cada valor ao que veio antes, criando uma série acumulada.

**Pergunta de busca:** Construir saldo acumulado de caixa

**Aplicação:** Saldo diário projetado, Cash burn acumulado, Evolução de posição.

```python
from itertools import accumulate

fluxos = [100000, -25000, -12000, 45000]
saldos = list(accumulate(fluxos, initial=500000))
print(saldos)
```

**Validação:** Saldo final = saldo inicial + soma dos fluxos

#### Calcular variação entre períodos consecutivos — `FIN-PY-PAIRWISE-016`

Cria pares sobrepostos: período 1–2, 2–3, 3–4.

**Pergunta de busca:** Calcular variação entre períodos consecutivos

**Aplicação:** Variação mês contra mês, Mudança de saldo, Delta sequencial.

```python
from itertools import pairwise

receitas = [100, 110, 105, 130]
variacoes = [(atual - anterior) for anterior, atual in pairwise(receitas)]
print(variacoes)
```

**Validação:** Garantir ordem cronológica e denominador diferente de zero para percentuais

#### Processar registros financeiros em lotes — `FIN-PY-BATCHED-017`

Quebra uma sequência grande em grupos de tamanho definido.

**Pergunta de busca:** Processar registros financeiros em lotes

**Aplicação:** Processar IDs em lotes, Gerar arquivos menores, Controlar tamanho de requisições futuras.

```python
from itertools import batched

ids = list(range(1, 1001))
for lote in batched(ids, 100):
    print(len(lote))
```

**Validação:** Registrar quantidade total e soma das quantidades por lote

#### Gerar grade de cenários preço × volume × câmbio — `FIN-PY-PRODUCT-018`

Combina cada valor de uma lista com todos os valores das demais.

**Pergunta de busca:** Gerar grade de cenários preço × volume × câmbio

**Aplicação:** Sensibilidade preço-volume, Cenários de câmbio, Stress simples de premissas.

```python
from itertools import product

precos = [90, 100, 110]
volumes = [900, 1000, 1100]
fx = [4.8, 5.0, 5.2]

cenarios = list(product(precos, volumes, fx))
print(len(cenarios))
```

**Validação:** Validar número esperado de cenários pelo produto das cardinalidades

**Limitações:** Não atribui probabilidades nem substitui modelo financeiro validado.

#### Agrupar registros consecutivos por chave — `FIN-PY-GROUPBY-019`

Cria grupos apenas quando valores iguais ficam juntos; por isso a ordenação é essencial.

**Pergunta de busca:** Agrupar registros consecutivos por chave

**Aplicação:** Resumo por centro de custo, Resumo por entidade, Blocos por categoria.

```python
from itertools import groupby

dados = sorted([("CC20", 30), ("CC10", 10), ("CC10", 20)], key=lambda x: x[0])
for cc, grupo in groupby(dados, key=lambda x: x[0]):
    valores = [v for _, v in grupo]
    print(cc, sum(valores))
```

**Validação:** Ordenar explicitamente antes de agrupar; Reconciliar total

#### Alinhar listas financeiras de comprimentos diferentes para inspeção — `FIN-PY-ZIPLONGEST-038`

Pareia posições e continua até terminar a lista mais longa.

**Pergunta de busca:** Alinhar listas financeiras de comprimentos diferentes para inspeção

**Aplicação:** Comparação posicional exploratória, Detectar sobra ao final, Checar listas já ordenadas e alinhadas.

```python
from itertools import zip_longest

erp = ["A100", "A200", "A300"]
banco = ["A100", "A300"]

for a, b in zip_longest(erp, banco, fillvalue="<ausente>"):
    print(a, b)
```

**Validação:** Comparar contagem de registros e totais de controle antes/depois.

**Limitações:** Alinhamento posicional não substitui join por identificador.

### `statistics`

#### Calcular média de uma série financeira — `FIN-PY-STATS-MEAN-020`

Calcula a soma dos valores dividida pela quantidade.

**Pergunta de busca:** Calcular média de uma série financeira

**Aplicação:** Ticket médio, Margem média, Despesa média.

```python
from statistics import mean

margens = [0.21, 0.19, 0.24, 0.22]
print(mean(margens))
```

**Validação:** Verificar valores ausentes/erros antes do cálculo

**Limitações:** A média pode ser distorcida por outliers.

#### Calcular mediana para reduzir efeito de outliers — `FIN-PY-STATS-MEDIAN-021`

Retorna o valor central da série ordenada.

**Pergunta de busca:** Calcular mediana para reduzir efeito de outliers

**Aplicação:** Valor típico de pagamentos, Prazo típico, Despesa típica.

```python
from statistics import median

pagamentos = [95, 100, 102, 104, 5000]
print(median(pagamentos))
```

**Validação:** Explicitar unidade e população analisada

#### Medir dispersão de resultados financeiros — `FIN-PY-STATS-STDEV-022`

Mostra o grau de dispersão dos valores em torno da média.

**Pergunta de busca:** Medir dispersão de resultados financeiros

**Aplicação:** Volatilidade descritiva, Variação de margem, Dispersão de forecast errors.

```python
from statistics import stdev

retornos = [0.01, -0.005, 0.015, 0.002, 0.009]
print(stdev(retornos))
```

**Validação:** Definir se o cálculo deve ser amostral ou populacional

**Limitações:** Desvio-padrão isolado não mede todos os tipos de risco.

#### Calcular quantis para faixas de análise — `FIN-PY-STATS-QUANT-023`

Divide a distribuição em partes com quantidades aproximadamente semelhantes de observações.

**Pergunta de busca:** Calcular quantis para faixas de análise

**Aplicação:** Quartis de despesas, Faixas de fornecedores, Threshold exploratório de anomalias.

```python
from statistics import quantiles

valores = [10, 12, 13, 15, 18, 20, 25, 30, 50]
q1, q2, q3 = quantiles(valores, n=4)
print(q1, q2, q3)
```

**Validação:** Não tratar quantil como limite normativo sem regra aprovada

**Limitações:** Amostras pequenas podem produzir cortes pouco estáveis.

#### Calcular correlação entre duas séries — `FIN-PY-STATS-CORR-024`

Produz um número que resume o quanto duas séries variam linearmente juntas.

**Pergunta de busca:** Calcular correlação entre duas séries

**Aplicação:** Volume × receita, Preço × margem, Indicador operacional × custo.

```python
from statistics import correlation

volume = [100, 110, 120, 130, 140]
receita = [1000, 1080, 1210, 1290, 1420]
print(correlation(volume, receita))
```

**Validação:** Garantir alinhamento temporal e mesma quantidade de observações

**Limitações:** Correlação não estabelece causalidade.; Resultados podem ser dominados por outliers ou tendências comuns.

#### Estimar regressão linear simples para análise exploratória — `FIN-PY-STATS-REG-025`

Encontra a linha reta que melhor resume a relação entre x e y.

**Pergunta de busca:** Estimar regressão linear simples para análise exploratória

**Aplicação:** Custo variável exploratório, Receita por volume, Sensibilidade linear.

```python
from statistics import linear_regression

volume = [100, 110, 120, 130, 140]
custo = [500, 530, 565, 600, 640]
modelo = linear_regression(volume, custo)
print(modelo.slope, modelo.intercept)
```

**Validação:** Não usar coeficientes para decisão material sem validação estatística e de negócio

**Limitações:** É regressão linear simples; não cobre múltiplos drivers, heterocedasticidade ou diagnóstico completo.

### `random`

#### Simular premissa triangular para cenários exploratórios — `FIN-PY-RANDOM-TRI-026`

Gera valores aleatórios concentrados em torno de um valor mais provável dentro de limites.

**Pergunta de busca:** Simular premissa triangular para cenários exploratórios

**Aplicação:** Preço simulado, Prazo estimado, Premissa de custo.

```python
from random import Random

rng = Random(42)
amostras = [rng.triangular(90, 120, 100) for _ in range(10)]
print(amostras)
```

**Validação:** Registrar seed e parâmetros; Executar testes de sensibilidade

**Limitações:** Pseudoaleatoriedade e distribuição escolhida não representam automaticamente o comportamento real.; Não é motor de risco validado.

### `dataclasses`

#### Modelar um registro financeiro com estrutura explícita — `FIN-PY-DATACLASS-027`

Cria classes focadas em armazenar dados com menos código repetitivo.

**Pergunta de busca:** Modelar um registro financeiro com estrutura explícita

**Aplicação:** Objeto de título, Objeto de lançamento, Objeto de cenário.

```python
from dataclasses import dataclass
from datetime import date

@dataclass(frozen=True)
class Titulo:
    id: str
    vencimento: date
    valor: float
```

**Validação:** Não usar float para regras de precisão monetária sem política explícita

**Limitações:** O material atual não inclui Decimal; precisão monetária deve ser tratada na extensão financeira.

#### Converter objeto financeiro estruturado em dicionário — `FIN-PY-ASDICT-028`

Transforma um objeto dataclass em um dicionário comum.

**Pergunta de busca:** Converter objeto financeiro estruturado em dicionário

**Aplicação:** Preparar JSON, Criar log estruturado, Montar payload local.

```python
from dataclasses import asdict, dataclass

@dataclass
class KPI:
    nome: str
    valor: float

registro = asdict(KPI("margem", 0.23))
print(registro)
```

**Validação:** Revisar campos sensíveis antes de serializar

### `enum`

#### Padronizar status de conciliação — `FIN-PY-ENUM-029`

Cria uma lista controlada de valores permitidos.

**Pergunta de busca:** Padronizar status de conciliação

**Aplicação:** Status de conciliação, Status de aprovação, Estado de pipeline.

```python
from enum import StrEnum

class Status(StrEnum):
    PENDENTE = "pendente"
    CONCILIADO = "conciliado"
    EXCECAO = "excecao" 
```

**Validação:** Controlar alterações na lista de estados

### `typing`

#### Definir contrato de dados para um lançamento financeiro — `FIN-PY-TYPEDDICT-030`

Descreve a forma esperada de um dicionário para reduzir ambiguidades.

**Pergunta de busca:** Definir contrato de dados para um lançamento financeiro

**Aplicação:** Contrato de entrada, Contrato entre funções, Revisão de estrutura.

```python
from typing import TypedDict

class Lancamento(TypedDict):
    conta: str
    centro_custo: str
    valor: float
```

**Validação:** Comparar contagem de registros e totais de controle antes/depois.

**Limitações:** TypedDict não valida os dados em runtime sozinho.

### `string`

#### Gerar resumo financeiro textual a partir de template — `FIN-PY-TEMPLATE-032`

Substitui marcadores nomeados por valores.

**Pergunta de busca:** Gerar resumo financeiro textual a partir de template

**Aplicação:** Resumo de fechamento, Linha de console, Mensagem interna padronizada.

```python
from string import Template

modelo = Template("Período: $periodo | Receita: $receita | EBITDA: $ebitda")
texto = modelo.substitute(periodo="2026-09", receita="1.250.000", ebitda="210.000")
print(texto)
```

**Validação:** Escapar/revisar conteúdo quando o texto for para canal externo

### `textwrap`

#### Formatar explicações financeiras longas no terminal — `FIN-PY-TEXTWRAP-033`

Quebra um texto longo em linhas de largura controlada.

**Pergunta de busca:** Formatar explicações financeiras longas no terminal

**Aplicação:** Resumo de exceção, Explicação de variação, Mensagens de validação.

```python
from textwrap import fill

texto = "A variação do OPEX decorre principalmente de software, viagens e serviços profissionais."
print(fill(texto, width=60))
```

**Validação:** Comparar contagem de registros e totais de controle antes/depois.

### `sys`

#### Registrar qual interpretador Python executou o processo — `FIN-PY-SYS-EXEC-034`

Mostra qual Python está realmente executando o script.

**Pergunta de busca:** Registrar qual interpretador Python executou o processo

**Aplicação:** Evidência de runtime, Diagnóstico de divergência entre máquinas, Cabeçalho de log.

```python
import sys
print(sys.executable)
print(sys.version)
```

**Validação:** Registrar também versão do script e parâmetros

### `contextlib`

#### Criar contexto controlado para uma etapa financeira — `FIN-PY-CONTEXT-035`

Permite envolver um bloco de código com ações garantidas antes e depois.

**Pergunta de busca:** Criar contexto controlado para uma etapa financeira

**Aplicação:** Marcar etapas de execução, Controlar recursos, Gerar trilha básica.

```python
from contextlib import contextmanager
from datetime import datetime

@contextmanager
def etapa(nome):
    inicio = datetime.now()
    print("INICIO", nome, inicio.isoformat())
    try:
        yield
    finally:
        print("FIM", nome, datetime.now().isoformat())

with etapa("conciliacao"):
    total = sum([10, 20, 30])
```

**Validação:** Não suprimir exceções financeiras silenciosamente

### `functools`

#### Evitar recomputar regra determinística repetida — `FIN-PY-CACHE-036`

Guarda resultados anteriores para reutilizar quando a mesma entrada aparecer novamente.

**Pergunta de busca:** Evitar recomputar regra determinística repetida

**Aplicação:** Mapeamento repetido, Classificação determinística, Cálculo auxiliar caro.

```python
from functools import lru_cache

@lru_cache(maxsize=256)
def regra_classificacao(codigo):
    return codigo[:2]

print(regra_classificacao("AB1234"))
```

**Validação:** Invalidar/reiniciar cache quando regras ou referências mudarem

**Limitações:** Não usar para dados mutáveis ou dependentes de fonte externa sem estratégia de invalidação.

## Extensões P0 recomendadas para uma biblioteca financeira completa

Os arquivos atuais são um núcleo de Python geral. Para cobrir o trabalho diário de finanças, a próxima onda deve adicionar como camada separada:

- `csv` para arquivos delimitados;
- `decimal` para precisão monetária explícita;
- `openpyxl` / `xlsxwriter` para Excel;
- `pandas` / `polars` para joins, groupby, pivot e tratamento tabular;
- `sqlite3` / `duckdb` para consultas e joins locais;
- `hashlib`, `shutil`, `zipfile`, `logging`, `subprocess` para integridade e automação;
- `pyarrow` para Parquet/Arrow;
- `pydantic` para contratos e validação de dados.

Esses itens são **propostas de FINANCE_EXTENSION**, não evidência de que já existam no inventário anexado.

## Status de validação

- Objetos gerados: **38**
- Validação contra o JSON Schema: **PASS**