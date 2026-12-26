# Handoff técnico integral — EFX / Indicium360
Versão 1.0.0 | Data-base 25/12/2026 | Baseline histórica, atualizar antes de executar.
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
