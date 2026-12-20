# Indicium360 | Recuperação e evolução

Base [d9c82fb](https://github.com/IndiciumFIN/indicium360/tree/d9c82fbb1199ea3cdd743d277d6193fa4d00f5f9) • 20/12/2026 • Homologação bloqueada

O objetivo do núcleo é produzir demonstrações e indicadores rastreáveis por empresa, período, conta e versão. O sistema documentado usa Flask, SQLAlchemy, SQLite de desenvolvimento e React. O acervo financeiro contém 37 arquivos. Onze guardam o mesmo erro 500, identificados no [inventário](INVENTARIO.tsv). A especificação e o relatório de 17/08/2025 divergem sobre a conclusão do cadastro e da importação. Confirmar cada função pelo fluxo executável.

## Sequência proposta

| Marco | Entregas | Condição de saída |
|---|---|---|
| Recuperação | I01–I03 | Origem por arquivo, instalação limpa, separação entre empresas e retorno ao estado anterior demonstrados |
| Entrada de dados | I04–I06 | Uma carga válida e uma rejeitada por formato, sem mistura de períodos nem gravação parcial |
| Núcleo | I07–I10 | BP e DRE conciliados antes dos indicadores e demais demonstrações. I08 e I09 podem avançar juntos |
| Decisão de uso | I11 | Aceite independente por regra e versão. Sem liberação automática |
| Expansões | I12–I18 | Validar demanda, viabilidade e critérios de cada sistema antes de autorizar implementação |

FINSys, INDSys e ControlSys formam a primeira entrega. Os outros dez sistemas da visão histórica estão no roteiro posterior, sem presunção de código existente. Avaliar arquitetura em nuvem e idiomas por expansão. Definir capacidade e datas após inventariar as fontes em I01.

## Evidência inicial e regressão

Os arquivos App.jsx e CadastroEmpresas.jsx já continham o erro no [upload inicial examinado](https://github.com/IndiciumFIN/indicium360/commit/d1241d29c34ac16c877b44b95fdf809f73453590). Para cada ausência, comparar versões anteriores, anexos e backups antes de reimplementar. Manter cópias originais no histórico e distinguir recuperação de código novo.

Execute na raiz com Python 3.10 ou superior.

```sh
python3 gestao/validar.py
python3 tests/indicium.py sistema-contabil-financeiro/backend/analises.py
```

O segundo comando reproduz a classe isolada. Com ativo circulante 200, não circulante 900, passivo circulante 100 e não circulante 300, as quatro ordens produziram 3,00, 9,00, 0,67 e 2,00. O valor esperado é 2,00 nas quatro. Dentro dos 900, adotar realizável a longo prazo de 100. Liquidez geral esperada (200 + 100) / (100 + 300) = 0,75. O código obteve 11,00. [Referência de cálculo](https://www.tcm.go.gov.br/escolatcm/wp-content/uploads/2018/02/M%C3%B3dulo-7-An%C3%A1lise-das-Demonstra%C3%A7%C3%B5es-Cont%C3%A1beis-C%C3%A9lio-novo.pdf#page=41).

Em analises.py, revisar linhas 187, 286, 294 e 301–302. Em dre.py, desfazer a simplificação da linha 34. Em dfc.py, o método direto devolve falha explícita. Na revisão contábil, documentar jurisdição, entidade, período de referência, texto oficial aplicável, regra, exceções e caso de teste. A reprodução diagnóstica não executa a aplicação completa.

## Responsabilidade e decisão

O [registro de entregas](gestao/entregas.json) define prioridade, responsável proposto por função, dependências, objetivo e critério verificável de cada item. P0 desbloqueia o núcleo, P1 condiciona a primeira liberação e P2 é expansão sujeita a decisão. Em cada revisão, registrar responsável efetivo, prazo acordado, impedimento e próxima ação. Usar PENDENTE, EM_CURSO, BLOQUEADO ou CONCLUIDO. Conclusão exige evidência vinculada e dependências completas. Os totais medem apenas o plano de trabalho.

Executar o validador em cada PR. Vincular teste, revisão, versão e decisão aos itens alterados. Usar dados sintéticos e manter evidências identificáveis fora do repositório público. Revisar bloqueios semanalmente e a cada entrega. Se houver regressão, suspender a publicação, preservar evidências, restaurar a última versão aprovada e repetir os testes afetados. Se não houver versão aprovada, manter o produto indisponível. Para desfazer a migração ou o planejamento, reverter o commit por PR na mesma branch.
