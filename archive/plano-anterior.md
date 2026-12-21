# Efetuar Excel | Plano de homologação e evolução

Base [0a49564](https://github.com/IndiciumFIN/indicium360/tree/0a49564364ad25583c36a22abfc2edcc78b0c7df) • 20/12/2026 • Publicação bloqueada

O MVP localiza atalhos ativos do Excel Desktop para Windows. A intenção ajuda a pesquisa e o cadastro fornece a combinação. Os pacotes de conhecimento, protótipos, exemplos e fontes originais continuam preservados. Python, fórmulas, cursos e Power Query ficam fora do aceite do MVP.

## Sequência proposta

| Marco | Entregas | Saída |
|---|---|---|
| Cadastro e busca | E01–E03 | Conferir fontes e corrigir inativos em paralelo antes de revisar o contexto |
| G1 e G2 | E04–E05 | Decisão documental e piloto de 37 casos reais |
| G3 e G4 | E06–E07 | 146 casos nativos e 146 cruzados com aprovação separada |
| Experiência e empacotamento | E08–E09 | Em paralelo com os testes após E03 |
| Publicação | E10 | Aprovação após G4, acessibilidade e recuperação |
| Expansão | E11–E12 | Decisões de produto separadas após o MVP |

Reservar os dois ambientes e definir datas antes do piloto. E01 usa interface PT-BR e teclado ABNT2. E02 usa EN-US e US. Para G4, inverter os teclados. Identificar separadamente versão do Excel, layout, idioma da aplicação, estado da célula, tecla, resultado e ambiente. O Excel permanece o alvo de homologação.

## Registros ativos

A pasta [registros](gestao/registros) contém a matriz documental, fontes, microtarefas, apontamentos, casos e decisões. Registrar mudanças por PR. Os 11 apontamentos abrangem dez IDs. O 030 tem duas ocorrências. Os seis casos do relatório de integridade já estão representados. Resolver divergências entre fontes e comportamento observado sem apagar a fonte. A lista G2 cresceu de 30 casos básicos e cinco contextuais para 37 com dois ensaios Ctrl+F5 (061). Comparar atualização de consulta e restauração da janela. Nenhum ensaio real foi declarado executado.

Atualizar Status funcional com PENDENTE, PASSOU, FALHOU ou BLOQUEADO. Resultados exigem executor, versão, observação, referência de evidência e SHA-256. Conferir o arquivo e o hash na revisão. Para G3 e G4 gerar matrizes distintas a partir dos 73 IDs por ambiente antes da execução e anexar relatórios ao registro do gate. Aprovação exige decisão explícita do revisor responsável. O validador verifica campos e sequência, sem substituir a revisão de conteúdo.

## Migração

Em [origem](gestao/origem), três retratos JSON preservam as grades, nomes de abas, valores e fórmulas como texto, com hash da planilha original. As 20 abas continham 6.543 células preenchidas (2.190, 1.984 e 2.369 por versão). Não representam controles ativos. Estilos e formatação condicional ficam nos arquivos do commit de origem. Os painéis históricos permanecem congelados. Consultar contagens atuais pelo comando abaixo.

```sh
python3 gestao/validar.py
sha256sum -c SHA256SUMS
```

Para reproduzir as buscas, extrair o ZIP do MVP em mvp e o atomizado em atom fora da árvore versionada. Na raiz, com Node.js, ajustar os caminhos ao diretório temporário.

```sh
node tests/efx.cjs mvp/excel-shortcuts-mvp-v0.9.html mvp/search-test-queries-v0.9.json
node tests/efx.cjs atom/site/excel-shortcuts-audit-v1.0.0.html mvp/search-test-queries-v0.9.json
```

Na base, as 20 consultas passaram por versão e os dois termos negativos retornaram zero cartões. As 73 simulações de inatividade falharam em ambas as versões. O script imprime o diagnóstico com elementos simulados. O navegador e o Excel Desktop exigem testes separados.

## Responsabilidade e decisão

O [registro de entregas](gestao/entregas.json) define prioridade, responsável proposto por função, dependências, objetivo e critério verificável de cada item. P0 desbloqueia o núcleo, P1 condiciona a primeira liberação e P2 é expansão sujeita a decisão. Em cada revisão, registrar responsável efetivo, prazo acordado, impedimento e próxima ação. Usar PENDENTE, EM_CURSO, BLOQUEADO ou CONCLUIDO. Conclusão exige evidência vinculada e dependências completas. Os totais medem apenas o plano de trabalho.

Executar o validador em cada PR. Vincular teste, revisão, versão e decisão aos itens alterados. Usar dados sintéticos e manter evidências identificáveis fora do repositório público. Revisar bloqueios semanalmente e a cada entrega. Se houver regressão, suspender a publicação, preservar evidências, restaurar a última versão aprovada e repetir os testes afetados. Se não houver versão aprovada, manter o produto indisponível. Para desfazer a migração ou o planejamento, reverter o commit por PR na mesma branch.
