# AUD-R15 — Restrições técnicas e aceite independente

Data: 2026-12-24. Política de engenharia, não certificação normativa.

## Referências
- NIST SP 800-218 v1.1, PO.1, PW.5, PW.8: https://csrc.nist.gov/pubs/sp/800/218/final — requisitos, verificações e testes rastreáveis.
- WCAG 2.2: https://www.w3.org/TR/WCAG/ e metodologia https://www.w3.org/TR/WCAG-EM/ — combinar avaliação automatizada e humana; não declarar conformidade integral sem evidência.
- Microsoft, atalhos: https://support.microsoft.com/en-us/accessibility/excel/keyboard-shortcuts-in-excel — referência US não garante equivalência ABNT2.
- Microsoft, Power Query: https://support.microsoft.com/en-us/excel/about-power-query-in-excel e https://support.microsoft.com/en-us/excel/set-a-locale-or-region-for-data-power-query — registrar versão, runtime e locale.
- LGPD, arts. 6, 46 e 49: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm — minimização, segurança e governança quando houver dados pessoais.

## Critério de restrição
Registrar atividade, operação específica impedida, pré-requisito objetivo, evidência da ausência ou falha, alternativa tentada e condição de resolução. Ausência de homologação não impede preparação, testes independentes ou correções. Ausência de evidência não equivale a falha nem a aprovação. Não presumir que ambiente esteja indisponível sem sondagem.

| Atividades | Restrição legítima | Trabalho independente |
|---|---|---|
| E05–E07 | Excel Desktop, build, idioma, layout e sessão verificáveis para ensaio nativo | Roteiros, fixtures, automação e ensaios independentes |
| A-E08-02/03/04 | Tecnologia assistiva para avaliação específica; falha observada para correção específica | Axe, contraste, viewport, zoom, teclado e regressões |
| A-E10-01 | Base legal e decisão antes de telemetria pessoal | Projeto local sem coleta externa |
| A-E10-03 | Snapshot identificável para restauração e medição | Ensaio isolado com baseline técnico |
| A-E10-04 | Evidência aprovada para matriz oficial | Matriz candidata com estados desconhecidos explícitos |
| A-E11-01/02 | Direitos para distribuição; Excel nativo para resultado funcional | Exemplos próprios sintéticos e cálculo de referência |
| A-E12-02/03/04 | Independência para parecer independente; logs Windows para equivalência | Revisão técnica, testes CI e projeções independentes |

## Limites
G1–G4 e release.py permanecem controles de distribuição. A classificação AUD-R14 não comprova execução de 346 ensaios reais. Não preencher campos humanos ou resultados sem evidência. Separar preparação, resultado técnico e aceite. A matriz de entregas ainda contém estados formais BLOQUEADO; não confundir com bloqueio global de engenharia. Dependências entre verticais e atividades mistas devem ser revistas individualmente. A aprovação do mantenedor não equivale a revisão independente. CI e inventário integral ainda não verificados nesta revisão.
