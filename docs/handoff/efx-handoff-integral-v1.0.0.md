# Handoff técnico integral — EFX / Indicium360
Versão 1.0.1 | Revisão 26/12/2026 | Baseline histórica preservada; consultar atualização operacional ao final.
Repositório IndiciumFIN/indicium360. GO desenvolvimento; NO-GO publicação definitiva; HOLD homologação e exclusão.
## Governança
Mantenedor único; aprovação do mantenedor não equivale a auditoria independente. Automatizar execução, correções determinísticas, testes, reconciliação, evidências e registers. Sem execução operacional manual ou dependência de agentes externos de IA. Preservar main; ChuchuBeleza candidata; test/efx-pilots operacional anterior. Alterações sensíveis, exclusão, publicação definitiva e homologação exigem autorização explícita. Novas EXECs somente após verificar duplicidade e sequência; preservar histórico e critérios de aceite.
## Branches
| Branch | Ahead main | Behind main | Exclusivos frente candidata | Pendência |
|---|---:|---:|---:|---|
| main |0|0|—|Preservar baseline e requisitos|
| ChuchuBeleza |690|0|0|Motor central e certificação|
| test/efx-pilots |593|0|0|Reconciliar alterações e automações dependentes|
| claude/efx-m02 |622|0|4|Reconciliar seis artefatos: workflow, orchestrator, quatro registers|
| claude/efx-fixes-main |1|0|1|Sete artefatos frontend, manifestos e checksums|
| auto/efx/governanca-register |101|69|101|Governança e registros históricos|
| auto/efx/a-e12-01-limitacoes |19|69|19|Limitações e soluções|
| efx |16|69|16|Recuperação histórica|
| indicium360 |1|69|1|Conteúdo exclusivo e dependências|
| plano/efx-controle-atividades-r7 |13|69|13|Controles históricos|
| plano/efx-homologacao |9|69|9|Requisitos de homologação|
| plano/efx-testes-nativos |12|69|12|Testes nativos e aceite|
| plano/indicium360-recuperacao |3|69|3|Artefatos recuperáveis|
| revert-3-plano/efx-controle-atividades-r7 |17|69|17|Auditar reversões|
14 branches, 10 com commits exclusivos frente candidata na tabela; 9 divergentes da main. Commits podem se sobrepor e não equivalem a funcionalidades ausentes. Comparações API limitadas a 300 arquivos; usar árvores Git completas, SHAs fixados, hashes, ancestralidade e equivalência semântica. Destinações PRESERVE, INTEGRATE, EQUIVALENT, SUPERSEDED, QUARANTINE, HOLD, RETIRE_ELIGIBLE. Sem exclusão automática.
## Execution Ledger
v0.161.2: 51 itens, 13 MERGED (050–062), 14 PARCIAL, 24 PLANEJADO; 38 abertas versus contador 42, delta 4. MERGED não comprova homologação.
| EXEC (prefixo EXEC-000) | Escopo | Estado |
|---|---|---|
|047|CI metamodelo e falhas|PARCIAL|
|048|Histórico 001–015|PARCIAL|
|049|Histórico 016–045|PARCIAL|
|063|Fundação governança|PARCIAL|
|064|Qualidade técnica funcional|PARCIAL|
|065|Relacionamentos normativos|PARCIAL|
|066|Integridade arquitetural|PARCIAL|
|067|Integridade contínua|PARCIAL|
|068|Auditoria homologação|PLANEJADO|
|069|Reconciliação inventários|PLANEJADO|
|070|Duplicidades|PLANEJADO|
|071|Artefatos sem vínculos|PLANEJADO|
|072|Obsoletos|PLANEJADO|
|073|Divergências registers|PLANEJADO|
|074|Atividades e entregáveis|PLANEJADO|
|075|Gate completude|PLANEJADO|
|076|Política novas atividades|PARCIAL|
|077|Auditoria consolidada|PLANEJADO|
|078|Segregação identidades|PLANEJADO|
|079|Auditor independente|PLANEJADO|
|080|Autenticação pareceres|PLANEJADO|
|081|Publicação condicionada|PLANEJADO|
|082|Auditoria pós-publicação|PLANEJADO|
|083|Segurança homologação|PLANEJADO|
|084|60 propostas normativas|PLANEJADO|
|085|Licenças e fontes REG-30|PLANEJADO|
|086|Aplicabilidade vigência cobertura|PLANEJADO|
|087|Metamodelo e contratos normativos|PLANEJADO|
|088|Catálogo Python SHA256 proveniência|PLANEJADO|
|089|Restauração Git namespaces|PARCIAL|
|090|Inventário orquestrador kernel|PARCIAL|
|091|Reconciliação automática registers|PARCIAL|
|092|Identidades versões aliases|PLANEJADO|
|093|Validação referencial contratos|PLANEJADO|
|094|Descoberta scripts testes workflows|PARCIAL|
|095|Dependências checkpoints invalidação|PARCIAL|
|096|Contratos executor/auditor|PLANEJADO|
|097|Publicação e auditoria pós-commit|PLANEJADO|
## 18 frentes funcionais
15 parciais, 2 candidatas, 1 pendente; 0 certificadas no checkpoint. A01 EXEC×executor×critérios; A02 correções determinísticas; A03 integração seletiva; A04 contadores; A05 transações e estados; A06 DAG; A07 checkpoints persistentes; A08 retries seletivos; A09 invalidação transitiva; A10 testes específicos por EXEC; A11 ausência de perdas; A12 fechamento macrolotes; A13 encadeamento ondas; A14 auditoria pós-integração; A15 rollback; A16 progresso; A17 desempenho/custos; A18 certificação branches. A08 pendente, A09/A15 candidatas, demais parciais. Revalidar classificação.
EPIC issue #5: 22 AUTs, 120 requisitos. AUT01 baseline,02 governança,03 arquitetura,04 inventário,05 metadados,06 normalização,07 classificação,08 dependências,09 destinação,10 motor,11 orquestração,12 IA (reconciliar com execução determinística),13 testes,14 certificação,15 segurança,16 resiliência,17 observabilidade,18 Actions,19 homologação,20 operação,21 branches temporárias,22 PRs empilhadas. Mapear AUTs × frentes × EXECs, sem duplicar.
## Reuso obrigatório
.github/workflows/efx-m02.yml; tools/execution/orchestrator.py; tools/m02/{m02_run,consolidation_ci,selective_plan}.py; tools/program/{program_run,ci_impact}.py; tools/program/validate_workflows.rb; validators/dependency_fingerprints.py.
Funções: branch_inventory, reconciliation_diagnostics, candidate_remaining_patch, register_candidates, materialize_candidate_batch, stage_candidate_batch, verify_published_batch, dependency_diagnostics, candidate_closure_criteria, validate_functional_evidence_batch, validate_candidate_review_structure, candidate_restore_snapshot, consolidate_candidates, resolve_dependency_impact, transitive_fingerprints, stage_reconciliation, retirement_queue. Qualificar semântica; diagnóstico não é execução funcional.
## Arquitetura proposta
tools/efx como camada de integração (não duplicar): discovery, reconciliation, planner, executor, validation, certification, transactions, checkpoints, recovery, reporting, tests, __main__.py.
Interface proposta, ainda não certificada: python -B -m tools.efx --all --resume; subcomandos audit/reconcile/execute/certify/finalize --all.
Revisão de governança de 26/12/2026 (EXEC-000067 e EXEC-000094). PT16 foi substituído pela integração de A01–A18 no efx-m02.yml. Proibida a criação de workflows. Os três legados são chamados apenas pelo central e permanecem congelados. Nenhum novo agendamento ou executor nos legados. O motor operacional usa somente ChuchuBeleza e exclui main de comparações. Ante divergência de escopo, manter HOLD explícito.
    
Padrão v1.2.0 do workflow `WF-01-Central` em `.github/workflows/efx-m02.yml`
- ID do job `WF_01_JOB_001_governance_validation` e nome `JOB_001-EXEC_000094_governance_validation`. O número de três dígitos é único e estável. O sufixo deve coincidir e a execução corresponde a `EXEC-000094` no Ledger.
- ID da etapa `JOB_001_exec_000094_act_020` e nome `JOB_001_exec_000094_act_020 - Validate kernel policy and EXEC bindings`. Preservar o número do job e da execução em cada etapa. Fixar actions por SHA, declarar dependências, validar no kernel tools/efx e incluir teste de regressão e evidência.
- PRs destinados à ChuchuBeleza executam validações de leitura com SHA, número do PR, run e tentativa. O fluxo de publicação permanece bloqueado até auditoria autenticada e autorização.
## Macrolotes
ML01 reconciliar 14 branches e destinar diferenças; ML02 executar 38 EXECs elegíveis; ML03 implementar e testar 18 automações; ML04 certificar recuperação, integridade e transações; ML05 integrar CI mestre e encerramento técnico. Todos P0. Cada entrega inclui código, testes, contratos, evidências e atualização automática.
## Registros
registers/execution/r.e.execution-ledger.register.json
registers/work-status/r.w.artifact-work-status.register.json
planning/p.m.master-plan.plan.json
registers/r.r.register-reconciliation.register.json
audit/au.r.control-reuse-assessment.report.json
Artifact Work Status baseline v0.119.0: 507 artefatos × 8 estágios = 4056. Inventário DONE507; classificação CANDIDATE507; revisão PARTIAL1/PENDING506; pilotos CANDIDATE507; normativo, contratos, conclusão técnica, aprovação humana PENDING507 cada. Total DONE507, candidatos/parciais1015, pendentes2534. 12,5% estágios formais, não progresso global. Reconciliar diretórios, camadas, packages, tecnologias, scripts, testes, workflows, contratos, metamodelos, dicionários, normas, commits, issues, PRs e dependências. Transações idempotentes, proveniência e fingerprints.
## Pendências técnicas
PT01 delta4 contador; PT02 escopo artefatos×árvore; PT03 diagnósticos sem fechamento; PT04 checkpoint corrente; PT05 retomada persistente; PT06 propagação da árvore candidata; PT07 evidências específicas; PT08 autenticação pareceres; PT09 testes nativos Excel (346 previstos); PT10 dependências dinâmicas; PT11 classificação; PT12 aliases semânticos; PT13 licenças e fontes; PT14 backup externo/restauração; PT15 redundância; PT16 entrada única no efx-m02.yml; PT17 divisão operacional; PT18 desativação branches; PT19 segurança publicação; PT20 fechamento macrolotes; PT21 reuso evidências entre commits; PT22 impacto incremental; PT23 120 requisitos; PT24 ZIPs candidatos. PTs são referências, não novas EXECs.
## Insumos
EFX_Dossie_001_049_v0.1.0.zip; EFX_Dossie_050_097_v0.1.0.zip; EFX_EXEC38_Candidato_v0.1.0.zip; EFX_Candidato_27_Atividades_v0.1.0.zip; EFX_M01_L09_v0.1.0.zip; EFX_M02_L09_v0.1.0.zip; EFX_M02_CORR01 a CORR07 v0.1.0; EFX_Consolidacao_Candidata_v0.2.0.zip. Localizar, verificar integridade, disponibilidade e aproveitamento real antes de integrar.
## CI de referência
https://github.com/IndiciumFIN/indicium360/actions/runs/51759675243
SHA 89c2ca16526917bf70b312547a86c609ab0cb6b6. 3/3 jobs PASS: inventário/testes/consolidação, integridade evidências, transação controlada. 141+18=159 testes; 38 DIAGNOSTIC_PASS_NOT_CLOSED, 38 HOLD, 8 lotes, delta4. Não equivale a certificação.
Automações programadas: monitoramento ChuchuBeleza horário minuto04; execução contínua test/efx-pilots horário minuto35. Reconciliar dependências e checkpoints antes de redirecionar.
## Gates globais
G01 14/14 branches inventariadas; G02 100% commits destinados; G03 equivalência/integração comprovada; G04 18/18 automações; G05 120/120 requisitos reconciliados; G06 38/38 EXECs resolvidas ou HOLD justificado (HOLD não é conclusão); G07 delta zero; G08 registers consistentes; G09 artefatos reconciliados; G10 zero duplicidades injustificadas; G11 testes obrigatórios PASS; G12 nativos aplicáveis PASS; G13 segurança PASS; G14 rollback PASS; G15 ausência perdas; G16 pós-integração PASS; G17 evidências rastreáveis; G18 zero bloqueios técnicos automatizáveis; G19 homologação separada; G20 desativação certificada e autorizada.
## Ordem de continuidade
Atualizar baseline e consultar últimos CIs/artefatos; auditar controles existentes; recuperar ZIPs; reconciliar todas as branches sem merge indiscriminado; implementar motor central e workflows; executar critérios funcionais por EXEC; atualizar registers transacionalmente; testar regressão, segurança, contratos, Excel, recuperação e ausência de perdas; publicar código e testes na ChuchuBeleza com SHAs e links; reportar pendências e HOLD externos; continuar atividades elegíveis sem esperar bloqueios independentes. Não fabricar evidências, alterar critérios para aprovação, modificar main ou declarar homologação automática.
## Limitações
Consolidação textual do handoff da conversa, não transcrição literal nem auditoria atual. Baselines precisam ser revalidadas; disponibilidade ZIPs não confirmada; nenhuma conclusão funcional inferida. Visão estratégica complementar: docs/strategy/indicium360-efx-potencial-estrategico-v1.0.0.md.

## Nomes e autorização no Actions — EXEC-000094

O mantenedor autorizou em 26/12/2026 a migração inicial dos quatro arquivos existentes. Apenas efx-m02.yml recebe novas automações. Os três auxiliares permanecem congelados por hash e usam workflow_call. A política de nomes do Actions não altera os nomes físicos dos YAML, os arquivos internos dos pacotes ou os registros históricos.

- Usar números globais de job em sequência de 001 a 016, sem lacuna ou repetição. Acrescentar jobs no final do mestre com o próximo número global. Numerar as atividades de cada job a partir de 010 com incremento de 010. O validador informa as próximas posições sem reservá-las.
- Pacotes usam WF_01_JOB_NNN_exec_NNNNNN_art_NNN_tipo_run_tentativa, com job e execução do produtor. A chave de checkpoints inclui o SHA antes do run e da tentativa. A restauração é limitada ao mesmo SHA. Consumidores usam o nome exato gerado pelo produtor.
- Para uma proposta válida de nomes diferente da migração inicial, o kernel mostra as diferenças e o SHA-256 do manifesto. Conferir o diff completo e o resumo antes de autorizar. Só o titular IndiciumFIN, ID 226369191, pode escrever o comentário de aprovação no commit de referência https://github.com/IndiciumFIN/indicium360/commit/5ea50d5531b25a03826e74ff103aa11e1dff400b. Não delegar a postagem a um agente ou aplicativo.
- O comentário deve conter somente `EFX APPROVE NAMES <sha256>`, substituindo o marcador pelo resumo informado. Para revogar, usar `EFX REVOKE NAMES <sha256>` em novo comentário. Prevalece o comentário válido mais recente pelo ID. A próxima execução do CI consulta o GitHub. Erro, ausência ou divergência bloqueia a proposta. A aprovação abrange a configuração de nomes exata, sem permitir publicação, homologação ou criação de workflows.
- A verificação ocorre no CI. Proteção administrativa contra alteração do próprio validador e obrigatoriedade do check no GitHub dependem de controles externos ao repositório.

## EXEC-000094 — Matriz de revisão da automação e dos critérios de CI

Revisão de 26/12/2026 do [EPIC #5](https://github.com/IndiciumFIN/indicium360/issues/5), rascunho 0.2.0 de 21/12. Esta matriz representa o inventário daquele texto. Os grupos AUT-01 a AUT-22 e as frentes técnicas A01 a A18 se sobrepõem e não devem ser somados. A identificação abaixo preserva as 120 atividades originais. A versão do plano mestre permanece DRAFT_REOPENED_M01.

O kernel executa a verificação na etapa de governança antes do bloqueio operacional. Confere IDs, referências Git, critérios, executores e contratos. O resumo do run contém o diagnóstico por SHA. Para aceitar um requisito ainda é preciso comprovar o comportamento do controle, teste aplicável, resultado e evidência daquele requisito.

- REVIEW indica uma EXEC candidata à análise de duplicidade e um ponto inicial de inspeção. O vínculo não amplia o escopo nem comprova implementação.
- HOLD_MAPPING requer verificar outras origens e o registro canônico antes de propor nova EXEC. Para agentes de IA, confirmar a aplicabilidade ao motor determinístico.
- HOLD_POLICY impede ativar o modelo histórico de branches temporárias ou pilhas. Preservar análise de dependências e validação dos PRs elegíveis na única branch operacional.
- HOLD_AUTHORIZATION exige certificado de preservação, backup e autorização específica por branch.

### Pendências que exigem evidência adicional

| Política | Verificação ainda necessária |
|---|---|
| Retenção | Demonstrar snapshot anterior, retenção da última versão, excedentes de 15 dias, arquivo de seis meses, metadados e suspensão de descarte por legal hold. Não executar descarte automático. |
| Revisão | Evidenciar data da última revisão e cobertura de versões atuais, anteriores e arquivadas a cada sete dias. Critérios de revisão ainda aguardam definição pelo titular. |
| Aprovação | Proteger o validador fora do próprio conteúdo validado. O comentário para nomes não substitui o parecer autenticado antes e depois da publicação. |
| Artefatos | Rastrear gerador, validador, atualizador e reconciliador por tipo. Verificar exceções de nomes, consumidores, aplicabilidade, licenças e invalidação transitiva. |
| CI | Verificar por execução real os pacotes e consumidores, testes nativos elegíveis, reprocessamento seletivo, rollback, custos e resultados pós-integração. |
| Políticas históricas | A menção a consultas da main no plano antigo cede à regra operacional de isolamento. A matriz não autoriza novos workflows, branches ou nomes. |

### Inventário do EPIC

| Atividade | Requisito original | EXEC a revisar | Entrada para inspeção | Tratamento |
|---|---|---|---|---|
| AUT-01.01 | Inventariar arquitetura | EXEC-000094 | tools/program/program_run.py | REVIEW |
| AUT-01.02 | reconciliar branches e commits | EXEC-000069 | tools/m02/consolidation_ci.py | REVIEW |
| AUT-01.03 | identificar controles | EXEC-000094 | tools/program/program_run.py | REVIEW |
| AUT-01.04 | mapear lacunas e riscos | EXEC-000075 | tools/m02/closure_gate.py | REVIEW |
| AUT-01.05 | congelar baseline | EXEC-000090 | tools/m02/branch_census.py | REVIEW |
| AUT-02.01 | Formalizar mantenedor único | EXEC-000078 | tools/program/validate_workflows.rb | REVIEW |
| AUT-02.02 | matriz de autoridade | EXEC-000078 | tools/program/validate_workflows.rb | REVIEW |
| AUT-02.03 | limites de autonomia | EXEC-000078 | tools/efx/stages.py | REVIEW |
| AUT-02.04 | política de alterações | EXEC-000081 | tools/program/validate_workflows.rb | REVIEW |
| AUT-02.05 | critérios de aceite | EXEC-000075 | tools/efx/p0.py | REVIEW |
| AUT-03.01 | Componentes | EXEC-000066 | tools/program/program_run.py | REVIEW |
| AUT-03.02 | interfaces | EXEC-000096 | tools/program/program_run.py | REVIEW |
| AUT-03.03 | contratos de dados | EXEC-000093 | tools/m02/format_validation.py | REVIEW |
| AUT-03.04 | nomenclatura | EXEC-000094 | tools/program/validate_workflows.rb | REVIEW |
| AUT-03.05 | compatibilidade | EXEC-000066 | tools/execution/orchestrator.py | REVIEW |
| AUT-04.01 | Arquivos versionados | EXEC-000090 | tools/m02/tree_inventory.py | REVIEW |
| AUT-04.02 | diretórios e tipos | EXEC-000090 | tools/program/program_run.py | REVIEW |
| AUT-04.03 | hashes e tamanhos | EXEC-000090 | tools/m02/tree_inventory.py | REVIEW |
| AUT-04.04 | arquivos especiais | EXEC-000090 | tools/m02/tree_inventory.py | REVIEW |
| AUT-04.05 | reconciliação do universo | EXEC-000069 | tools/m02/loss_reconciliation.py | REVIEW |
| AUT-05.01 | Entidades e chaves | EXEC-000093 | tools/execution/orchestrator.py | REVIEW |
| AUT-05.02 | metadados obrigatórios | EXEC-000071 | tools/m02/ownership.py | REVIEW |
| AUT-05.03 | versionamento | EXEC-000092 | tools/efx/registers.py | REVIEW |
| AUT-05.04 | integridade referencial | EXEC-000093 | tools/execution/orchestrator.py | REVIEW |
| AUT-05.05 | registro inicial | EXEC-000091 | tools/efx/registers.py | REVIEW |
| AUT-06.01 | 1FN | - | - | HOLD_MAPPING |
| AUT-06.02 | 2FN/3FN | - | - | HOLD_MAPPING |
| AUT-06.03 | BCNF | - | - | HOLD_MAPPING |
| AUT-06.04 | 4FN/5FN | - | - | HOLD_MAPPING |
| AUT-06.05 | decomposição sem perda e preservação de dependências | - | - | HOLD_MAPPING |
| AUT-07.01 | Taxonomia | EXEC-000070 | tools/m02/artifact_classification.py | REVIEW |
| AUT-07.02 | classificação | EXEC-000070 | tools/m02/artifact_classification.py | REVIEW |
| AUT-07.03 | responsabilidades | EXEC-000063 | tools/m02/ownership.py | REVIEW |
| AUT-07.04 | duplicidades | EXEC-000070 | tools/m02/identity.py | REVIEW |
| AUT-07.05 | ambiguidades | EXEC-000092 | tools/m02/identity.py | REVIEW |
| AUT-08.01 | Produtores | EXEC-000095 | tools/m02/dependency_extraction.py | REVIEW |
| AUT-08.02 | consumidores | EXEC-000095 | tools/m02/dependency_extraction.py | REVIEW |
| AUT-08.03 | grafo | EXEC-000095 | tools/m02/dependency_graph.py | REVIEW |
| AUT-08.04 | ciclos e referências quebradas | EXEC-000095 | tools/m02/dependency_graph.py | REVIEW |
| AUT-08.05 | cobertura | EXEC-000094 | tools/program/program_run.py | REVIEW |
| AUT-09.01 | Caminhos canônicos | EXEC-000092 | tools/m02/disposition.py | REVIEW |
| AUT-09.02 | tratamentos | EXEC-000072 | tools/m02/disposition.py | REVIEW |
| AUT-09.03 | colisões | EXEC-000092 | tools/m02/identity.py | REVIEW |
| AUT-09.04 | simulação | EXEC-000091 | tools/m02/selective_plan.py | REVIEW |
| AUT-09.05 | reconciliação origem/destino | EXEC-000069 | tools/m02/loss_reconciliation.py | REVIEW |
| AUT-10.01 | CLI | EXEC-000067 | tools/efx/__main__.py | REVIEW |
| AUT-10.02 | dry-run | EXEC-000091 | tools/efx/registers.py | REVIEW |
| AUT-10.03 | aplicação controlada | EXEC-000081 | tools/execution/orchestrator.py | REVIEW |
| AUT-10.04 | checkpoints | EXEC-000095 | tools/efx/checkpoints.py | REVIEW |
| AUT-10.05 | idempotência | EXEC-000091 | tools/efx/registers.py | REVIEW |
| AUT-11.01 | Backlog | EXEC-000074 | tools/efx/stages.py | REVIEW |
| AUT-11.02 | máquina de estados | EXEC-000067 | tools/efx/p0.py | REVIEW |
| AUT-11.03 | dependências | EXEC-000095 | tools/efx/__main__.py | REVIEW |
| AUT-11.04 | seleção elegível | EXEC-000067 | tools/efx/p0.py | REVIEW |
| AUT-11.05 | encadeamento | EXEC-000067 | tools/efx/__main__.py | REVIEW |
| AUT-12.01 | Interface provedores | - | - | HOLD_MAPPING |
| AUT-12.02 | adaptador | - | - | HOLD_MAPPING |
| AUT-12.03 | escopo | - | - | HOLD_MAPPING |
| AUT-12.04 | validação de propostas | - | - | HOLD_MAPPING |
| AUT-12.05 | orçamento | - | - | HOLD_MAPPING |
| AUT-13.01 | Unitários | EXEC-000064 | tools/efx/test_p0.py | REVIEW |
| AUT-13.02 | negativos | EXEC-000083 | tools/efx/test_engine.py | REVIEW |
| AUT-13.03 | integração | EXEC-000094 | tools/efx/test_engine.py | REVIEW |
| AUT-13.04 | regressão | EXEC-000064 | tools/program/test_program_run.py | REVIEW |
| AUT-13.05 | Windows/Linux | - | - | HOLD_MAPPING |
| AUT-14.01 | Critérios por categoria | EXEC-000075 | tools/efx/p0.py | REVIEW |
| AUT-14.02 | resultados individuais | EXEC-000075 | tools/efx/p0.py | REVIEW |
| AUT-14.03 | evidências e versões | EXEC-000092 | tools/program/program_run.py | REVIEW |
| AUT-14.04 | invalidação | EXEC-000095 | tools/efx/checkpoints.py | REVIEW |
| AUT-14.05 | reconciliação | EXEC-000073 | tools/efx/registers.py | REVIEW |
| AUT-15.01 | Ameaças | - | - | HOLD_MAPPING |
| AUT-15.02 | privilégio mínimo | EXEC-000078 | tools/program/validate_workflows.rb | REVIEW |
| AUT-15.03 | credenciais | EXEC-000083 | tools/m02/secret_scan.py | REVIEW |
| AUT-15.04 | proteção políticas/workflows | EXEC-000078 | tools/program/validate_workflows.rb | REVIEW |
| AUT-15.05 | testes adversariais | EXEC-000083 | tools/efx/test_engine.py | REVIEW |
| AUT-16.01 | Falhas | EXEC-000067 | tools/efx/p0.py | REVIEW |
| AUT-16.02 | retentativas | EXEC-000067 | tools/efx/__main__.py | REVIEW |
| AUT-16.03 | recuperação | EXEC-000089 | tools/m02/branch_backup.py | REVIEW |
| AUT-16.04 | rollback | EXEC-000089 | tools/m02/branch_backup.py | REVIEW |
| AUT-16.05 | interrupções | EXEC-000067 | tools/efx/checkpoints.py | REVIEW |
| AUT-17.01 | Logs | EXEC-000067 | tools/efx/__main__.py | REVIEW |
| AUT-17.02 | métricas | EXEC-000067 | tools/program/ci_impact.py | REVIEW |
| AUT-17.03 | custos | - | - | HOLD_MAPPING |
| AUT-17.04 | alertas | EXEC-000067 | tools/efx/__main__.py | REVIEW |
| AUT-17.05 | progresso | EXEC-000074 | tools/program/program_run.py | REVIEW |
| AUT-18.01 | Workflows | EXEC-000094 | .github/workflows/efx-m02.yml | REVIEW |
| AUT-18.02 | gatilhos | EXEC-000094 | .github/workflows/efx-m02.yml | REVIEW |
| AUT-18.03 | concorrência | EXEC-000067 | .github/workflows/efx-m02.yml | REVIEW |
| AUT-18.04 | permissões/checks | EXEC-000078 | .github/workflows/efx-m02.yml | REVIEW |
| AUT-18.05 | homologação isolada | EXEC-000083 | .github/workflows/efx-m02.yml | REVIEW |
| AUT-19.01 | Ponta a ponta | EXEC-000077 | tools/efx/p0.py | REVIEW |
| AUT-19.02 | reexecução | EXEC-000077 | tools/efx/checkpoints.py | REVIEW |
| AUT-19.03 | falhas | EXEC-000083 | tools/efx/test_engine.py | REVIEW |
| AUT-19.04 | reconciliação final | EXEC-000073 | tools/efx/registers.py | REVIEW |
| AUT-19.05 | GO/NO-GO | EXEC-000068 | tools/m02/closure_gate.py | REVIEW |
| AUT-20.01 | Publicação homologada | EXEC-000097 | tools/execution/orchestrator.py | REVIEW |
| AUT-20.02 | ativação | EXEC-000081 | tools/efx/stages.py | REVIEW |
| AUT-20.03 | documentação | EXEC-000074 | tools/program/program_run.py | REVIEW |
| AUT-20.04 | manutenção | EXEC-000067 | tools/program/program_run.py | REVIEW |
| AUT-20.05 | encerramento | EXEC-000077 | tools/m02/closure_gate.py | REVIEW |
| AUT-21.01 | Inventário | EXEC-000069 | tools/m02/branch_census.py | REVIEW |
| AUT-21.02 | classificação | EXEC-000070 | tools/m02/artifact_classification.py | REVIEW |
| AUT-21.03 | criação | - | - | HOLD_POLICY |
| AUT-21.04 | escopo | EXEC-000069 | tools/m02/consolidation_ci.py | REVIEW |
| AUT-21.05 | integração | EXEC-000069 | tools/m02/selective_plan.py | REVIEW |
| AUT-21.06 | pós-merge | EXEC-000082 | tools/m02/loss_reconciliation.py | REVIEW |
| AUT-21.07 | registro | EXEC-000091 | tools/efx/registers.py | REVIEW |
| AUT-21.08 | exclusão | - | - | HOLD_AUTHORIZATION |
| AUT-21.09 | órfãs | EXEC-000072 | tools/m02/consolidation_ci.py | REVIEW |
| AUT-21.10 | homologação | EXEC-000077 | tools/m02/closure_gate.py | REVIEW |
| AUT-22.01 | Grafo | - | - | HOLD_POLICY |
| AUT-22.02 | registro de pilhas | - | - | HOLD_POLICY |
| AUT-22.03 | paralelismo | - | - | HOLD_POLICY |
| AUT-22.04 | criação | - | - | HOLD_POLICY |
| AUT-22.05 | atualização bases | - | - | HOLD_POLICY |
| AUT-22.06 | revalidação descendentes | - | - | HOLD_POLICY |
| AUT-22.07 | integração topológica | - | - | HOLD_POLICY |
| AUT-22.08 | conflitos | - | - | HOLD_POLICY |
| AUT-22.09 | encerramento | - | - | HOLD_POLICY |
| AUT-22.10 | homologação | - | - | HOLD_POLICY |

## Atualização operacional — 26/12/2026 | revisão documental 1.0.1

Esta seção prevalece sobre os checkpoints históricos acima, sem apagar seus registros. SHA técnico observado antes desta atualização: `5435caac9a98dd4929a135e68133ad554b1fc319` ([commit](https://github.com/IndiciumFIN/indicium360/commit/5435caac9a98dd4929a135e68133ad554b1fc319)). Repositório: https://github.com/IndiciumFIN/indicium360; única branch operacional: ChuchuBeleza. A main é preservada. O SHA do commit documental posterior deve ser obtido pelo Git, não autorreferenciado neste arquivo.

### Checkpoint de execução e bloqueio
- WF-01-Central, [run 52011784057](https://github.com/IndiciumFIN/indicium360/actions/runs/52011784057): 11 jobs sucesso, 1 falha, 1 skipped entre 13 retornados. JOB_006 EXEC-000069 falhou na etapa act_070 (program_run.py); JOB_008 EXEC-000091 não executado. Evidências: [artefato 17936658230](https://github.com/IndiciumFIN/indicium360/actions/runs/52011784057/artifacts/17936658230), 172 arquivos verificados, 173 incluindo manifesto. Node 20: aviso de depreciação.
- M10 FAIL; M01, M03–M06, M08–M09, M11–M12 HOLD; M07 PASS_CANDIDATE; M02 não avaliado nessa etapa. Não confundir aprovação de jobs com conclusão de módulos.
- Ledger v0.161.2 confirmado no SHA técnico. Baseline anterior: 312/312 testes, 76 arquivos de automação, 10 grupos de políticas, 120 requisitos (95 vínculos candidatos, 13 lacunas, 11 conflitos, 1 autorização); 494 critérios de fechamento (485 pendentes, 9 parciais, zero aprovados); 137 pilotos, 79 sem artefatos, 137 sem referências de contrato/validador/teste; 548 avaliações teóricas de aplicabilidade e 5480 entregáveis não avaliados. Estes números são históricos, não recertificados nesta revisão.

### M10 — diagnóstico confirmado e correção autorizada, não implementada
MAIN-INVENTORY.json e registers/work-status/r.w.artifact-work-status.register.json: 507/507 blobs, zero divergências de caminho/hash entre os dois registros, inventário não truncado, origem 6dfec93cadf69ff8f872e324518e23db3871dea5. Candidata fixa f370583a225b0a305b173b7268484c767cb8e85d: um commit à frente, cinco modificações e duas renomeações sem alteração de conteúdo segundo a API GitHub. [Comparação](https://github.com/IndiciumFIN/indicium360/compare/6dfec93cadf69ff8f872e324518e23db3871dea5...f370583a225b0a305b173b7268484c767cb8e85d).
| Caminho | Tratamento |
|---|---|
| 00.Template/assets/js/components.min.js | Modificação prevista |
| 00.Template/assets/js/scripts.min.js | Modificação prevista |
| div/assets/js/scripts.js | Modificação prevista |
| efx-audit-catalog/SHA256SUMS | Modificação prevista |
| teste/global-scripts.js | Modificação prevista |
| div/manifest.js → div/manifest.json | Renomeação não contemplada |
| teste/Index.html → teste/index-legado.html | Renomeação não contemplada |

tools/program/program_run.py, função m10_bidirectional: atualmente compara conjuntos de caminhos e hashes, com cinco exceções fixas. Corrigir no próprio reconciliador: mapear renomeações por identidade de blob, rejeitar ambiguidade e colisão, preservar registro histórico, emitir origem/destino e evidência, testar casos positivos e negativos. Não transformar HOLD de rastreabilidade ou revisão independente em PASS. A troca técnica de referência em pilot-candidate.yml e hash correspondente foi autorizada; referência alterada no commit técnico, hash do validador ainda não certificado independentemente. Correção M10 autorizada pelo mantenedor nesta conversa; nenhum commit técnico de correção confirmado.

### Fila P0 — ordem e critérios
| Ordem | Entrega | Critério verificável |
|---|---|---|
| 01 | M10 renomeações e rastreabilidade | Identidade comprovada, regressão PASS, HOLD externo preservado |
| 02 | Reconciliação EXEC-000069 | JOB_006 PASS técnico sem bypass |
| 03 | Transação EXEC-000091 | JOB_008 executado, idempotência e evidências |
| 04 | Ledger 42 versus 38 | Contador derivado, delta zero |
| 05 | Hashes e seis pacotes renomeados | Produtores/consumidores e manifests reconciliados |
| 06 | Proteção do validador e pareceres | Controle externo e autenticação, sem autoaprovação |
| 07 | 32 EXECs com rastreabilidade indireta | Requisito → código → teste → evidência por critério |
| 08 | Retry, rollback, checkpoints | Testes de interrupção, recuperação e invalidação |
| 09 | Retenção e revisão semanal | Evidência de retenção e legal hold, sem descarte não autorizado |
| 10 | 120 requisitos AUT | Mapeamento individual e teste funcional |
| 11 | 137 pilotos | Contratos, testes, validadores e artefatos aplicáveis |
| 12 | 507 artefatos históricos e universo atual | Inventário integral, gerador/validador/atualizador/reconciliador por tipo |
| 13 | 13 lacunas de mapeamento | Deduplicar, vincular ou criar nova EXEC conforme política |

### Automação e padrões operacionais
As duas automações ChatGPT existentes estão configuradas para ChuchuBeleza: execução contínua a cada hora no minuto 35 e monitoramento de CIs no minuto 04. Não criar duplicatas. IDs: Automation_6235c03582d4819195be05798ad9b589 e Automation_1024f46556948191a8f030ac96d74322. Configuração informada pelo contexto da conta, não auditada no GitHub.
Scripts Python/JS versionados, determinísticos, com testes de regressão, códigos de saída verificáveis, dry-run quando aplicável, SHA fixado, checkpoints idempotentes, logs sem segredos e contratos versionados. Estes são critérios de continuidade; conformidade integral ainda não certificada. Reutilizar tools/efx/__main__.py, executors.py, test_engine.py, tools/execution/orchestrator.py, tools/program/program_run.py, validate_workflows.rb, tools/m02/branch_backup.py, branch_census.py, disposition.py e m02_run.py. Não adicionar workflow: central efx-m02.yml; auxiliares congelados. Toda execução operacional e writeback via Actions; alterações documentais não constituem execução de EXEC nem homologação. Novos requisitos: deduplicar antes de criar EXEC; alterações sensíveis exigem autorização específica. Não publicar, excluir branches ou alterar main. 
### Limitações desta revisão
Inventário de branches, políticas e 120 linhas AUT acima preservado como baseline; não foi feita nova auditoria integral de todas as árvores, ZIPs, contratos, normas, licenças, testes ou automações. Último CI citado é o último examinado, não necessariamente o mais recente. Nenhuma correção M10 ou fechamento de EXEC é declarado nesta revisão.


## Revisão global — candidato v1.0.2
Baseline f724c172c09fa93bc67ef2f918b55a09858ecef9. Censo atual: 15 branches (nova frente observada claude/efx-p0); substituir contagem histórica somente após reconciliação. Plano candidato: [efx-global-completion-candidate-v0.1.0.md](../../planning/efx-global-completion-candidate-v0.1.0.md). 16 camadas horizontais, cobertura vertical M01–M12, atividades candidatas com pesos provisórios e aceite. Não substitui plano canônico nem certifica progresso. Prioridade: concluir CI do extrator, auditar árvores completas e contratos por SHA, reconciliar escopos e ratificar denominador. Sem alterações de EXECs ou gates.


## Auditoria de árvores — rodada 2
Baseline operacional 2f73c881aeabb890af9c52bead5a6862ba686bb3. 15/15 árvores recursivas sem truncamento; comparação por caminho e blob SHA. Contagens não representam entregas únicas, perdas ou escopo aplicável.

| Branch | Blobs | Caminhos ausentes na operacional | Caminhos comuns com hash diferente |
|---|---:|---:|---:|
| ChuchuBeleza | 170 | 0 | 0 |
| claude/efx-m02 | 146 | 0 | 15 |
| claude/efx-p0 | 165 | 0 | 20 |
| test/efx-pilots | 104 | 0 | 7 |
| main | 507 | 507 | 0 |
| auto/efx/a-e12-01-limitacoes | 81 | 81 | 0 |
| auto/efx/governanca-register | 156 | 156 | 0 |
| claude/efx-fixes-main | 507 | 507 | 0 |
| efx | 81 | 81 | 0 |
| indicium360 | 40 | 40 | 0 |
| plano/efx-controle-atividades-r7 | 81 | 81 | 0 |
| plano/efx-homologacao | 70 | 70 | 0 |
| plano/efx-testes-nativos | 71 | 71 | 0 |
| plano/indicium360-recuperacao | 85 | 85 | 0 |
| revert-3-plano/efx-controle-atividades-r7 | 71 | 71 | 0 |

H04.01: censo estrutural comprovado; aceite integral HOLD. Próximos critérios: deduplicar por blob entre branches, mapear renomes, comparar conteúdo e ancestralidade, identificar requisitos e destinação por objeto; excluir insumos fora de escopo mediante justificativa. H02/H06: reconciliar as 42 ocorrências de divergência em caminhos comuns nas três candidatas, sem tratá-las como 42 arquivos únicos. H09/H14: validar equivalência e evidência antes de crédito. Nenhum peso realizado atribuído nesta rodada. Nenhuma alteração em main ou exclusão.


## Rodada 3 — deduplicação global por blob
Baseline operacional 7e05b868e90fd9a0a803574a19c6214dbdb0721e. 15 árvores: 2335 ocorrências, 693 blobs distintos, 1642 repetições, 917 caminhos distintos, 43 caminhos com múltiplos hashes, 194 blobs com múltiplos caminhos, 523 blobs ausentes por conteúdo na operacional. Não equivale a 523 entregas faltantes. Exclusividade abaixo significa hash presente somente naquela branch, não relevância funcional.

| Branch | Blobs exclusivos |
|---|---:|
| ChuchuBeleza | 25 |
| auto/efx/a-e12-01-limitacoes | 0 |
| auto/efx/governanca-register | 4 |
| claude/efx-fixes-main | 4 |
| claude/efx-m02 | 7 |
| claude/efx-p0 | 12 |
| efx | 0 |
| indicium360 | 1 |
| main | 4 |
| plano/efx-controle-atividades-r7 | 5 |
| plano/efx-homologacao | 7 |
| plano/efx-testes-nativos | 0 |
| plano/indicium360-recuperacao | 48 |
| revert-3-plano/efx-controle-atividades-r7 | 0 |
| test/efx-pilots | 5 |

Priorizar revisão semântica dos 48 blobs exclusivos de plano/indicium360-recuperacao, 12 de claude/efx-p0, 7 de claude/efx-m02 e 7 de plano/efx-homologacao, sem inferir prioridade funcional pelo volume. H04.01/H04.02: diagnóstico de conteúdo concluído nesta fotografia, destinação e equivalência HOLD. H02/H06/H09/H12: classificar escopo, versões, contratos, testes e documentação. Nenhum crédito de conclusão global atribuído. Próximo passo: manifesto individual por SHA e mapeamento vertical, com validação CI. Não autoriza exclusão.


## Decisão de escopo do mantenedor — 26/12/2026
EFX e Indicium360 são projetos distintos e independentes. O nome do repositório não define o escopo. Este handoff e plano tratam exclusivamente do EFX. Produtos financeiros Indicium360, seus requisitos, entregáveis e homologação ficam fora do denominador EFX. Preservar suas branches e artefatos; nenhuma migração ou exclusão por inferência. Reuso transversal somente por contrato, aplicabilidade, teste e autorização quando sensível. Classificar objetos EFX, INDICIUM360, INSUMO_VALIDACAO, COMPARTILHAVEL_CANDIDATO ou HOLD_ESCOPO. Não atribuir peso a objetos sem escopo confirmado.

### Entregas verticais recuperadas
Fonte histórica imutável: https://github.com/IndiciumFIN/indicium360/blob/51770c9822edc39f90c3911108b32f18b57207f6/PLANO.md. Estados atuais não inferidos.

| Entrega | Aceite específico a reconciliar | Peso candidato pp |
|---|---|---:|
| E01 | Cadastro e matriz bilíngue; divergências resolvidas | 4 |
| E02 | Inativos excluídos da compilação e consulta; regressão | 2 |
| E03 | Idiomas, perfis, variantes e contexto Excel | 5 |
| E04 | 11 apontamentos de conflitos com parecer e evidência | 3 |
| E05 | 54 casos G2 com evidência real | 4 |
| E06 | 146 casos G3 com evidência real | 5 |
| E07 | 146 casos G4 com evidência real | 5 |
| E08 | Interface, contraste, zoom, teclado, leitor de tela | 3 |
| E09 | CSP, hashes, build determinístico e restauração do produto | 3 |
| E10 | Liberação funcional condicionada e retirada | 2 |
| E11 | Quatro exercícios, direitos e validação | 2 |
| E12 | 38 exemplos, direitos, revisão e validação | 2 |
| Total | | 40 |

Proposta de orçamento de contribuição: 45 pp capacidades horizontais EFX, 40 pp entregas verticais, 15 pp certificação global. Substitui apenas a proposta anterior de pesos, não o plano canônico. Pesos verticais acima são hipóteses de planejamento, não medidas empíricas; ratificar após inventário de critérios e dependências. Separar testes específicos do produto de infraestrutura de testes e decisão final de homologação. Cada critério tem um único proprietário de peso. Nenhuma nova EXEC criada; reconciliar E01–E12 com M01–M12 e EXECs antes de desmembrar. Fonte Indicium360 excluída: https://github.com/IndiciumFIN/indicium360/blob/df3496935e357856d544136fea0fe4bcd8343d5d/PLANO.md. Kernel histórico tools/normalizacao/kernel.py (2f903838a0b8883837bbc78022d881450c49b263) candidato a comparação de controles, não migração automática. Auditoria semântica integral e ratificação permanecem HOLD.


## Rodada 6 — matriz de módulos e lacunas verificadas no código
Baseline 200987a886436717059c9cdc7323570976122775. Fontes tools/program/program_run.py e tools/m02/m02_run.py. E01–E12 são entregas funcionais históricas; M01–M12 são frentes de execução/certificação, não equivalentes. Matriz candidata de vínculos, sem alterar EXECs:

| Módulo | Pacotes horizontais | Entregas verticais afetadas | Lacuna/aceite |
|---|---|---|---|
| M01 | H01,H03,H04 | E01–E12 | checkpoint imutável e comparação semântica por requisito |
| M02 | H02,H04,H06,H15 | E01–E12 | G01–G10, destinação, dependências, formatos, ausência de perdas, backup externo |
| M03 | H01,H14 | E01–E12 | absorção requisito a requisito, não apenas MERGED |
| M04 | H01,H05,H08 | E01–E12 | contratos de pilotos, governança, permissões e proteção |
| M05 | H03,H04,H13 | E01–E12 | identidade, licença e vigência |
| M06 | H09,H11 | E01–E09,E11,E12 | resultados esperados, tolerâncias, Excel nativo |
| M07 | H07,H08,H09 | E01–E12 | validadores e autorização autenticada |
| M08 | H12,H14 | E01–E12 | dossiês completos e critérios aprovados |
| M09 | H04,H06 | E01–E12 | conflitos e destinação; texto legado menciona publicação main, incompatível com isolamento atual |
| M10 | H04,H09,H14 | E01–E12 | rastreabilidade requisito/código/teste/evidência e revisão independente |
| M11 | H14,H16 | E10 | homologação NO-GO até resolver bloqueios |
| M12 | H15,H16 | E10 | backup externo e autorização individual |

M02 possui dez gates e SEC_credentials; G06 ainda declara apenas referências literais, G09 não cobre cópia externa, LFS e metadados GitHub. G10 exige M01 fechado, revisão humana e EXECs oficiais. Não inferir PASS atual da leitura de código. Pilotos: 58/137 com artefatos, 79 sem; 507/507 referências válidas, 0 contratos/validadores/testes vinculados no plano; 5480 entregáveis potenciais PLANNED. Work status: 507 DONE, 1015 candidatos/parciais, 2534 pendentes de 4056 estágios. São indicadores de registro histórico, não conclusão EFX. CI 52035453953 FAIL; causa não investigada nesta rodada. Revisão global: 4/12 etapas integralmente concluídas; matriz módulo/vertical parcial, falta vínculo individual a critérios EXEC. Pesos não ratificados.


## Rodada 7 — levantamento integral do plano ativo
Baseline 722193496c9ad6c04fcbeba8de566cb547d1d3fa. Ledger 0.161.2; Master Plan 0.18.0. 51 itens ativos: 13 MERGED, 14 PARCIAL, 24 PLANEJADO; 38 abertos versus contador persistido 42 (delta 4, EXEC073). 50 registros diretos têm fechamento PENDENTE_VALIDACAO, não somar aos 38 sem reconciliar absorção. 494 critérios das 38 abertas (incluindo critérios diretos 047–049): 0 APROVADO, 9 PARCIAL, 485 PENDENTE. 48 frentes M01 PLANNED, não aditivas. 13 EXECs determinísticas, 25 híbridas. 

| EXEC | Atividade | Estado | Dependências registradas | Grupo |
|---|---|---|---|---|
| EXEC-000047 | Confirmar CI do metamodelo e reconciliar falhas | PARCIAL | NÃO REGISTRADO | Q-01 |
| EXEC-000048 | Reconciliar estados históricos EXEC 001–015 e evidências | PARCIAL | NÃO REGISTRADO | Q-01 |
| EXEC-000049 | Reconciliar estados históricos EXEC 016–045 e evidências | PARCIAL | NÃO REGISTRADO | Q-01 |
| EXEC-000063 | Fundação e governança | PARCIAL | NÃO REGISTRADO | Q-01 |
| EXEC-000064 | Qualidade técnica e funcional | PARCIAL | NÃO REGISTRADO | Q-02 |
| EXEC-000065 | Relacionamentos e normativos | PARCIAL | NÃO REGISTRADO | Q-03 |
| EXEC-000066 | Integridade arquitetural | PARCIAL | NÃO REGISTRADO | Q-04 |
| EXEC-000067 | Automação e integridade contínua | PARCIAL | NÃO REGISTRADO | Q-05 |
| EXEC-000068 | Auditoria e homologação | PLANEJADO | NÃO REGISTRADO | Q-01 |
| EXEC-000069 | Reconciliação integral do inventário das duas branches | PLANEJADO | EXEC-000068 | Q-04 |
| EXEC-000070 | Classificação de conteúdos duplicados | PLANEJADO | EXEC-000069 | Q-06 |
| EXEC-000071 | Artefatos sem vínculos obrigatórios | PLANEJADO | EXEC-000070 | Q-03 |
| EXEC-000072 | Artefatos desnecessários e obsoletos | PLANEJADO | EXEC-000071 | Q-06 |
| EXEC-000073 | Divergências entre registers | PLANEJADO | EXEC-000072 | Q-07 |
| EXEC-000074 | Atividades, pendências e entregáveis | PLANEJADO | EXEC-000073 | Q-05 |
| EXEC-000075 | Gate independente de completude | PLANEJADO | EXEC-000074 | Q-08 |
| EXEC-000076 | Política de registro de novas atividades | PARCIAL | EXEC-000075 | Q-09 |
| EXEC-000077 | Auditoria consolidada e homologação | PLANEJADO | EXEC-000076 | Q-01 |
| EXEC-000078 | Segregação de identidades e permissões | PLANEJADO | EXEC-000063, EXEC-000067, EXEC-000077 | Q-08 |
| EXEC-000079 | Agente auditor independente | PLANEJADO | EXEC-000078 | Q-08 |
| EXEC-000080 | Autenticação de pareceres | PLANEJADO | EXEC-000079 | Q-08 |
| EXEC-000081 | Publicação automática condicionada | PLANEJADO | EXEC-000080 | Q-08 |
| EXEC-000082 | Auditoria pós-publicação | PLANEJADO | EXEC-000081 | Q-08 |
| EXEC-000083 | Testes de segurança e homologação | PLANEJADO | EXEC-000082 | Q-08 |
| EXEC-000084 | Reconciliar individualmente as 60 propostas normativas com as atividades existentes e namespaces; preservar origem e disposição de cada item | PLANEJADO | EXEC-000083 | Q-10 |
| EXEC-000085 | Investigar metadados de licenciamento e fontes oficiais, incluindo REG-30; bloquear ingestão sem autorização comprovada | PLANEJADO | EXEC-000084 | Q-10 |
| EXEC-000086 | Avaliar aplicabilidade, vigência e cobertura normativa por plataforma | PLANEJADO | EXEC-000085 | Q-10 |
| EXEC-000087 | Homologar metamodelo normativo e contratos após confronto com estruturas existentes | PLANEJADO | EXEC-000086 | Q-10 |
| EXEC-000088 | Verificar SHA-256 dos bytes do catálogo Python e reconciliar expectativas de proveniência | PLANEJADO | EXEC-000069 | Q-11 |
| EXEC-000089 | Validar restauração Git e namespace dos diretórios sem duplicar controles | PARCIAL | EXEC-000069 | Q-04 |
| EXEC-000090 | Integrar inventário dinâmico ao orquestrador reutilizando current_position e Kernel | PARCIAL |  | Q-04 |
| EXEC-000091 | Integrar reconciliação automática de registers em modo candidato, com idempotência e proveniência | PARCIAL | EXEC-000090 | Q-07 |
| EXEC-000092 | Integrar identidade de artefato, versões e aliases históricos sem renumeração | PLANEJADO | EXEC-000090 | Q-06 |
| EXEC-000093 | Integrar validação referencial e contratos aplicáveis, incluindo lacuna EXEC | PLANEJADO | EXEC-000092 | Q-03 |
| EXEC-000094 | Integrar descoberta de scripts, testes, workflows e cobertura CI | PARCIAL | EXEC-000090 | Q-02 |
| EXEC-000095 | Integrar resolução de dependências e checkpoint_resume com invalidação transitiva | PARCIAL | EXEC-000090 | Q-05 |
| EXEC-000096 | Integrar contratos do executor e auditor independente ao orquestrador | PLANEJADO | EXEC-000095 | Q-08 |
| EXEC-000097 | Integrar publicação condicionada e auditoria pós-commit sem autorreferência | PLANEJADO | EXEC-000091, EXEC-000093, EXEC-000094, EXEC-000096 | Q-08 |

### Frentes M01
- M01-R01: inventory — PLANNED
- M01-R02: architecture — PLANNED
- M01-R03: architecture-layer — PLANNED
- M01-R04: directory — PLANNED
- M01-R05: technology — PLANNED
- M01-R06: object-type — PLANNED
- M01-R07: artifact-type — PLANNED
- M01-R08: naming — PLANNED
- M01-R09: identity — PLANNED
- M01-R10: pilot — PLANNED
- M01-R11: external-normative — PLANNED
- M01-R12: internal-standard — PLANNED
- M01-R13: applicability — PLANNED
- M01-R14: requirement — PLANNED
- M01-R15: metamodel — PLANNED
- M01-R16: dictionary — PLANNED
- M01-R17: template — PLANNED
- M01-R18: template-field — PLANNED
- M01-R19: field-rationale — PLANNED
- M01-R20: contract — PLANNED
- M01-R21: documentation — PLANNED
- M01-R22: design-system — PLANNED
- M01-R23: component — PLANNED
- M01-R24: design-token — PLANNED
- M01-R25: policy — PLANNED
- M01-R26: rule — PLANNED
- M01-R27: control — PLANNED
- M01-R28: validator — PLANNED
- M01-R29: updater — PLANNED
- M01-R30: generator — PLANNED
- M01-R31: dependency — PLANNED
- M01-R32: package — PLANNED
- M01-R33: script — PLANNED
- M01-R34: test — PLANNED
- M01-R35: workflow — PLANNED
- M01-R36: evidence — PLANNED
- M01-R37: license — PLANNED
- M01-R38: migration — PLANNED
- M01-R39: version — PLANNED
- M01-R40: validity — PLANNED
- M01-R41: risk-exception — PLANNED
- M01-R42: approval — PLANNED
- M01-R43: service-order — PLANNED
- M01-R44: activity-deliverable — PLANNED
- M01-R45: change — PLANNED
- M01-R46: roadmap — PLANNED
- M01-R47: artifact-work-status — PLANNED
- M01-R48: planning-integrity — PLANNED

### Subatividades explicitadas
- EXEC-000063-A01-T01: Implement inherited criteria gate — PARCIAL
- EXEC-000063-A01-T02: Reconcile source subactivities and evidence — PARCIAL
- EXEC-000065-A01-T01: Reconcile source counts and verify canonical pilot version — CONCLUIDO
- EXEC-000065-A01-T02: Resolve planned universe and existing contract relationships — PENDENTE
- EXEC-000065-A01-T03: Implement and verify automated pilot relationship coverage diagnostic — CONCLUIDO
- EXEC-000066-A01-T01: Validate diagnostic in CI — CONCLUIDO
- EXEC-000066-A01-T02: Resolve collision without loss and reconcile CE/EFX boundary — PENDENTE
- EXEC-000066-A02-T01: Reconcile 100 candidate paths with existing governance registers and classify scope — PENDENTE; sucessora EXEC-000069
- EXEC-000066-A02-T02: Implement CI scope completeness gate with independent tree population and explicit exclusions — PENDENTE; sucessora EXEC-000075

Revisão global: levantamento de EXECs concluído como inventário, mapeamento individual E01–E12/M01–M12/EXEC ainda parcial; não elevar percentual de etapas encerradas. Nenhum status operacional modificado. Dependências ausentes não significam independência. Não criar EXEC duplicada. Próximo: critérios específicos, caminho crítico, lacunas de handlers e destinação individual.


## Nomenclatura de atividades — congelamento candidato
Autorização do titular: reconciliar atividades com EXEC e bloquear novas nomenclaturas. Baseline 94e5a535f2c2be80c62032f007cd14b986491595. 60 identidades legadas no activity-registry v0.4.0 (48 M01-Rxx também no Master Plan e 12 outras). Não renumerar nem presumir equivalência. EXEC-000001 a EXEC-000097 preservadas. Controle existente validate_registers ampliado e chamado no JOB001 por tools.efx --governance: rejeita novos IDs legados, alteração de significado dos aliases congelados, duplicidade e EXEC não registrada nos dois registros ativos. Migração semântica ainda HOLD, vinculada a EXEC076/092/074; preservar histórico. Outros namespaces de objetos, módulos, critérios e subatividades não são automaticamente EXECs. CI pendente; proteção de merge não verificada.


## Auditoria integral dos critérios EXEC 001–097
Baseline 256fbcd4d67784d5350276037a5b9938755cfa62; Ledger v0.161.2. 97 IDs únicos, 13 critérios por ID, 1261 critérios: 68 PARCIAL, 1193 PENDENTE, 0 APROVADO. Estados formais, não progresso técnico. 29 EXECs 069–097 possuem CHK-13 genérico idêntico; exigir aceite específico mensurável sem alterar escopo. 60 atividades legadas: 48 também no Master Plan, 72 critérios, 14 referências de dependência, 40 referências de artefatos. M01-INVENTORY DONE com aprovação PENDING e dois critérios NOT_ASSESSED. Não inferir absorção nem somar universos. 

| EXEC | CHK-13 registrado |
|---|---|
| EXEC-000001 | Validar M01 contra registros válidos e divergentes; comprovar integração |
| EXEC-000002 | Reconciliar 11 testes com casos e resultados do M01 |
| EXEC-000003 | Comprovar resolução de versões e execução CI correspondente |
| EXEC-000004 | Validar regressão e casos negativos do resolvedor |
| EXEC-000005 | Comprovar retomada conservadora integrada sem reutilização inválida |
| EXEC-000006 | Validar retomada, invalidação e regressão |
| EXEC-000007 | Validar fingerprints de dependências e integração |
| EXEC-000008 | Reconciliar fingerprints com inventário e origem |
| EXEC-000009 | Validar testes de checkpoint e invalidação |
| EXEC-000010 | Recalcular e conferir fingerprints persistidos |
| EXEC-000011 | Reconciliar CI, fingerprints e registro de atividades |
| EXEC-000012 | Reconciliar snapshot do laboratório com origem fixada |
| EXEC-000013 | Validar cobertura do mapeamento de atividades |
| EXEC-000014 | Comprovar testes positivos e negativos do mapeamento |
| EXEC-000015 | Validar aciclicidade e critérios de encerramento |
| EXEC-000016 | Reconciliar matriz normativa e cobertura dos pilotos |
| EXEC-000017 | Reconciliar reabertura M01, plano e dossiê |
| EXEC-000018 | Reconciliar registros normativos, pilotos e atualidade |
| EXEC-000019 | Comprovar auditoria bidirecional e tratamento dos achados |
| EXEC-000020 | Reconciliar censo de registros com árvore fixada |
| EXEC-000021 | Validar migração de nomenclatura e referências |
| EXEC-000022 | Validar resolvedor canônico e snapshots imutáveis |
| EXEC-000023 | Validar contratos de diretórios e lacunas dos pilotos |
| EXEC-000024 | Reconciliar inventário e decisões de reutilização |
| EXEC-000025 | Validar seis validadores e extensão sem duplicação |
| EXEC-000026 | Resolver sobreposições e testar compatibilidade |
| EXEC-000027 | Validar controles de governança e registros |
| EXEC-000028 | Validar controles editoriais e regressão |
| EXEC-000029 | Completar contrato CONTROL e testar gatilho manual |
| EXEC-000030 | Reconciliar estados e compatibilidade em português |
| EXEC-000031 | Consolidar dicionário e consumidores |
| EXEC-000032 | Reconciliar estados históricos e evidências |
| EXEC-000033 | Validar adaptação do validador e regressão |
| EXEC-000034 | Comprovar regressão bilíngue |
| EXEC-000035 | Validar restrições de aprovação humana |
| EXEC-000036 | Reconciliar vocabulário e contagens |
| EXEC-000037 | Validar autorização por etapa |
| EXEC-000038 | Validar restrições contextuais por etapa |
| EXEC-000039 | Validar ampliação das restrições e regressão |
| EXEC-000040 | Validar oito domínios e cardinalidades |
| EXEC-000041 | Validar comparação histórica e casos negativos |
| EXEC-000042 | Comprovar integração da comparação à CI |
| EXEC-000043 | Validar reforço histórico e evidências |
| EXEC-000044 | Validar separação e dependências dos jobs |
| EXEC-000045 | Comprovar reutilização do validador na CI 01 |
| EXEC-000046 | Validar integração do metamodelo e plano |
| EXEC-000047 | Confirmar evidências da CI do metamodelo e dois jobs |
| EXEC-000048 | Conferir reconciliação das evidências 001–015 sem inferir fechamento funcional |
| EXEC-000049 | Conferir reconciliação das evidências 016–045 sem inferir fechamento funcional |
| EXEC-000050 | Reconciliar ressalvas A01, 140 controles e quatro sobreposições |
| EXEC-000051 | Consolidar dicionário, contratos e consumidores |
| EXEC-000052 | Validar reabertura, identidade e transições |
| EXEC-000053 | Migrar estados e comprovar regressão |
| EXEC-000054 | Validar instâncias e templates dos 507 artefatos |
| EXEC-000055 | Validar precisão interna, semântica e evidências |
| EXEC-000056 | Reconciliar 5480 relações e universo de 137 pilotos |
| EXEC-000057 | Completar mapeamento normativo e 62 vínculos preliminares ausentes |
| EXEC-000058 | Reconciliar nomenclatura, diretórios, hashes, versões e dependências |
| EXEC-000059 | Automatizar registros e falhas sem loops |
| EXEC-000060 | Consolidar duas CIs e validar ponta a ponta |
| EXEC-000061 | Auditar em ambos os sentidos e reconciliar ressalvas |
| EXEC-000062 | Homologar pilotos e decisão de publicação com HOLD explícito |
| EXEC-000063 | Reconciliar e validar integralmente critérios e pendências herdados de EXEC-000050, EXEC-000051, EXEC-000052, EXEC-000053 |
| EXEC-000064 | Reconciliar e validar integralmente critérios e pendências herdados de EXEC-000054, EXEC-000055 |
| EXEC-000065 | Reconciliar e validar integralmente critérios e pendências herdados de EXEC-000056, EXEC-000057 |
| EXEC-000066 | Reconciliar e validar integralmente critérios e pendências herdados de EXEC-000058 |
| EXEC-000067 | Reconciliar e validar integralmente critérios e pendências herdados de EXEC-000059, EXEC-000060 |
| EXEC-000068 | Reconciliar e validar integralmente critérios e pendências herdados de EXEC-000061, EXEC-000062 |
| EXEC-000069 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000070 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000071 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000072 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000073 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000074 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000075 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000076 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000077 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000078 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000079 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000080 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000081 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000082 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000083 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000084 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000085 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000086 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000087 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000088 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000089 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000090 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000091 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000092 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000093 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000094 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000095 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000096 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |
| EXEC-000097 | Reconciliar e validar critérios e pendências herdados, quando aplicáveis |

Inventário dos critérios concluído; avaliação de evidências e desmembramento ainda pendentes. Nenhuma mudança de estado ou criação de EXEC. Revisão global 4/12.


## Censo automatizado de pendências — extensão candidata EXEC-000074 / EXEC-000094
O relatório existente `program/automation-gap-report.json` passa a receber `pending_inventory`, com referências de origem (não IDs de novas EXECs), hashes das fontes, estados registrados, vínculos candidatos, populações não aditivas e lacunas explícitas. Reutiliza `program_run`, `rows_by_id`, diagnóstico de relações dos pilotos, inventário de automação, resolvedor de versões e prova de destinação M02. Fontes lidas pelo SHA operacional; não consulta branch excluída, não altera registros nem aprova critérios. O WF-01-Central JOB_006 act_070 gera o relatório, o manifesto existente o protege e o JOB_007 certifica a integridade da evidência, não a completude global. Ausência de fonte, escopo semântico e homologação permanecem HOLD. Testes de regressão entram na descoberta já existente de tools/program. Não criar novos workflows, nomes de atividade ou transações de writeback. A certificação de execução desta implementação depende do CI do commit.


## Reconciliação e retirada por lotes — EXEC-000069 / EXEC-000072 / EXEC-000089
A destinação M02 por ocorrência é a entrada obrigatória do planejador seletivo existente. Não rematerializar ARCHIVE (blob alcançável no histórico), PRESERVE ou DUPLICATE como adições novas; aliases e divergências ficam em revisão. Somente adições INCORPORATE de branch candidata EFX com propriedade EFX_EXCLUSIVE podem passar ao índice isolado, ainda sujeitas ao filtro de caminhos sensíveis e formatos externos. Indicium360 financeiro e escopo incerto são preservados; nenhum plano de alteração em main. A fila M12 existente agora distingue prova de retenção Git por ancestralidade (inclusive arquivos históricos) de certificação formal de retirada. Backup restaurado do mesmo SHA, evidência da ocorrência, dependências, PRs, proteção da ref, backup externo e autorização específica são requisitos separados. Nenhuma exclusão ou conclusão é inferida. Os lotes existentes priorizam a revisão das branches com retenção comprovada, depois as divergências EFX e finalmente os escopos preservados. Resultado exclusivamente do CI existente, sem novo workflow, sem nova EXEC e sem atualização canônica de estado.
