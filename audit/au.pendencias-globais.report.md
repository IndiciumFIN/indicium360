# EFX — Pendências globais e plano do workflow único

**Data:** 31/12/2026 • **Status:** auditoria de leitura; nenhuma mudança remota realizada nesta revisão.

**Candidata:** PR #13, SHA `506407f257c2e8434d30dc87f80162de0dc0f70a`; **operacional:** ChuchuBeleza `695343b9eee712e5c8c3c1841023c0bd09f6af90`. A main permanece em `6dfec93cadf69ff8f872e324518e23db3871dea5`. A cópia integral do Git foi confrontada com o compare da API: desde 5737c613 até a candidata atual mudaram somente 3 arquivos (efx-m02.yml, tools/efx/__main__.py e test_engine.py). Os registers/dossiês analisados são os mesmos da candidata.

## 1. Posição global e escopo

Ledger 0.161.2; Master 0.18.1; Activity Linkage 0.3.2; Delivery Matrix 0.1.0; Artifact Work Status 0.119.0.

| Fila | EXECs | Critérios | Parciais | Pendentes | Aprovados |
| --- | --- | --- | --- | --- | --- |
| Execução ativa | 38 | 494 | 9 | 485 | 0 |
| Revisão administrativa MERGED | 13 | 169 | 13 | 156 | 0 |
| Revisão histórica 001–046 | 46 | 598 | 46 | 552 | 0 |
| Total | 97 | 1261 | 68 | 1193 | 0 |

O contador ativo está em 38 (24 planejadas + 14 parciais), e não 97: os 59 demais itens precisam de revisão formal; MERGED não constata conclusão. Nenhum critério aprovado. A divergência de 18 critérios é exclusivamente CHK-01 de EXEC-000051 a EXEC-000068: Ledger PARCIAL, dossiê PENDENTE. Os outros 12 critérios de cada EXEC estão PENDENTE.

### Outros universos (não somar com 1.261 critérios)

| Universo | Total / situação |
| --- | --- |
| Matriz de demais pendências | 264 = 48 frentes + 20 gates + 30 revisões + 24 handoff + 5 plano + 137 pilotos sem contrato |
| Vínculos | 669: 594 reconciliados, 63 retidos, 12 HOLD_MAPPING; 413 oficiais, 256 não oficiais; não equivale a gate satisfeito |
| Atividades no vínculo | 60: 59 reconciliadas, 1 retida; somente 7 com artefatos; 53 sem artefatos registrados |
| Matriz de entrega | 58 EXECs sem itens vinculados; 51 sem código identificado pela matriz; 83 sem teste nominalmente vinculado; 90 sem etapa de CI diretamente vinculada |
| Pilotos | 137 (75 DRAFT, 62 PLANNED); 137 sem contrato, validador e testes; 5.480 entregáveis não individualizados |
| Inventário atual da candidata | 314 caminhos da árvore Git e 314 no register; todos inventory DONE; os sete estágios seguintes PENDING; não confundir existência com vínculo |
| Acervo histórico | 507 classificados como ARCHIVED no escopo histórico; não certificados, sem equivalência operacional aprovada |
| Camadas | 32 EXECs nas horizontais, 28 nas verticais; 23 em ambos, 37 distintas em ao menos uma, 60 fora das duas matrizes |
| EPIC | 120 requisitos; revisão de mapeamento atual preserva 12 HOLD_MAPPING, além de 18 REVIEW_SCOPE; sem certificação |
| PR #13 / CI | Run 52940005765 tentativa 2, JOB001-003 PASS, 426 testes PASS em JOB004 antes de FileNotFoundError candidate.patch; JOB017 bloqueado; merge pendente |
| Migração | 96 branches excluídas com backup, 12 refs ainda listadas; #84, #111, #10 e #2 permanecem abertas, além da #13 |

## 2. Priorização proposta: maior ganho sistêmico

A ordenação abaixo é uma recomendação, não a prioridade formal gravada no Ledger. Preparação técnica pode avançar sem homologação, mas não se autoriza fechamento, publicação ou alteração de gates. O ranking usa alcance transitivo, redução de retrabalho, rastreabilidade e capacidade de liberar os próximos controles; não é estimativa de horas ou custo.

| Onda | Objetivo | EXECs | Critério verificável |
| --- | --- | --- | --- |
| P0.0 | Desbloquear integração da PR #13 | 067, 094, 091 (regressão) | CI completo verde; merge protegido; mesma main; rulesets restauradas; sem bypass |
| P0.1 | Fonte da verdade: inventário/identidade/contrato | 090, 092, 093, 069, 071, 070, 072 | 100% árvore e itens mapeados a EXEC ou HOLD justificado; aliases, contratos, destinos, sem perda |
| P0.2 | Orquestrador, grafo, checkpoints e descoberta | 067, 095, 094, 066 | DAG validado; cobertura por ACT/CHK; seleção incremental; reuso seguro, invalidação transitiva; testes de replay |
| P0.3 | Register único transacional e completude | 091, 073, 074, 075, 076 | Master/Ledger/Counter/Linkage/Delivery/Work Status coerentes; dissenso explícito; zero duplicação; 1261 critérios preservados; candidato sem mudança é no-op |
| P0.4 | Governança e publicação controlada | 063, 068, 077–083, 096–097, 089, 088 | Separar autor/auditor/aprovador; evidência autenticada; rollback; publicação por PR autorizada; auditoria pós-commit; idempotência |
| P1 | Individualização, contratos de pilotos, normas e testes verticais | 047, 064, 065, 084–087, 074, 093 | 137 pilotos e 5480 entregáveis com requisitos, contratos, validadores, testes, normas e evidências conforme aplicabilidade |
| P1 paralela | Revisão de histórico e absorções | 048–049; 001–046; 050–062 via sucessores | Rastrear os 767 critérios históricos/administrativos sem converter MERGED em aprovação |

**Caminho crítico registrado:** 068 → 069 → 070 → 071 → 072 → 073 → 074 → 075 → 076 → 077 → 078 → 079 → 080 → 081 → 082 → 083 → 084 → 085 → 086 → 087; 069 também precede 088/089. 068 possui 21 descendentes únicos, 069 tem 20, 070 tem 17, 071 tem 16, 074 tem 13, 075 tem 12; 063 e 067 têm 10 cada. Na segunda trilha, 090 precede 091/092/094/095 e tem sete descendentes; 092→093, 095→096, 091/093/094/096→097. A fila formal não deve ser reescrita sem decisão; preparar entregas de forma paralela não significa aceitar EXEC antes de suas dependências.

**Desenho:** WF-01-Central (efx-m02.yml) único gatilho → validar regras e SHA → inventário e plano de impacto → vínculo EXEC/ACT/CHK → DAG/checkpoints → executar validadores/testes → evidências/gate por critério → transação de registros → required check JOB017 → proposta PR autorizada JOB018 → auditoria pós-commit. Os 3 auxiliares existentes permanecem chamados por workflow_call. Nada de novo workflow ou bypass. Revisar JOB018 antes de ativar escrita: usa secrets EFX_REGISTER_APP_ID/PRIVATE_KEY, PR automation/efx-register-reconciliation e allowlist de quatro arquivos. Esses secrets não estavam na lista de repository secrets vista na sessão anterior; confirmar se disponíveis por outro escopo. A RS-005 impede o fluxo de push direto/retirada da branch de automação sem desenho compatível. O JOB018 não inclui Ledger, Linkage ou Delivery Matrix na allowlist atual; harmonizar contratos antes de expandir permissões.

## 3. Todas as 97 EXECs — atividades, dependências, status e critérios

P = PARCIAL; - = PENDENTE. Nenhum critério APROVADO. A coluna CHK01 mostra o estado do Ledger; CHK02–12 estão pendentes para todas. CHK13 é a obrigação específica, sempre pendente. "Vínculos" é a contagem do Activity Linkage, não comprovação funcional.

| EXEC | Trilha | Escopo | Estado Ledger | Dependências | Revisão/sucessor candidato | CHK01 | CHK13 específico | Vínculos | Código / testes / CI identificados |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EXEC-000001 | HISTORICAL_REVIEW | M01 register reconciliation validator | IMPLEMENTED_PENDING_EXECUTION | — | EXEC-000048 | P | Validar M01 contra registros válidos e divergentes; comprovar integração | 0 | 10 / 10 / 0 |
| EXEC-000002 | HISTORICAL_REVIEW | M01 register reconciliation tests | IMPLEMENTED_PENDING_EXECUTION | — | EXEC-000048 | P | Reconciliar 11 testes com casos e resultados do M01 | 0 | 5 / 5 / 0 |
| EXEC-000003 | HISTORICAL_REVIEW | Candidate CI and version resolution | PENDING_CI_VERIFICATION | — | EXEC-000048 | P | Comprovar resolução de versões e execução CI correspondente | 0 | 2 / 2 / 0 |
| EXEC-000004 | HISTORICAL_REVIEW | Verify candidate CI and add resolver tests | NEW_TESTS_PENDING_CI | — | EXEC-000048 | P | Validar regressão e casos negativos do resolvedor | 0 | 1 / 1 / 0 |
| EXEC-000005 | HISTORICAL_REVIEW | Verify 15-test CI and implement conservative checkpoint resume | IMPLEMENTED_NOT_INTEGRATED | — | EXEC-000048 | P | Comprovar retomada conservadora integrada sem reutilização inválida | 0 | 0 / 0 / 0 |
| EXEC-000006 | HISTORICAL_REVIEW | Checkpoint resume tests | TESTS_IMPLEMENTED_PENDING_CI | — | EXEC-000048 | P | Validar retomada, invalidação e regressão | 0 | 0 / 0 / 0 |
| EXEC-000007 | HISTORICAL_REVIEW | Dependency fingerprint implementation and five tests | PENDING_CI_AND_INTEGRATION | — | EXEC-000048 | P | Validar fingerprints de dependências e integração | 0 | 0 / 0 / 0 |
| EXEC-000008 | HISTORICAL_REVIEW | Inventory checkpoint fingerprint integration preparation | PENDING_FINGERPRINT_GENERATION | — | EXEC-000048 | P | Reconciliar fingerprints com inventário e origem | 0 | 0 / 0 / 0 |
| EXEC-000009 | HISTORICAL_REVIEW | Inventory checkpoint tests | TESTS_IMPLEMENTED_PENDING_CI | — | EXEC-000048 | P | Validar testes de checkpoint e invalidação | 0 | 0 / 0 / 0 |
| EXEC-000010 | HISTORICAL_REVIEW | Persist inventory fingerprints | PENDING_PYTHON_VERIFICATION | — | EXEC-000048 | P | Recalcular e conferir fingerprints persistidos | 0 | 0 / 0 / 0 |
| EXEC-000011 | HISTORICAL_REVIEW | CI fingerprint verification and activity registry | PENDING_CI_VERIFICATION | — | EXEC-000048 | P | Reconciliar CI, fingerprints e registro de atividades | 0 | 0 / 0 / 0 |
| EXEC-000012 | HISTORICAL_REVIEW | Pinned laboratory inventory and CI observation | SNAPSHOT_RECORDED | — | EXEC-000048 | P | Reconciliar snapshot do laboratório com origem fixada | 0 | 0 / 0 / 0 |
| EXEC-000013 | HISTORICAL_REVIEW | Map pinned lab artifacts to candidate activities | CANDIDATE_MAPPING_RECONCILED | — | EXEC-000048 | P | Validar cobertura do mapeamento de atividades | 0 | 0 / 0 / 0 |
| EXEC-000014 | HISTORICAL_REVIEW | Lab activity mapping validator and five tests | PENDING_CI | — | EXEC-000048 | P | Comprovar testes positivos e negativos do mapeamento | 0 | 0 / 0 / 0 |
| EXEC-000015 | HISTORICAL_REVIEW | Candidate activity closure dependencies and criteria | CANDIDATE_ACYCLIC | — | EXEC-000048 | P | Validar aciclicidade e critérios de encerramento | 0 | 0 / 0 / 0 |
| EXEC-000016 | HISTORICAL_REVIEW | Normative discovery matrix for 75 pilots | CANDIDATE_DISCOVERY_ONLY | — | EXEC-000049 | P | Reconciliar matriz normativa e cobertura dos pilotos | 0 | 0 / 0 / 0 |
| EXEC-000017 | HISTORICAL_REVIEW | M01 reopened expanded master plan and dossier baseline | CANDIDATE_PENDING_RECONCILIATION | — | EXEC-000049 | P | Reconciliar reabertura M01, plano e dossiê | 0 | 0 / 0 / 0 |
| EXEC-000018 | HISTORICAL_REVIEW | Reconcile pilot and normative registers; classify register freshness | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Reconciliar registros normativos, pilotos e atualidade | 0 | 0 / 0 / 0 |
| EXEC-000019 | HISTORICAL_REVIEW | Reconcile activity fronts and execute preliminary bidirectional audit | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Comprovar auditoria bidirecional e tratamento dos achados | 0 | 0 / 0 / 0 |
| EXEC-000020 | HISTORICAL_REVIEW | Pinned lab inventory and complete register file census at snapshot | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Reconciliar censo de registros com árvore fixada | 0 | 0 / 0 / 0 |
| EXEC-000021 | HISTORICAL_REVIEW | Naming deviation inventory and canonical candidate register publication | CANDIDATE_PENDING_MIGRATION | — | EXEC-000049 | P | Validar migração de nomenclatura e referências | 0 | 0 / 0 / 0 |
| EXEC-000022 | HISTORICAL_REVIEW | Canonical resolver candidate and manual immutable snapshots | CANDIDATE_PENDING_CI | — | EXEC-000049 | P | Validar resolvedor canônico e snapshots imutáveis | 0 | 0 / 0 / 0 |
| EXEC-000023 | HISTORICAL_REVIEW | Candidate directory contracts and individual pilot gap census | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Validar contratos de diretórios e lacunas dos pilotos | 0 | 0 / 0 / 0 |
| EXEC-000024 | HISTORICAL_REVIEW | Existing control candidate census and mandatory reuse assessment | CANDIDATE_DISCOVERY | — | EXEC-000049 | P | Reconciliar inventário e decisões de reutilização | 0 | 0 / 0 / 0 |
| EXEC-000025 | HISTORICAL_REVIEW | Review six existing validators and extend resolver without duplicate control | CANDIDATE_PENDING_CI | — | EXEC-000049 | P | Validar seis validadores e extensão sem duplicação | 0 | 0 / 0 / 0 |
| EXEC-000026 | HISTORICAL_REVIEW | Review six pinned main control artifacts and reconcile overlaps | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Resolver sobreposições e testar compatibilidade | 0 | 0 / 0 / 0 |
| EXEC-000027 | HISTORICAL_REVIEW | Review existing register and governance controls | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Validar controles de governança e registros | 0 | 0 / 0 / 0 |
| EXEC-000028 | HISTORICAL_REVIEW | Review existing editorial batch master and regression tests | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Validar controles editoriais e regressão | 0 | 0 / 0 / 0 |
| EXEC-000029 | HISTORICAL_REVIEW | Reconcile existing CONTROL template and enable manual CI trigger | CANDIDATE_PENDING_CI | — | EXEC-000049 | P | Completar contrato CONTROL e testar gatilho manual | 0 | 0 / 0 / 0 |
| EXEC-000030 | HISTORICAL_REVIEW | Inventário inicial de estados e avaliação de compatibilidade para português | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Reconciliar estados e compatibilidade em português | 0 | 0 / 0 / 0 |
| EXEC-000031 | HISTORICAL_REVIEW | Reconciliação da CI anterior e busca nominal inicial de dicionário | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Consolidar dicionário e consumidores | 0 | 0 / 0 / 0 |
| EXEC-000032 | HISTORICAL_REVIEW | Reconciliação de estados históricos em português e CI anterior | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Reconciliar estados históricos e evidências | 0 | 0 / 0 / 0 |
| EXEC-000033 | HISTORICAL_REVIEW | Adequação inicial do validador existente para estados em português | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Validar adaptação do validador e regressão | 0 | 0 / 0 / 0 |
| EXEC-000034 | HISTORICAL_REVIEW | Testes de regressão da homologação bilíngue | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Comprovar regressão bilíngue | 0 | 0 / 0 / 0 |
| EXEC-000035 | HISTORICAL_REVIEW | Homologação técnica da regressão anterior e endurecimento da aprovação humana candidata | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Validar restrições de aprovação humana | 0 | 0 / 0 / 0 |
| EXEC-000036 | HISTORICAL_REVIEW | Validação do vocabulário candidato e reconciliação quantitativa dos estados | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Reconciliar vocabulário e contagens | 0 | 0 / 0 / 0 |
| EXEC-000037 | HISTORICAL_REVIEW | Regressão do vocabulário e distinção de autorização por etapa | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Validar autorização por etapa | 0 | 0 / 0 / 0 |
| EXEC-000038 | HISTORICAL_REVIEW | Restrições contextuais candidatas por etapa e reconciliação da CI | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Validar restrições contextuais por etapa | 0 | 1 / 0 / 0 |
| EXEC-000039 | HISTORICAL_REVIEW | Ampliação das restrições contextuais candidatas e testes | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Validar ampliação das restrições e regressão | 0 | 0 / 0 / 0 |
| EXEC-000040 | HISTORICAL_REVIEW | Explicitação dos oito domínios candidatos e testes de cardinalidade | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Validar oito domínios e cardinalidades | 0 | 0 / 0 / 0 |
| EXEC-000041 | HISTORICAL_REVIEW | Implementação candidata da comparação histórica de estados | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Validar comparação histórica e casos negativos | 0 | 0 / 0 / 0 |
| EXEC-000042 | HISTORICAL_REVIEW | Integração da comparação histórica à CI candidata | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Comprovar integração da comparação à CI | 0 | 0 / 0 / 0 |
| EXEC-000043 | HISTORICAL_REVIEW | Reforço da validação histórica de estados e reconciliação da CI | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Validar reforço histórico e evidências | 0 | 0 / 0 / 0 |
| EXEC-000044 | HISTORICAL_REVIEW | Separação inicial dos jobs de integridade | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Validar separação e dependências dos jobs | 0 | 0 / 0 / 0 |
| EXEC-000045 | HISTORICAL_REVIEW | Reutilização do validador de contratos de objetos na CI 01 | CANDIDATE_PARTIAL | — | EXEC-000049 | P | Comprovar reutilização do validador na CI 01 | 0 | 0 / 0 / 0 |
| EXEC-000046 | HISTORICAL_REVIEW | Integração do metamodelo e planejamento de conclusão | CANDIDATE_PARTIAL | — | EXEC-000047 | P | Validar integração do metamodelo e plano | 0 | 0 / 0 / 0 |
| EXEC-000047 | EXECUTION_QUEUE | Confirmar CI do metamodelo e reconciliar falhas | PARCIAL | — | — | P | Confirmar evidências da CI do metamodelo e dois jobs | 6 | 4 / 1 / 18 |
| EXEC-000048 | EXECUTION_QUEUE | Reconciliar estados históricos EXEC 001–015 e evidências | PARCIAL | — | — | P | Conferir reconciliação das evidências 001–015 sem inferir fechamento funcional | 48 | 3 / 0 / 0 |
| EXEC-000049 | EXECUTION_QUEUE | Reconciliar estados históricos EXEC 016–045 e evidências | PARCIAL | — | — | P | Conferir reconciliação das evidências 016–045 sem inferir fechamento funcional | 0 | 3 / 0 / 0 |
| EXEC-000050 | MERGED_REVIEW | Revisar 118 controles restantes em lotes e resolver quatro sobreposições | MERGED | — | EXEC-000063 | P | Reconciliar ressalvas A01, 140 controles e quatro sobreposições | 0 | 1 / 1 / 0 |
| EXEC-000051 | MERGED_REVIEW | Consolidar dicionário, contratos e consumidores de estados | MERGED | — | EXEC-000063 | P | Consolidar dicionário, contratos e consumidores | 1 | 1 / 1 / 0 |
| EXEC-000052 | MERGED_REVIEW | Validar reabertura, identidade e transições com evidências | MERGED | — | EXEC-000063 | P | Validar reabertura, identidade e transições | 0 | 0 / 0 / 0 |
| EXEC-000053 | MERGED_REVIEW | Migrar estados para português e validar regressão | MERGED | — | EXEC-000063 | P | Migrar estados e comprovar regressão | 0 | 0 / 0 / 0 |
| EXEC-000054 | MERGED_REVIEW | Validar instâncias e templates dos 507 artefatos | MERGED | — | EXEC-000064 | P | Validar instâncias e templates dos 507 artefatos | 3 | 0 / 0 / 0 |
| EXEC-000055 | MERGED_REVIEW | Validar precisão interna, semântica e evidências dos artefatos | MERGED | — | EXEC-000064 | P | Validar precisão interna, semântica e evidências | 0 | 0 / 0 / 0 |
| EXEC-000056 | MERGED_REVIEW | Reconciliar 5480 relações documentais e 137 pilotos | MERGED | — | EXEC-000065 | P | Reconciliar 5480 relações e universo de 137 pilotos | 0 | 0 / 0 / 0 |
| EXEC-000057 | MERGED_REVIEW | Completar mapeamento normativo, incluindo 62 pilotos sem vínculo preliminar | MERGED | — | EXEC-000065 | P | Completar mapeamento normativo e 62 vínculos preliminares ausentes | 0 | 0 / 0 / 0 |
| EXEC-000058 | MERGED_REVIEW | Reconciliar nomenclatura, diretórios, versões e dependências | MERGED | — | EXEC-000066 | P | Reconciliar nomenclatura, diretórios, hashes, versões e dependências | 0 | 0 / 0 / 0 |
| EXEC-000059 | MERGED_REVIEW | Automatizar atualização dos registros, ledger e falhas sem loops | MERGED | — | EXEC-000067 | P | Automatizar registros e falhas sem loops | 0 | 0 / 0 / 0 |
| EXEC-000060 | MERGED_REVIEW | Consolidar as duas CIs no Núcleo e testar ponta a ponta | MERGED | — | EXEC-000067 | P | Consolidar duas CIs e validar ponta a ponta | 0 | 0 / 0 / 0 |
| EXEC-000061 | MERGED_REVIEW | Auditar sequencialmente e em sentido inverso, reconciliar pendências | MERGED | — | EXEC-000068 | P | Auditar em ambos os sentidos e reconciliar ressalvas | 0 | 0 / 0 / 0 |
| EXEC-000062 | MERGED_REVIEW | Preparar homologação humana dos 137 pilotos e decisão de publicação | MERGED | — | EXEC-000068 | P | Homologar pilotos e decisão de publicação com HOLD explícito | 0 | 1 / 1 / 0 |
| EXEC-000063 | EXECUTION_QUEUE | Fundação e governança | PARCIAL | — | — | P | Reconciliar e validar integralmente critérios e pendências herdados de EXEC-000050, EXEC-000051, EXEC-000052, EXEC-000053 | 21 | 6 / 2 / 0 |
| EXEC-000064 | EXECUTION_QUEUE | Qualidade técnica e funcional | PARCIAL | — | — | P | Reconciliar e validar integralmente critérios e pendências herdados de EXEC-000054, EXEC-000055 | 16 | 3 / 0 / 0 |
| EXEC-000065 | EXECUTION_QUEUE | Relacionamentos e normativos | PARCIAL | — | — | P | Reconciliar e validar integralmente critérios e pendências herdados de EXEC-000056, EXEC-000057 | 144 | 3 / 0 / 0 |
| EXEC-000066 | EXECUTION_QUEUE | Integridade arquitetural | PARCIAL | — | — | P | Reconciliar e validar integralmente critérios e pendências herdados de EXEC-000058 | 15 | 2 / 0 / 0 |
| EXEC-000067 | EXECUTION_QUEUE | Automação e integridade contínua | PARCIAL | — | — | P | Reconciliar e validar integralmente critérios e pendências herdados de EXEC-000059, EXEC-000060 | 39 | 7 / 2 / 18 |
| EXEC-000068 | EXECUTION_QUEUE | Auditoria e homologação | PLANEJADO | — | — | P | Reconciliar e validar integralmente critérios e pendências herdados de EXEC-000061, EXEC-000062 | 3 | 2 / 0 / 0 |
| EXEC-000069 | EXECUTION_QUEUE | Reconciliação integral do inventário das duas branches | PLANEJADO | EXEC-000068 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 23 | 8 / 3 / 12 |
| EXEC-000070 | EXECUTION_QUEUE | Classificação de conteúdos duplicados | PLANEJADO | EXEC-000069 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 6 | 2 / 0 / 0 |
| EXEC-000071 | EXECUTION_QUEUE | Artefatos sem vínculos obrigatórios | PLANEJADO | EXEC-000070 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 3 | 3 / 0 / 0 |
| EXEC-000072 | EXECUTION_QUEUE | Artefatos desnecessários e obsoletos | PLANEJADO | EXEC-000071 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 2 | 2 / 0 / 0 |
| EXEC-000073 | EXECUTION_QUEUE | Divergências entre registers | PLANEJADO | EXEC-000072 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 4 | 5 / 2 / 0 |
| EXEC-000074 | EXECUTION_QUEUE | Atividades, pendências e entregáveis | PLANEJADO | EXEC-000073 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 59 | 2 / 0 / 0 |
| EXEC-000075 | EXECUTION_QUEUE | Gate independente de completude | PLANEJADO | EXEC-000074 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 57 | 4 / 0 / 0 |
| EXEC-000076 | EXECUTION_QUEUE | Política de registro de novas atividades | PARCIAL | EXEC-000075 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 4 | 3 / 0 / 0 |
| EXEC-000077 | EXECUTION_QUEUE | Auditoria consolidada e homologação | PLANEJADO | EXEC-000076 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 6 | 2 / 0 / 0 |
| EXEC-000078 | EXECUTION_QUEUE | Segregação de identidades e permissões | PLANEJADO | EXEC-000063, EXEC-000067, EXEC-000077 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 8 | 2 / 0 / 0 |
| EXEC-000079 | EXECUTION_QUEUE | Agente auditor independente | PLANEJADO | EXEC-000078 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 1 | 2 / 0 / 0 |
| EXEC-000080 | EXECUTION_QUEUE | Autenticação de pareceres | PLANEJADO | EXEC-000079 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 1 | 3 / 0 / 0 |
| EXEC-000081 | EXECUTION_QUEUE | Publicação automática condicionada | PLANEJADO | EXEC-000080 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 4 | 3 / 0 / 0 |
| EXEC-000082 | EXECUTION_QUEUE | Auditoria pós-publicação | PLANEJADO | EXEC-000081 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 2 | 4 / 0 / 2 |
| EXEC-000083 | EXECUTION_QUEUE | Testes de segurança e homologação | PLANEJADO | EXEC-000082 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 8 | 3 / 0 / 0 |
| EXEC-000084 | EXECUTION_QUEUE | Reconciliar individualmente as 60 propostas normativas com as atividades existentes e namespaces; preservar origem e disposição de cada item | PLANEJADO | EXEC-000083 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 1 | 2 / 0 / 0 |
| EXEC-000085 | EXECUTION_QUEUE | Investigar metadados de licenciamento e fontes oficiais, incluindo REG-30; bloquear ingestão sem autorização comprovada | PLANEJADO | EXEC-000084 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 2 | 2 / 0 / 0 |
| EXEC-000086 | EXECUTION_QUEUE | Avaliar aplicabilidade, vigência e cobertura normativa por plataforma | PLANEJADO | EXEC-000085 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 22 | 5 / 1 / 0 |
| EXEC-000087 | EXECUTION_QUEUE | Homologar metamodelo normativo e contratos após confronto com estruturas existentes | PLANEJADO | EXEC-000086 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 1 | 2 / 0 / 0 |
| EXEC-000088 | EXECUTION_QUEUE | Verificar SHA-256 dos bytes do catálogo Python e reconciliar expectativas de proveniência | PLANEJADO | EXEC-000069 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 1 | 2 / 0 / 0 |
| EXEC-000089 | EXECUTION_QUEUE | Validar restauração Git e namespace dos diretórios sem duplicar controles | PARCIAL | EXEC-000069 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 6 | 3 / 0 / 0 |
| EXEC-000090 | EXECUTION_QUEUE | Integrar inventário dinâmico ao orquestrador reutilizando current_position e Kernel | PARCIAL | — | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 7 | 2 / 0 / 0 |
| EXEC-000091 | EXECUTION_QUEUE | Integrar reconciliação automática de registers em modo candidato, com idempotência e proveniência | PARCIAL | EXEC-000090 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 7 | 4 / 0 / 10 |
| EXEC-000092 | EXECUTION_QUEUE | Integrar identidade de artefato, versões e aliases históricos sem renumeração | PLANEJADO | EXEC-000090 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 8 | 3 / 0 / 0 |
| EXEC-000093 | EXECUTION_QUEUE | Integrar validação referencial e contratos aplicáveis, incluindo lacuna EXEC | PLANEJADO | EXEC-000092 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 5 | 3 / 0 / 0 |
| EXEC-000094 | EXECUTION_QUEUE | Integrar descoberta de scripts, testes, workflows e cobertura CI | PARCIAL | EXEC-000090 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 36 | 7 / 1 / 10 |
| EXEC-000095 | EXECUTION_QUEUE | Integrar resolução de dependências e checkpoint_resume com invalidação transitiva | PARCIAL | EXEC-000090 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 10 | 3 / 0 / 0 |
| EXEC-000096 | EXECUTION_QUEUE | Integrar contratos do executor e auditor independente ao orquestrador | PLANEJADO | EXEC-000095 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 2 | 2 / 0 / 0 |
| EXEC-000097 | EXECUTION_QUEUE | Integrar publicação condicionada e auditoria pós-commit sem autorreferência | PLANEJADO | EXEC-000091, EXEC-000093, EXEC-000094, EXEC-000096 | — | - | Reconciliar e validar critérios e pendências herdados, quando aplicáveis | 2 | 3 / 0 / 5 |

### Critérios comuns CHK01–12

| Critério | Descrição | Parciais no Ledger | Pendentes |
| --- | --- | --- | --- |
| CHK-01 | Escopo identificado | 68 | 29 |
| CHK-02 | Atividades e subatividades reconciliadas | 0 | 97 |
| CHK-03 | Entregáveis identificados e versionados | 0 | 97 |
| CHK-04 | Dependências verificadas | 0 | 97 |
| CHK-05 | Reutilização de controles avaliada | 0 | 97 |
| CHK-06 | Contratos aplicáveis validados | 0 | 97 |
| CHK-07 | Implementação técnica comprovada | 0 | 97 |
| CHK-08 | Testes aplicáveis comprovados | 0 | 97 |
| CHK-09 | CI vinculada ao escopo | 0 | 97 |
| CHK-10 | Ressalvas formalizadas | 0 | 97 |
| CHK-11 | Registros reconciliados | 0 | 97 |
| CHK-12 | Revisão e homologação aplicável | 0 | 97 |

CHK13 é individual por EXEC e consta na tabela acima.

## 4. Camadas horizontais, verticais, módulos e grupos

Cada linha é um vínculo candidato, não certificado; EXECs se repetem entre linhas. A contagem de critérios usa 13 por EXEC, inclusive históricos/MERGED. Os nomes funcionais das verticais vêm do handoff. Nas horizontais sem frente M01 explícita, a lacuna deve ser tratada e não preenchida com nome inventado.

### Horizontais H01–H16

| ID | Assunto / frentes M01 | Responsável candidato | EXECs vinculadas | Nº EXEC | Critérios | Parciais | Pendentes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H01 | policy, rule, risk-exception, service-order, change | EXEC-000063 | EXEC-000063, EXEC-000075, EXEC-000076 | 3 | 39 | 1 | 38 |
| H02 | architecture, architecture-layer, directory, technology, contract, package | EXEC-000066 | EXEC-000066, EXEC-000089, EXEC-000090, EXEC-000093 | 4 | 52 | 1 | 51 |
| H03 | object-type, artifact-type, requirement, metamodel, dictionary, template, template-field, field-rationale | EXEC-000047 | EXEC-000047, EXEC-000074, EXEC-000051, EXEC-000063, EXEC-000054, EXEC-000087, EXEC-000093 | 7 | 91 | 4 | 87 |
| H04 | inventory, naming, identity, migration, version, artifact-work-status | EXEC-000069 | EXEC-000069, EXEC-000090, EXEC-000063, EXEC-000092, EXEC-000091 | 5 | 65 | 1 | 64 |
| H05 | Sem frente explícita | EXEC-000083 | EXEC-000083, EXEC-000078, EXEC-000088, EXEC-000089, EXEC-000094, EXEC-000095 | 6 | 78 | 0 | 78 |
| H06 | Sem frente explícita | EXEC-000066 | EXEC-000066, EXEC-000064, EXEC-000074, EXEC-000093 | 4 | 52 | 2 | 50 |
| H07 | validator, updater, generator, dependency | EXEC-000067 | EXEC-000067, EXEC-000094, EXEC-000091, EXEC-000095, EXEC-000075 | 5 | 65 | 1 | 64 |
| H08 | control, script, workflow | EXEC-000094 | EXEC-000094, EXEC-000067 | 2 | 26 | 1 | 25 |
| H09 | pilot, test | EXEC-000064 | EXEC-000064, EXEC-000065, EXEC-000074, EXEC-000094 | 4 | 52 | 2 | 50 |
| H10 | roadmap | EXEC-000074 | EXEC-000074 | 1 | 13 | 0 | 13 |
| H11 | design-system, component, design-token | EXEC-000074 | EXEC-000074, EXEC-000064 | 2 | 26 | 1 | 25 |
| H12 | documentation, activity-deliverable | EXEC-000074 | EXEC-000074 | 1 | 13 | 0 | 13 |
| H13 | external-normative, internal-standard, applicability, license, validity | EXEC-000086 | EXEC-000086, EXEC-000084, EXEC-000085, EXEC-000063 | 4 | 52 | 1 | 51 |
| H14 | evidence, approval, planning-integrity | EXEC-000075 | EXEC-000075, EXEC-000082, EXEC-000080, EXEC-000076 | 4 | 52 | 0 | 52 |
| H15 | Sem frente explícita | EXEC-000089 | EXEC-000089, EXEC-000078, EXEC-000083 | 3 | 39 | 0 | 39 |
| H16 | Sem frente explícita | EXEC-000097 | EXEC-000097, EXEC-000068, EXEC-000077, EXEC-000096 | 4 | 52 | 1 | 51 |

### Verticais E01–E12

| ID | Assunto / frentes M01 | Responsável candidato | EXECs vinculadas | Nº EXEC | Critérios | Parciais | Pendentes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | Cadastro e matriz bilíngue | EXEC-000047 | EXEC-000047, EXEC-000064, EXEC-000065, EXEC-000071, EXEC-000074, EXEC-000093 | 6 | 78 | 3 | 75 |
| E02 | Inativos excluídos e regressão | EXEC-000047 | EXEC-000047, EXEC-000064, EXEC-000075, EXEC-000093 | 4 | 52 | 2 | 50 |
| E03 | Idiomas, perfis, variantes e contexto Excel | EXEC-000064 | EXEC-000064, EXEC-000066, EXEC-000074, EXEC-000093 | 4 | 52 | 2 | 50 |
| E04 | Conflitos e pareceres | EXEC-000069 | EXEC-000069, EXEC-000070, EXEC-000073, EXEC-000075 | 4 | 52 | 0 | 52 |
| E05 | 54 casos G2 | EXEC-000064 | EXEC-000064, EXEC-000067, EXEC-000074, EXEC-000075, EXEC-000094 | 5 | 65 | 2 | 63 |
| E06 | 146 casos G3 | EXEC-000064 | EXEC-000064, EXEC-000067, EXEC-000074, EXEC-000075, EXEC-000094 | 5 | 65 | 2 | 63 |
| E07 | 146 casos G4 | EXEC-000064 | EXEC-000064, EXEC-000067, EXEC-000074, EXEC-000075, EXEC-000094 | 5 | 65 | 2 | 63 |
| E08 | Interface e acessibilidade | EXEC-000064 | EXEC-000064, EXEC-000074, EXEC-000075 | 3 | 39 | 1 | 38 |
| E09 | CSP, hashes, build/restore | EXEC-000078 | EXEC-000078, EXEC-000083, EXEC-000088, EXEC-000089, EXEC-000094, EXEC-000095 | 6 | 78 | 0 | 78 |
| E10 | Liberação/retirada | EXEC-000068 | EXEC-000068, EXEC-000077, EXEC-000078, EXEC-000079, EXEC-000080, EXEC-000081, EXEC-000082, EXEC-000083, EXEC-000096, EXEC-000097 | 10 | 130 | 1 | 129 |
| E11 | Quatro exercícios, direitos, validação | EXEC-000064 | EXEC-000064, EXEC-000074, EXEC-000085, EXEC-000086 | 4 | 52 | 1 | 51 |
| E12 | 38 exemplos, direitos e validação | EXEC-000064 | EXEC-000064, EXEC-000074, EXEC-000085, EXEC-000086 | 4 | 52 | 1 | 51 |

### Módulos M01–M12

| ID | Assunto / frentes M01 | Responsável candidato | EXECs vinculadas | Nº EXEC | Critérios | Parciais | Pendentes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M01 | Checkpoint imutável, equivalência semântica | EXEC-000063 | EXEC-000063 | 1 | 13 | 1 | 12 |
| M02 | Destinação, dependências, formatos e backup | EXEC-000069 | EXEC-000069 | 1 | 13 | 0 | 13 |
| M03 | Absorção requisito a requisito | EXEC-000076 | EXEC-000076 | 1 | 13 | 0 | 13 |
| M04 | Contratos de pilotos e governança | EXEC-000065 | EXEC-000065 | 1 | 13 | 1 | 12 |
| M05 | Identidade, licença e vigência | EXEC-000086 | EXEC-000086 | 1 | 13 | 0 | 13 |
| M06 | Resultados esperados, tolerâncias, Excel nativo | EXEC-000064 | EXEC-000064 | 1 | 13 | 1 | 12 |
| M07 | Validadores/autorização autenticada | EXEC-000067 | EXEC-000067 | 1 | 13 | 1 | 12 |
| M08 | Dossiês e critérios | EXEC-000074 | EXEC-000074 | 1 | 13 | 0 | 13 |
| M09 | Conflitos/destinação | EXEC-000070 | EXEC-000070 | 1 | 13 | 0 | 13 |
| M10 | Requisito/código/teste/evidência | EXEC-000094 | EXEC-000094 | 1 | 13 | 0 | 13 |
| M11 | Homologação NO-GO | EXEC-000077 | EXEC-000077 | 1 | 13 | 0 | 13 |
| M12 | Backup e autorização | EXEC-000089 | EXEC-000089 | 1 | 13 | 0 | 13 |

### Grupos de controle

| ID | Assunto / frentes M01 | Responsável candidato | EXECs vinculadas | Nº EXEC | Critérios | Parciais | Pendentes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A01-A18 | — | EXEC-000067 | EXEC-000067, EXEC-000090, EXEC-000091, EXEC-000092, EXEC-000093, EXEC-000094, EXEC-000095, EXEC-000096, EXEC-000097 | 9 | 117 | 1 | 116 |
| AUT01-AUT22 | — | EXEC-000094 | EXEC-000094, EXEC-000067, EXEC-000095, EXEC-000096, EXEC-000097 | 5 | 65 | 1 | 64 |
| PT01-PT24 | — | EXEC-000075 | EXEC-000075, EXEC-000064, EXEC-000066, EXEC-000067 | 4 | 52 | 3 | 49 |
| G01-G20 | — | EXEC-000075 | EXEC-000075, EXEC-000068, EXEC-000077, EXEC-000082 | 4 | 52 | 1 | 51 |
| PIL | — | EXEC-000065 | EXEC-000065, EXEC-000071, EXEC-000074, EXEC-000086, EXEC-000093 | 5 | 65 | 1 | 64 |
| D01-D40 | — | EXEC-000074 | EXEC-000074, EXEC-000093 | 2 | 26 | 0 | 26 |
| REG | — | EXEC-000073 | EXEC-000073, EXEC-000084, EXEC-000085, EXEC-000086, EXEC-000087, EXEC-000091 | 6 | 78 | 0 | 78 |
| JOB | — | EXEC-000094 | EXEC-000094, EXEC-000067, EXEC-000096 | 3 | 39 | 1 | 38 |
| ART | — | EXEC-000069 | EXEC-000069, EXEC-000071, EXEC-000072, EXEC-000074, EXEC-000092 | 5 | 65 | 0 | 65 |
| LEGACY-001-046 | — | EXEC-000048 | EXEC-000048, EXEC-000049, EXEC-000063, EXEC-000064, EXEC-000065, EXEC-000066, EXEC-000067, EXEC-000068 | 8 | 104 | 8 | 96 |

## 5. Todas as 264 demais pendências da matriz de entrega

Registro DERIVED_HOLD_REVIEW. As linhas de gate/handoff são obrigações, não novos IDs EXEC; a alocação de novo ID só deve ocorrer após deduplicação, conforme política.

### 48 frentes M01

| Ref | Assunto | Dono candidato | Estado registrado |
| --- | --- | --- | --- |
| M01-R01 | inventory | EXEC-000069 | PLANNED |
| M01-R02 | architecture | EXEC-000066 | PLANNED |
| M01-R03 | architecture-layer | EXEC-000066 | PLANNED |
| M01-R04 | directory | EXEC-000066 | PLANNED |
| M01-R05 | technology | EXEC-000066 | PLANNED |
| M01-R06 | object-type | EXEC-000047 | PLANNED |
| M01-R07 | artifact-type | EXEC-000071 | PLANNED |
| M01-R08 | naming | EXEC-000063 | PLANNED |
| M01-R09 | identity | EXEC-000092 | PLANNED |
| M01-R10 | pilot | EXEC-000065 | PLANNED |
| M01-R11 | external-normative | EXEC-000084 | PLANNED |
| M01-R12 | internal-standard | EXEC-000063 | PLANNED |
| M01-R13 | applicability | EXEC-000086 | PLANNED |
| M01-R14 | requirement | EXEC-000074 | PLANNED |
| M01-R15 | metamodel | EXEC-000047 | PLANNED |
| M01-R16 | dictionary | EXEC-000051 | PLANNED |
| M01-R17 | template | EXEC-000054 | PLANNED |
| M01-R18 | template-field | EXEC-000054 | PLANNED |
| M01-R19 | field-rationale | EXEC-000054 | PLANNED |
| M01-R20 | contract | EXEC-000093 | PLANNED |
| M01-R21 | documentation | EXEC-000074 | PLANNED |
| M01-R22 | design-system | EXEC-000074 | PLANNED |
| M01-R23 | component | EXEC-000064 | PLANNED |
| M01-R24 | design-token | EXEC-000074 | PLANNED |
| M01-R25 | policy | EXEC-000063 | PLANNED |
| M01-R26 | rule | EXEC-000063 | PLANNED |
| M01-R27 | control | EXEC-000094 | PLANNED |
| M01-R28 | validator | EXEC-000067 | PLANNED |
| M01-R29 | updater | EXEC-000091 | PLANNED |
| M01-R30 | generator | EXEC-000067 | PLANNED |
| M01-R31 | dependency | EXEC-000095 | PLANNED |
| M01-R32 | package | EXEC-000066 | PLANNED |
| M01-R33 | script | EXEC-000094 | PLANNED |
| M01-R34 | test | EXEC-000064 | PLANNED |
| M01-R35 | workflow | EXEC-000067 | PLANNED |
| M01-R36 | evidence | EXEC-000075 | PLANNED |
| M01-R37 | license | EXEC-000085 | PLANNED |
| M01-R38 | migration | EXEC-000092 | PLANNED |
| M01-R39 | version | EXEC-000092 | PLANNED |
| M01-R40 | validity | EXEC-000086 | PLANNED |
| M01-R41 | risk-exception | EXEC-000063 | PLANNED |
| M01-R42 | approval | EXEC-000080 | PLANNED |
| M01-R43 | service-order | EXEC-000076 | PLANNED |
| M01-R44 | activity-deliverable | EXEC-000074 | PLANNED |
| M01-R45 | change | EXEC-000076 | PLANNED |
| M01-R46 | roadmap | EXEC-000074 | PLANNED |
| M01-R47 | artifact-work-status | EXEC-000091 | PLANNED |
| M01-R48 | planning-integrity | EXEC-000075 | PLANNED |

### 20 gates globais

| Ref | Assunto | Dono candidato | Estado registrado |
| --- | --- | --- | --- |
| G01 | 14/14 branches inventariadas | EXEC-000075 | NO_RECORDED_CLOSURE |
| G02 | 100% commits destinados | EXEC-000075 | NO_RECORDED_CLOSURE |
| G03 | equivalência/integração comprovada | EXEC-000075 | NO_RECORDED_CLOSURE |
| G04 | 18/18 automações | EXEC-000075 | NO_RECORDED_CLOSURE |
| G05 | 120/120 requisitos reconciliados | EXEC-000075 | NO_RECORDED_CLOSURE |
| G06 | 38/38 EXECs resolvidas ou HOLD justificado (HOLD não é conclusão) | EXEC-000075 | NO_RECORDED_CLOSURE |
| G07 | delta zero | EXEC-000075 | NO_RECORDED_CLOSURE |
| G08 | registers consistentes | EXEC-000075 | NO_RECORDED_CLOSURE |
| G09 | artefatos reconciliados | EXEC-000075 | NO_RECORDED_CLOSURE |
| G10 | zero duplicidades injustificadas | EXEC-000075 | NO_RECORDED_CLOSURE |
| G11 | testes obrigatórios PASS | EXEC-000075 | NO_RECORDED_CLOSURE |
| G12 | nativos aplicáveis PASS | EXEC-000075 | NO_RECORDED_CLOSURE |
| G13 | segurança PASS | EXEC-000075 | NO_RECORDED_CLOSURE |
| G14 | rollback PASS | EXEC-000075 | NO_RECORDED_CLOSURE |
| G15 | ausência perdas | EXEC-000075 | NO_RECORDED_CLOSURE |
| G16 | pós-integração PASS | EXEC-000075 | NO_RECORDED_CLOSURE |
| G17 | evidências rastreáveis | EXEC-000075 | NO_RECORDED_CLOSURE |
| G18 | zero bloqueios técnicos automatizáveis | EXEC-000075 | NO_RECORDED_CLOSURE |
| G19 | homologação separada | EXEC-000075 | NO_RECORDED_CLOSURE |
| G20 | desativação certificada e autorizada | EXEC-000075 | NO_RECORDED_CLOSURE |

### 30 revisões de mapeamento

| Ref | Assunto | Status | Revisão candidata | Apoio | Aceite proposto |
| --- | --- | --- | --- | --- | --- |
| AUT-06.01 | 1FN | HOLD_MAPPING | EXEC-000047 | EXEC-000051, EXEC-000093 | Validar modelos e dependências com exemplos conformes e contraexemplos para a regra. |
| AUT-06.02 | 2FN/3FN | HOLD_MAPPING | EXEC-000047 | EXEC-000051, EXEC-000093 | Validar modelos e dependências com exemplos conformes e contraexemplos para a regra. |
| AUT-06.03 | BCNF | HOLD_MAPPING | EXEC-000047 | EXEC-000051, EXEC-000093 | Validar modelos e dependências com exemplos conformes e contraexemplos para a regra. |
| AUT-06.04 | 4FN/5FN | HOLD_MAPPING | EXEC-000047 | EXEC-000051, EXEC-000093 | Validar modelos e dependências com exemplos conformes e contraexemplos para a regra. |
| AUT-06.05 | decomposição sem perda e preservação de dependências | HOLD_MAPPING | EXEC-000047 | EXEC-000051, EXEC-000093 | Validar modelos e dependências com exemplos conformes e contraexemplos para a regra. |
| AUT-12.01 | Interface provedores | HOLD_MAPPING | EXEC-000066 | EXEC-000063, EXEC-000093 | Decidir aplicabilidade de IA ao motor determinístico e documentar escopo e limites antes de implementar. |
| AUT-12.02 | adaptador | HOLD_MAPPING | EXEC-000066 | EXEC-000063, EXEC-000093 | Decidir aplicabilidade de IA ao motor determinístico e documentar escopo e limites antes de implementar. |
| AUT-12.03 | escopo | HOLD_MAPPING | EXEC-000066 | EXEC-000063, EXEC-000093 | Decidir aplicabilidade de IA ao motor determinístico e documentar escopo e limites antes de implementar. |
| AUT-12.04 | validação de propostas | HOLD_MAPPING | EXEC-000066 | EXEC-000063, EXEC-000093 | Decidir aplicabilidade de IA ao motor determinístico e documentar escopo e limites antes de implementar. |
| AUT-12.05 | orçamento | HOLD_MAPPING | EXEC-000066 | EXEC-000063, EXEC-000093 | Decidir aplicabilidade de IA ao motor determinístico e documentar escopo e limites antes de implementar. |
| AUT-13.05 | Windows/Linux | HOLD_MAPPING | EXEC-000064 | EXEC-000094 | Comparar as mesmas suítes no Windows e Linux no mesmo SHA. |
| AUT-17.03 | custos | HOLD_MAPPING | EXEC-000067 | EXEC-000094 | Registrar consumo por execução e distinguir estimativa de custo medido. |
| SYNC-01 | Inventário integral | REVIEW_SCOPE | EXEC-000090 | EXEC-000069 | Comparar árvore Git e inventário e justificar diferenças |
| SYNC-02 | Conciliação de fontes | REVIEW_SCOPE | EXEC-000073 | EXEC-000091 | Detectar divergências entre registros e fonte independente |
| SYNC-03 | Requisitos omitidos | REVIEW_SCOPE | EXEC-000074 | EXEC-000075 | Preservar os 12 HOLD_MAPPING e sinalizar descarte sem decisão |
| SYNC-04 | Impacto entre camadas | REVIEW_SCOPE | EXEC-000095 | EXEC-000066 | Invalidar consumidores transitivos em mudança de contrato |
| SYNC-05 | Renomeações | REVIEW_SCOPE | EXEC-000092 | EXEC-000058 | Preservar identidade e resolver referências antigas |
| SYNC-06 | Atividades e EXECs | REVIEW_SCOPE | EXEC-000074 | EXEC-000076 | Distinguir vínculo oficial, candidato e ausente |
| SYNC-07 | Duplicidades | REVIEW_SCOPE | EXEC-000070 | EXEC-000055 | Preservar referência canônica e verificar equivalência funcional |
| SYNC-08 | Busca de implementações | REVIEW_SCOPE | EXEC-000071 | EXEC-000094 | Relacionar código, requisito, consumidor e teste |
| SYNC-09 | Branches e ZIPs | REVIEW_SCOPE | EXEC-000069 | EXEC-000090 | Separar histórico, código inédito e variantes por origem |
| SYNC-10 | Metamodelos e dicionários | REVIEW_SCOPE | EXEC-000047 | EXEC-000051 | Verificar campos, tipos, chaves e definições |
| SYNC-11 | Contratos e dependências | REVIEW_SCOPE | EXEC-000093 | EXEC-000095 | Detectar referências inválidas e ciclos |
| SYNC-12 | Cobertura real no CI | REVIEW_SCOPE | EXEC-000094 | EXEC-000064 | Separar alcance estático e execução observada |
| SYNC-13 | Atualização dos registros | REVIEW_SCOPE | EXEC-000091 | EXEC-000059 | Reprocessar sem diferença nem laço de publicação |
| SYNC-14 | Documentação derivada | REVIEW_SCOPE | EXEC-000056 | EXEC-000074 | Reconciliar relações documentais e localizar referências obsoletas |
| SYNC-15 | Publicação e reversão | REVIEW_SCOPE | EXEC-000097 | EXEC-000081 | Bloquear publicação parcial e verificar recuperação em teste |
| SYNC-16 | Completude independente | REVIEW_SCOPE | EXEC-000075 | EXEC-000079 | Falhar em caso de omissão reproduzida pelo gerador |
| SYNC-17 | Regressão de inventário | REVIEW_SCOPE | EXEC-000064 | EXEC-000069 | Detectar redução injustificada da população |
| SYNC-18 | Implementação e certificação | REVIEW_SCOPE | EXEC-000075 | EXEC-000068 | Bloquear conclusão sem evidência e decisão aplicável |

### 24 itens de handoff

| Ref | Assunto | Dono candidato | Estado registrado |
| --- | --- | --- | --- |
| PT01 | delta4 contador | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT02 | escopo artefatos×árvore | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT03 | diagnósticos sem fechamento | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT04 | checkpoint corrente | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT05 | retomada persistente | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT06 | propagação da árvore candidata | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT07 | evidências específicas | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT08 | autenticação pareceres | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT09 | testes nativos Excel (346 previstos) | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT10 | dependências dinâmicas | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT11 | classificação | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT12 | aliases semânticos | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT13 | licenças e fontes | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT14 | backup externo/restauração | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT15 | redundância | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT16 | entrada única no efx-m02.yml | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT17 | divisão operacional | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT18 | desativação branches | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT19 | segurança publicação | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT20 | fechamento macrolotes | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT21 | reuso evidências entre commits | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT22 | impacto incremental | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT23 | 120 requisitos | EXEC-000075 | NO_RECORDED_CLOSURE |
| PT24 | ZIPs candidatos | EXEC-000075 | NO_RECORDED_CLOSURE |

### 5 pendências do plano

| Ref | Assunto | Dono candidato | Estado registrado |
| --- | --- | --- | --- |
| PLAN-01 | Reconcile complete supplied normative catalogue and CORE modules | — | PENDING |
| PLAN-02 | Individualize remaining physical and logical types | — | PENDING |
| PLAN-03 | Assign candidate paths, names, dependencies and acceptance criteria per deliverable | — | PENDING |
| PLAN-04 | Define audit criteria with owner | — | PENDING |
| PLAN-05 | Validate planning register and CI | — | PENDING |

### 137 pilotos sem contrato

| Ref | Assunto | Dono candidato | Estado registrado |
| --- | --- | --- | --- |
| PIL-ACTIVITY_REGISTER | ACTIVITY_REGISTER | EXEC-000065 | DRAFT |
| PIL-CHECKSUM_MANIFEST | CHECKSUM_MANIFEST | EXEC-000065 | DRAFT |
| PIL-CODEOWNERS | CODEOWNERS | EXEC-000065 | DRAFT |
| PIL-CSS | CSS | EXEC-000065 | DRAFT |
| PIL-DELIVERY_REGISTER | DELIVERY_REGISTER | EXEC-000065 | DRAFT |
| PIL-FONT_TTF | FONT_TTF | EXEC-000065 | DRAFT |
| PIL-FONT_WOFF2 | FONT_WOFF2 | EXEC-000065 | DRAFT |
| PIL-GITHUB_WORKFLOW | GITHUB_WORKFLOW | EXEC-000065 | DRAFT |
| PIL-GIT_ATTRIBUTES | GIT_ATTRIBUTES | EXEC-000065 | DRAFT |
| PIL-GIT_IGNORE | GIT_IGNORE | EXEC-000065 | DRAFT |
| PIL-HISTORICAL_RECORD | HISTORICAL_RECORD | EXEC-000065 | DRAFT |
| PIL-HTML | HTML | EXEC-000065 | DRAFT |
| PIL-IMAGE_JPEG | IMAGE_JPEG | EXEC-000065 | DRAFT |
| PIL-IMAGE_PNG | IMAGE_PNG | EXEC-000065 | DRAFT |
| PIL-IMAGE_WEBP | IMAGE_WEBP | EXEC-000065 | DRAFT |
| PIL-ISSUE_TEMPLATE | ISSUE_TEMPLATE | EXEC-000065 | DRAFT |
| PIL-JAVASCRIPT | JAVASCRIPT | EXEC-000065 | DRAFT |
| PIL-JAVASCRIPT_COMMONJS | JAVASCRIPT_COMMONJS | EXEC-000065 | DRAFT |
| PIL-JSON_OTHER | JSON_OTHER | EXEC-000065 | DRAFT |
| PIL-JSON_SCHEMA | JSON_SCHEMA | EXEC-000065 | DRAFT |
| PIL-JSX | JSX | EXEC-000065 | DRAFT |
| PIL-MARKDOWN | MARKDOWN | EXEC-000065 | DRAFT |
| PIL-MATERIAL_MTL | MATERIAL_MTL | EXEC-000065 | DRAFT |
| PIL-MESH_OBJ | MESH_OBJ | EXEC-000065 | DRAFT |
| PIL-PRODUCT_DATA | PRODUCT_DATA | EXEC-000065 | DRAFT |
| PIL-PYTHON | PYTHON | EXEC-000065 | DRAFT |
| PIL-PYTHON_TEST | PYTHON_TEST | EXEC-000065 | DRAFT |
| PIL-PYTHON_TOOL | PYTHON_TOOL | EXEC-000065 | DRAFT |
| PIL-REACT_SOURCE_EXTENSIONLESS | REACT_SOURCE_EXTENSIONLESS | EXEC-000065 | DRAFT |
| PIL-REGISTER_ARCHITECTURE | REGISTER_ARCHITECTURE | EXEC-000065 | DRAFT |
| PIL-REGISTER_AUDIT_REMEDIATION | REGISTER_AUDIT_REMEDIATION | EXEC-000065 | DRAFT |
| PIL-REGISTER_AUTHORIZATION | REGISTER_AUTHORIZATION | EXEC-000065 | DRAFT |
| PIL-REGISTER_BASELINE | REGISTER_BASELINE | EXEC-000065 | DRAFT |
| PIL-REGISTER_COMMITS | REGISTER_COMMITS | EXEC-000065 | DRAFT |
| PIL-REGISTER_ENSAIOS | REGISTER_ENSAIOS | EXEC-000065 | DRAFT |
| PIL-REGISTER_EXECUCAO_TECNICA | REGISTER_EXECUCAO_TECNICA | EXEC-000065 | DRAFT |
| PIL-REGISTER_FONTES | REGISTER_FONTES | EXEC-000065 | DRAFT |
| PIL-REGISTER_G2_CASOS | REGISTER_G2_CASOS | EXEC-000065 | DRAFT |
| PIL-REGISTER_G2_FONTES | REGISTER_G2_FONTES | EXEC-000065 | DRAFT |
| PIL-REGISTER_G3_CASOS | REGISTER_G3_CASOS | EXEC-000065 | DRAFT |
| PIL-REGISTER_G4_CASOS | REGISTER_G4_CASOS | EXEC-000065 | DRAFT |
| PIL-REGISTER_GATES | REGISTER_GATES | EXEC-000065 | DRAFT |
| PIL-REGISTER_GIT_GOVERNANCE | REGISTER_GIT_GOVERNANCE | EXEC-000065 | DRAFT |
| PIL-REGISTER_INCIDENTS_AUDITS | REGISTER_INCIDENTS_AUDITS | EXEC-000065 | DRAFT |
| PIL-REGISTER_MASTER | REGISTER_MASTER | EXEC-000065 | DRAFT |
| PIL-REGISTER_MATRIZ_G1 | REGISTER_MATRIZ_G1 | EXEC-000065 | DRAFT |
| PIL-REGISTER_METAMODEL | REGISTER_METAMODEL | EXEC-000065 | DRAFT |
| PIL-REGISTER_OBJECT_CONTRACTS | REGISTER_OBJECT_CONTRACTS | EXEC-000065 | DRAFT |
| PIL-REGISTER_PLANNING | REGISTER_PLANNING | EXEC-000065 | DRAFT |
| PIL-REGISTER_POSITION | REGISTER_POSITION | EXEC-000065 | DRAFT |
| PIL-REGISTER_RASTREABILIDADE | REGISTER_RASTREABILIDADE | EXEC-000065 | DRAFT |
| PIL-REGISTER_REPOSITORY_INVENTORY | REGISTER_REPOSITORY_INVENTORY | EXEC-000065 | DRAFT |
| PIL-REGISTER_RISCOS | REGISTER_RISCOS | EXEC-000065 | DRAFT |
| PIL-REGISTER_WORK_STATUS | REGISTER_WORK_STATUS | EXEC-000065 | DRAFT |
| PIL-TEST_FIXTURE | TEST_FIXTURE | EXEC-000065 | DRAFT |
| PIL-TEXT | TEXT | EXEC-000065 | DRAFT |
| PIL-XML | XML | EXEC-000065 | DRAFT |
| PIL-ZIP | ZIP | EXEC-000065 | DRAFT |
| PIL-NPM_PACKAGE | NPM_PACKAGE | EXEC-000065 | DRAFT |
| PIL-NPM_LOCK | NPM_LOCK | EXEC-000065 | DRAFT |
| PIL-PYTHON_PACKAGE | PYTHON_PACKAGE | EXEC-000065 | DRAFT |
| PIL-PYTHON_REQUIREMENTS | PYTHON_REQUIREMENTS | EXEC-000065 | DRAFT |
| PIL-SERVICE_ORDER | SERVICE_ORDER | EXEC-000065 | DRAFT |
| PIL-NORMATIVE_ATOMIC_REQUIREMENT | NORMATIVE_ATOMIC_REQUIREMENT | EXEC-000065 | DRAFT |
| PIL-INTERNAL_REPORT | INTERNAL_REPORT | EXEC-000065 | DRAFT |
| PIL-CONTROLLED_DOCUMENT | CONTROLLED_DOCUMENT | EXEC-000065 | DRAFT |
| PIL-POLICY | POLICY | EXEC-000065 | DRAFT |
| PIL-RULE | RULE | EXEC-000065 | DRAFT |
| PIL-CONTROL | CONTROL | EXEC-000065 | DRAFT |
| PIL-DICTIONARY | DICTIONARY | EXEC-000065 | DRAFT |
| PIL-META_METAMODEL | META_METAMODEL | EXEC-000065 | DRAFT |
| PIL-APPROVAL | APPROVAL | EXEC-000065 | DRAFT |
| PIL-ROOT_OF_TRUST | ROOT_OF_TRUST | EXEC-000065 | DRAFT |
| PIL-KERNEL | KERNEL | EXEC-000065 | DRAFT |
| PIL-WORK_STATUS_REGISTER | WORK_STATUS_REGISTER | EXEC-000065 | DRAFT |
| PIL-DIRECTORY_CONTRACT | DIRECTORY_CONTRACT | EXEC-000065 | PLANNED |
| PIL-ARCHITECTURE_PREFIX | ARCHITECTURE_PREFIX | EXEC-000065 | PLANNED |
| PIL-DIRECTORY_PREFIX | DIRECTORY_PREFIX | EXEC-000065 | PLANNED |
| PIL-FILENAME_VALIDATOR | FILENAME_VALIDATOR | EXEC-000065 | PLANNED |
| PIL-PATH_CONSISTENCY | PATH_CONSISTENCY | EXEC-000065 | PLANNED |
| PIL-VERSION_TRANSITION | VERSION_TRANSITION | EXEC-000065 | PLANNED |
| PIL-VERSION_SNAPSHOT | VERSION_SNAPSHOT | EXEC-000065 | PLANNED |
| PIL-VERSION_RETENTION | VERSION_RETENTION | EXEC-000065 | PLANNED |
| PIL-ARCHIVE_LIFECYCLE | ARCHIVE_LIFECYCLE | EXEC-000065 | PLANNED |
| PIL-AUTOMATED_DISPOSAL | AUTOMATED_DISPOSAL | EXEC-000065 | PLANNED |
| PIL-LEGAL_HOLD | LEGAL_HOLD | EXEC-000065 | PLANNED |
| PIL-POST_COMMIT_RECONCILIATION | POST_COMMIT_RECONCILIATION | EXEC-000065 | PLANNED |
| PIL-RETENTION_SCHEDULER | RETENTION_SCHEDULER | EXEC-000065 | PLANNED |
| PIL-HISTORICAL_METADATA | HISTORICAL_METADATA | EXEC-000065 | PLANNED |
| PIL-ARTIFACT_RESTORATION | ARTIFACT_RESTORATION | EXEC-000065 | PLANNED |
| PIL-PERIODIC_ARTIFACT_REVIEW | PERIODIC_ARTIFACT_REVIEW | EXEC-000065 | PLANNED |
| PIL-REVIEW_SCHEDULER | REVIEW_SCHEDULER | EXEC-000065 | PLANNED |
| PIL-REVIEW_COVERAGE | REVIEW_COVERAGE | EXEC-000065 | PLANNED |
| PIL-REVIEW_EVIDENCE | REVIEW_EVIDENCE | EXEC-000065 | PLANNED |
| PIL-REVIEW_REGISTER | REVIEW_REGISTER | EXEC-000065 | PLANNED |
| PIL-REVIEW_RECONCILIATION | REVIEW_RECONCILIATION | EXEC-000065 | PLANNED |
| PIL-REVIEW_REPORT | REVIEW_REPORT | EXEC-000065 | PLANNED |
| PIL-REVIEW_POLICY | REVIEW_POLICY | EXEC-000065 | PLANNED |
| PIL-DESIGN_SYSTEM | DESIGN_SYSTEM | EXEC-000065 | PLANNED |
| PIL-DESIGN_TOKEN | DESIGN_TOKEN | EXEC-000065 | PLANNED |
| PIL-COLOR_TOKEN | COLOR_TOKEN | EXEC-000065 | PLANNED |
| PIL-TYPOGRAPHY_TOKEN | TYPOGRAPHY_TOKEN | EXEC-000065 | PLANNED |
| PIL-SPACING_TOKEN | SPACING_TOKEN | EXEC-000065 | PLANNED |
| PIL-COMPONENT | COMPONENT | EXEC-000065 | PLANNED |
| PIL-RESPONSIVE_LAYOUT | RESPONSIVE_LAYOUT | EXEC-000065 | PLANNED |
| PIL-ACCESSIBILITY | ACCESSIBILITY | EXEC-000065 | PLANNED |
| PIL-I18N | I18N | EXEC-000065 | PLANNED |
| PIL-THEME | THEME | EXEC-000065 | PLANNED |
| PIL-OG_IMAGE | OG_IMAGE | EXEC-000065 | PLANNED |
| PIL-SEO_METADATA | SEO_METADATA | EXEC-000065 | PLANNED |
| PIL-JSON_LD | JSON_LD | EXEC-000065 | PLANNED |
| PIL-SCHEMA_ORG | SCHEMA_ORG | EXEC-000065 | PLANNED |
| PIL-RDF | RDF | EXEC-000065 | PLANNED |
| PIL-OWL | OWL | EXEC-000065 | PLANNED |
| PIL-SHACL | SHACL | EXEC-000065 | PLANNED |
| PIL-SKOS | SKOS | EXEC-000065 | PLANNED |
| PIL-OPENAPI | OPENAPI | EXEC-000065 | PLANNED |
| PIL-ASYNCAPI | ASYNCAPI | EXEC-000065 | PLANNED |
| PIL-SQL_TABLE | SQL_TABLE | EXEC-000065 | PLANNED |
| PIL-SQL_VIEW | SQL_VIEW | EXEC-000065 | PLANNED |
| PIL-SQL_INDEX | SQL_INDEX | EXEC-000065 | PLANNED |
| PIL-SQL_FUNCTION | SQL_FUNCTION | EXEC-000065 | PLANNED |
| PIL-SQL_TRIGGER | SQL_TRIGGER | EXEC-000065 | PLANNED |
| PIL-SQL_RLS | SQL_RLS | EXEC-000065 | PLANNED |
| PIL-SQL_MIGRATION | SQL_MIGRATION | EXEC-000065 | PLANNED |
| PIL-TYPESCRIPT | TYPESCRIPT | EXEC-000065 | PLANNED |
| PIL-SHELL | SHELL | EXEC-000065 | PLANNED |
| PIL-POWERSHELL | POWERSHELL | EXEC-000065 | PLANNED |
| PIL-VBA | VBA | EXEC-000065 | PLANNED |
| PIL-DOCKERFILE | DOCKERFILE | EXEC-000065 | PLANNED |
| PIL-SBOM | SBOM | EXEC-000065 | PLANNED |
| PIL-LICENSE_MANIFEST | LICENSE_MANIFEST | EXEC-000065 | PLANNED |
| PIL-NORMATIVE_METADATA | NORMATIVE_METADATA | EXEC-000065 | PLANNED |
| PIL-FIELD_RATIONALE | FIELD_RATIONALE | EXEC-000065 | PLANNED |
| PIL-GENERATOR | GENERATOR | EXEC-000065 | PLANNED |
| PIL-UPDATER | UPDATER | EXEC-000065 | PLANNED |
| PIL-RECONCILER | RECONCILER | EXEC-000065 | PLANNED |

## 6. Atividades do Activity Linkage (60)

| Atividade | Dono | Oficial | Disposição | Artefatos vinculados | Gate satisfeito |
| --- | --- | --- | --- | --- | --- |
| M01-CHECKPOINTS | EXEC-000095 | False | RECONCILED | tests/test_checkpoint_resume.py, tests/test_dependency_fingerprints.py, tests/test_inventory_checkpoints.py, validators/checkpoint_resume.py, validators/dependency_fingerprints.py, validators/inventory_checkpoints.py | False |
| M01-CLASSIFICATION | EXEC-000071 | False | RECONCILED | registers/artifact-classification.v0.1.0.json, registers/artifact-classification.v0.2.0.json | False |
| M01-INVENTORY | EXEC-000069 | False | RECONCILED | MAIN-INVENTORY.json | False |
| M01-LAB-INVENTORY | EXEC-000069 | False | RETAINED_SUPERSEDED | registers/activity-registry.v0.1.0.json, registers/artifact-work-status.v0.1.0.json, registers/artifact-work-status.v0.10.0.json, registers/artifact-work-status.v0.11.0.json, registers/artifact-work-status.v0.12.0.json, registers/artifact-work-status.v0.13.0.json, registers/artifact-work-status.v0.2.0.json, registers/artifact-work-status.v0.3.0.json, registers/artifact-work-status.v0.4.0.json, registers/artifact-work-status.v0.5.0.json, registers/artifact-work-status.v0.6.0.json, registers/artifact-work-status.v0.7.0.json, registers/artifact-work-status.v0.8.0.json, registers/artifact-work-status.v0.9.0.json, registers/execution-ledger.v0.1.0.json, registers/execution-ledger.v0.10.0.json, registers/execution-ledger.v0.11.0.json, registers/execution-ledger.v0.2.0.json, registers/execution-ledger.v0.3.0.json, registers/execution-ledger.v0.4.0.json, registers/execution-ledger.v0.5.0.json, registers/execution-ledger.v0.6.0.json, registers/execution-ledger.v0.7.0.json, registers/execution-ledger.v0.8.0.json, registers/execution-ledger.v0.9.0.json, validators/register_versions.py, validators/validate_registers.py | False |
| M01-PILOTS | EXEC-000065 | False | RECONCILED | registers/pilot-registry.v0.1.0.json | False |
| M01-R01 | EXEC-000069 | True | RECONCILED | — | False |
| M01-R02 | EXEC-000066 | True | RECONCILED | — | False |
| M01-R03 | EXEC-000066 | True | RECONCILED | — | False |
| M01-R04 | EXEC-000066 | True | RECONCILED | — | False |
| M01-R05 | EXEC-000066 | True | RECONCILED | — | False |
| M01-R06 | EXEC-000047 | True | RECONCILED | — | False |
| M01-R07 | EXEC-000071 | True | RECONCILED | — | False |
| M01-R08 | EXEC-000063 | True | RECONCILED | — | False |
| M01-R09 | EXEC-000092 | True | RECONCILED | — | False |
| M01-R10 | EXEC-000065 | True | RECONCILED | — | False |
| M01-R11 | EXEC-000084 | True | RECONCILED | — | False |
| M01-R12 | EXEC-000063 | True | RECONCILED | — | False |
| M01-R13 | EXEC-000086 | True | RECONCILED | — | False |
| M01-R14 | EXEC-000074 | True | RECONCILED | — | False |
| M01-R15 | EXEC-000047 | True | RECONCILED | — | False |
| M01-R16 | EXEC-000051 | True | RECONCILED | — | False |
| M01-R17 | EXEC-000054 | True | RECONCILED | — | False |
| M01-R18 | EXEC-000054 | True | RECONCILED | — | False |
| M01-R19 | EXEC-000054 | True | RECONCILED | — | False |
| M01-R20 | EXEC-000093 | True | RECONCILED | — | False |
| M01-R21 | EXEC-000074 | True | RECONCILED | — | False |
| M01-R22 | EXEC-000074 | True | RECONCILED | — | False |
| M01-R23 | EXEC-000064 | True | RECONCILED | — | False |
| M01-R24 | EXEC-000074 | True | RECONCILED | — | False |
| M01-R25 | EXEC-000063 | True | RECONCILED | — | False |
| M01-R26 | EXEC-000063 | True | RECONCILED | — | False |
| M01-R27 | EXEC-000094 | True | RECONCILED | — | False |
| M01-R28 | EXEC-000067 | True | RECONCILED | — | False |
| M01-R29 | EXEC-000091 | True | RECONCILED | — | False |
| M01-R30 | EXEC-000067 | True | RECONCILED | — | False |
| M01-R31 | EXEC-000095 | True | RECONCILED | — | False |
| M01-R32 | EXEC-000066 | True | RECONCILED | — | False |
| M01-R33 | EXEC-000094 | True | RECONCILED | — | False |
| M01-R34 | EXEC-000064 | True | RECONCILED | — | False |
| M01-R35 | EXEC-000067 | True | RECONCILED | — | False |
| M01-R36 | EXEC-000075 | True | RECONCILED | — | False |
| M01-R37 | EXEC-000085 | True | RECONCILED | — | False |
| M01-R38 | EXEC-000092 | True | RECONCILED | — | False |
| M01-R39 | EXEC-000092 | True | RECONCILED | — | False |
| M01-R40 | EXEC-000086 | True | RECONCILED | — | False |
| M01-R41 | EXEC-000063 | True | RECONCILED | — | False |
| M01-R42 | EXEC-000080 | True | RECONCILED | — | False |
| M01-R43 | EXEC-000076 | True | RECONCILED | — | False |
| M01-R44 | EXEC-000074 | True | RECONCILED | — | False |
| M01-R45 | EXEC-000076 | True | RECONCILED | — | False |
| M01-R46 | EXEC-000074 | True | RECONCILED | — | False |
| M01-R47 | EXEC-000091 | True | RECONCILED | — | False |
| M01-R48 | EXEC-000075 | True | RECONCILED | — | False |
| M02-NORMS | EXEC-000086 | False | RECONCILED | — | False |
| M03-FOUNDATION | EXEC-000063 | False | RECONCILED | — | False |
| M04-CONTRACTS | EXEC-000093 | False | RECONCILED | — | False |
| M05-KERNEL | EXEC-000067 | False | RECONCILED | — | False |
| M06-CI | EXEC-000094 | False | RECONCILED | .github/workflows/pilot-candidate.yml | False |
| M07-TESTS | EXEC-000064 | False | RECONCILED | tests/test_register_versions.py, tests/test_registers.py | False |
| M08-AUDIT | EXEC-000075 | False | RECONCILED | — | False |

## 7. Fontes e limitações

- [PR #13](https://github.com/IndiciumFIN/indicium360/pull/13) e [CI 52940005765](https://github.com/IndiciumFIN/indicium360/actions/runs/52940005765).
- [Compare do backup com candidata atual](https://github.com/IndiciumFIN/indicium360/compare/5737c6135695c31847b34e2206eccd503a1a54c6...506407f257c2e8434d30dc87f80162de0dc0f70a).
- [Ledger](https://github.com/IndiciumFIN/indicium360/blob/506407f257c2e8434d30dc87f80162de0dc0f70a/registers/execution/r.e.execution-ledger.register.json).
- [Master](https://github.com/IndiciumFIN/indicium360/blob/506407f257c2e8434d30dc87f80162de0dc0f70a/planning/p.m.master-plan.plan.json).
- [Activity Linkage](https://github.com/IndiciumFIN/indicium360/blob/506407f257c2e8434d30dc87f80162de0dc0f70a/registers/execution/r.e.activity-linkage.register.json).
- [Delivery Matrix](https://github.com/IndiciumFIN/indicium360/blob/506407f257c2e8434d30dc87f80162de0dc0f70a/registers/execution/r.e.delivery-matrix.register.json).
- [Artifact Work Status](https://github.com/IndiciumFIN/indicium360/blob/506407f257c2e8434d30dc87f80162de0dc0f70a/registers/work-status/r.w.artifact-work-status.register.json).
- [Register reconciliation](https://github.com/IndiciumFIN/indicium360/blob/506407f257c2e8434d30dc87f80162de0dc0f70a/registers/r.r.register-reconciliation.register.json).
- [Handoff](https://github.com/IndiciumFIN/indicium360/blob/506407f257c2e8434d30dc87f80162de0dc0f70a/docs/handoff/efx-handoff-integral-v1.0.0.md).
- [Workflow central](https://github.com/IndiciumFIN/indicium360/blob/506407f257c2e8434d30dc87f80162de0dc0f70a/.github/workflows/efx-m02.yml).
- [Motor/counter](https://github.com/IndiciumFIN/indicium360/blob/506407f257c2e8434d30dc87f80162de0dc0f70a/tools/efx/counter.py).

Este diagnóstico não prova ausência física de código ou testes quando a matriz não os vincula; são falhas de rastreabilidade, que exigem inspeção e execução. Os números históricos do handoff (incluindo delta 4 e 14 branches) não foram tratados como dados atuais; o contador ativo atual tem delta 0 e existem 12 refs. Não foi concedida conclusão de EXEC, ativação de escrita, exclusão, merge ou revisão independente nesta auditoria. Não foram estimados percentuais de economia sem telemetria. O ranking e a estrutura de ondas são propostas, não alterações do plano.

---

## Adendo de reconciliação — Lote 3 (02/01/2027)

**SHA auditado:** `e90f151a714296e2427cdb021af7a07a498aef86` (PR #13, Lote 2 em commit único). Adendo manual e datado; não substitui a regeneração automática deste relatório pelo `tools/program/pending_inventory.py`. Nenhuma tabela gerada acima foi alterada.

**EXEC-000073 — Divergências entre registers.** Divergência caracterizada e delimitada no SHA auditado: `MAIN-INVENTORY.json`, `registers/pilot-registry.v0.2.0.json` e `registers/work-status/r.w.artifact-work-status.register.json` registram os blobs da geração imediatamente anterior (`source_commit` `5d2636f256f5cfac8230e920f5b6b0fc68848617`), enquanto a árvore corrente contém as versões `4ce25cf7…`, `6398fb3e…` e `8bddf008…`. A invariância interna dos três registros está íntegra: 0 divergências entre inventário e work-status em 329 artefatos. A correção exige a transação de reconciliação dos três registros mútuos por writeback canônico autorizado (`inventory_sync.apply` + `registers.dry_run`); o check `register_fingerprints_current` permanece em HOLD técnico, registrado como ressalva aberta no CHK-10. Contadores reconciliados: `declared_remaining` 38, `open_by_status` 38, delta 0.

**EXEC-000074 — Atividades, pendências e entregáveis.** Rastreabilidade computada na CI `53247149425` (JOB 010, check `traceability_computed` aprovado, 9 grupos). As diferenças de escopo nos pacotes horizontais permanecem em revisão pelos checks `horizontal_packages_enumerated` e `package_owner_matches_declared_scope`; frentes horizontais sem frente M01 explícita continuam sem nome inventado, como ressalva aberta no CHK-10.

**Progresso formal registrado no Ledger (0.161.2).** Critérios convertidos de PENDENTE para PARCIAL com evidência da CI `53247149425`, espelhados na delivery matrix e nos dossiês: EXEC-000073 CHK-08 e CHK-11; EXEC-000074 CHK-07 e CHK-08. População de critérios passa a 72 parciais e 1.189 pendentes (antes 68/1.193). Nenhum critério foi APROVADO e nenhuma EXEC foi encerrada; `proposals` nunca excedem PARCIAL por desenho.

**Certificação (JOB 007, EXEC-000082).** Permanecem 7/9 controles. Os dois controles em HOLD exigem evidência externa ao repositório: (1) M10 — revisão independente assinada vinculada ao SHA (`source_commit`, `candidate`, `accepted_drift` e uma linha de rastreio por EXEC com requisito, implementação, teste, blobs e `evidence_sha256`); (2) certificação transitiva — evidência dinâmica das dependências (`dynamic_dependencies_certified`). A configuração confiável do revisor permanece externa; o parecer do auditor deve ser de identidade distinta do executor.

**Pendências fora desta entrega:** publicação remota das seis tags de backup; PRs #84 e #112 preservadas sem merge; main intacta.

---

## Adendo 2 — Matriz central de execução das camadas (Lote 4.1, 02/01/2027)

**SHA base:** `9b776d9d551f22bf84b1a91631e3de7b5fb384a7`. Censo reproduzido com `tools/efx/individualization.py` sobre `planning/p.m.master-plan.plan.json` (`identifier_reconciliation.links`) e `docs/planning/efx-global-completion-candidate-v0.1.0.md`, confrontado com `registers/execution/r.e.activity-linkage.register.json` (669 vínculos). Enumeração não é avaliação nem encerramento; nenhuma gravação canônica foi feita neste adendo.

### 1. Estrutura enumerada

| Estrutura | Total | Observação |
|---|---|---|
| Camadas horizontais H01–H16 | 16 | master-plan links |
| Módulos M01–M12 | 12 | master-plan links |
| Verticais E01–E12 | 12 | contrato do executor: E05=54, E06=146, E07=146 casos G2/G3/G4 (contrato do executor) |
| Pacotes Hxx.xx | 47 | 0 duplicados |
| Membros de grupos | 174 | LEGACY-001-046: 46 mapeados; gap declarado 60−46=14 |
| Donos/refs desconhecidos | 0 | zero requisitos órfãos no universo master-plan |
| Pilotos sem contrato | 137/137 | censo |
| Entregáveis de piloto não individualizados | 5.480/5.480 | censo |

### 2. Cobertura bidirecional EXEC × camadas

| Fonte de destinação | EXECs com destinação | EXECs sem destinação |
|---|---:|---:|
| Activity Linkage (owner de vínculo) | 39 | 58 |
| Master-plan links (H+M+E+pacotes+legacy) | 86 | 11 |
| **União das duas fontes** | **86 de 97** | **11** |

**Sem destinação nas duas fontes:** EXEC-000050, 000052, 000053, 000055, 000056, 000057, 000058, 000059, 000060, 000061, 000062 — todas MERGED no Ledger e já na fila formal (MERGED_REVIEW). Destinação de camada deve ser registrada como candidato, sem criar EXECs novas. A contagem "60 fora das matrizes" do corpo deste relatório (31/12) considerou somente owners da linkage; o master-plan cobre 46 históricas via LEGACY-001-046 — os dois universos devem ser reconciliados um no outro.

### 3. Divergência de escopo nos pacotes horizontais — causa objetiva do HOLD da EXEC-074

27 de 47 pacotes têm o dono da camada fora do conjunto de EXECs declaradas no pacote (`owner_in_declared_refs=false`) — é isto que falha em `horizontal_packages_enumerated`:

| Pacote | Dono da camada | EXECs declaradas no pacote |
|---|---|---|
| H01.02 | 063 | 076 |
| H01.03 | 063 | 048, 049 |
| H02.02 | 066 | 093 |
| H02.03 | 066 | 090 |
| H03.02 | 047 | 087 |
| H03.03 | 047 | 074 |
| H04.02 | 069 | 070, 072 |
| H04.03 | 069 | 071, 092 |
| H04.04 | 069 | 073, 091 |
| H05.01 | 083 | 078 |
| H05.03 | 083 | 088 |
| H06.02 | 066 | 069 |
| H06.03 | 066 | 074 |
| H07.02 | 067 | 095 |
| H07.04 | 067 | 096 |
| H09.03 | 064 | 074 |
| H09.04 | 064 | 075 |
| H10.01 | 074 | 067 |
| H10.02 | 074 | 090 |
| H11.02 | 074 | 064 |
| H12.02 | 074 | 048, 049 |
| H13.01 | 086 | 065, 084 |
| H13.02 | 086 | 085 |
| H14.02 | 075 | 079, 080 |
| H14.03 | 075 | 077, 082 |
| H15.02 | 089 | 095 |
| H16.02 | 097 | 082 |

**Decisão proposta (candidata, HOLD_REVIEW, sem gravação canônica):** incluir o dono da camada como executor coordenador ou consumidor explícito em cada pacote, preservando as refs atuais; alternativa é reclassificar o dono pacote a pacote. Decisão cabe à EXEC-000074 com EXEC-000066 e EXEC-000075 (gate de completude).

### 4. Camadas, módulos e verticais (dono e EXECs vinculadas)

| Camada | Dono | EXECs |
|---|---|---|
| H01 | 063 | 063, 075, 076 |
| H02 | 066 | 066, 089, 090, 093 |
| H03 | 047 | 047, 051, 054, 063, 074, 087, 093 |
| H04 | 069 | 063, 069, 090, 091, 092 |
| H05 | 083 | 078, 083, 088, 089, 094, 095 |
| H06 | 066 | 064, 066, 074, 093 |
| H07 | 067 | 067, 075, 091, 094, 095 |
| H08 | 094 | 067, 094 |
| H09 | 064 | 064, 065, 074, 094 |
| H10 | 074 | 074 |
| H11 | 074 | 064, 074 |
| H12 | 074 | 074 |
| H13 | 086 | 063, 084, 085, 086 |
| H14 | 075 | 075, 076, 080, 082 |
| H15 | 089 | 078, 083, 089 |
| H16 | 097 | 068, 077, 096, 097 |

| Módulo | Dono | Vertical | Dono | EXECs |
|---|---|---|---|---|
| M01 | 063 | E01 | 047 | 047, 064, 065, 071, 074, 093 |
| M02 | 069 | E02 | 047 | 047, 064, 075, 093 |
| M03 | 076 | E03 | 064 | 064, 066, 074, 093 |
| M04 | 065 | E04 | 069 | 069, 070, 073, 075 |
| M05 | 086 | E05 | 064 | 064, 067, 074, 075, 094 |
| M06 | 064 | E06 | 064 | 064, 067, 074, 075, 094 |
| M07 | 067 | E07 | 064 | 064, 067, 074, 075, 094 |
| M08 | 074 | E08 | 064 | 064, 074, 075 |
| M09 | 070 | E09 | 078 | 078, 083, 088, 089, 094, 095 |
| M10 | 094 | E10 | 068 | 068, 077, 078, 079, 080, 081, 082, 083, 096, 097 |
| M11 | 077 | E11 | 064 | 064, 074, 085, 086 |
| M12 | 089 | E12 | 064 | 064, 074, 085, 086 |

### 5. Efeitos no WF central e próximos microlotes

- `horizontal_packages_enumerated` (EXEC-074): FAIL por 27 `owner_scope_mismatch` — bloqueia o CHK-07 integral; microlote 4.1 fecha com a decisão dono×refs.
- Destinação das 11 EXECs históricas (microlote 4.2, EXEC-071/074): candidato por camada, sem nova EXEC.
- `vertical_requirements_are_bound`: exige inventário funcional (E05/E06/E07 = 54/146/146).
- Vinculação JOB × EXEC × atividade × critério × teste (4.3, EXEC-075/094) e transação dos registros (4.4, EXEC-073/091) seguem os microlotes aprovados.


---

## Adendo 3 — Correção dos pacotes, destinação das 11 EXECs e individualização por requisito (Lote 4.2, 02/01/2027)

Execução dos microlotes 4.1–4.3 da auditoria de completude, sem criação de arquivos, workflows ou EXECs. Arquivos alterados: `docs/planning/efx-global-completion-candidate-v0.1.0.md`, `planning/p.m.master-plan.plan.json`, `tools/efx/individualization.py`, `tools/efx/executors.py`, `tools/program/test_pending_inventory.py` e este relatório — todos com proprietário declarado (EXEC-000074 e EXEC-000096).

### 1. Microlote 4.1 — 27 pacotes horizontais corrigidos

O dono da camada passou a constar na lista de EXECs de cada um dos 27 pacotes com `owner_in_declared_refs=false`, como coordenador declarado; as demais EXECs permanecem executoras. O preâmbulo do documento passa a distinguir coordenação de execução (INC-05). `owner_scope_mismatch` fica vazio e o check `package_owner_matches_declared_scope` volta a passar; `official_linkage.build` não muda, pois o dono do PLAN_PACKAGE continua sendo o primeiro número da coluna.

### 2. Microlote 4.2 — destinação das 11 EXECs históricas

| EXEC | Escopo (Ledger) | Camada destino | Justificativa |
|---|---|---|---|
| EXEC-000050 | Revisão de seis workflows e identificação de pares idênticos | H08 | control, script, workflow |
| EXEC-000052 | Validar reabertura, identidade e transições | H04 | identity, version, artifact-work-status |
| EXEC-000053 | Migrar estados para português e validar regressão | H04 | migration, version |
| EXEC-000055 | Validar precisão interna, semântica e evidências dos artefatos | H03 | artifact-type, template, field-rationale |
| EXEC-000056 | Reconciliar 5.480 relações documentais e 137 pilotos | H09 | pilot, test |
| EXEC-000057 | Completar mapeamento normativo, 62 pilotos sem vínculo | H13 | external-normative, applicability |
| EXEC-000058 | Reconciliar nomenclatura, diretórios, versões e dependências | H04 | naming, identity, version |
| EXEC-000059 | Automatizar atualização dos registros, ledger e falhas | H07 | validator, updater, generator |
| EXEC-000060 | Consolidar as duas CIs no Núcleo e testar ponta a ponta | H08 | control, script, workflow |
| EXEC-000061 | Auditar sequencial e inverso, reconciliar pendências | H14 | evidence, approval, planning-integrity |
| EXEC-000062 | Preparar homologação humana dos 137 pilotos | H09 | pilot, test |

Destinação registrada como `execution_refs` candidato nas camadas do master-plan (status CANDIDATE preservado; nenhuma binding oficial criada; `official_linkage.build` inalterado, pois a linkage lê apenas o `owner` das linhas). Cobertura bidirecional passa de 86/97 para **97/97**: zero EXECs sem destinação nas duas fontes.

### 3. Microlote 4.3 — individualização por requisito no motor existente

`tools/efx/individualization.py` ampliado de forma aditiva, preservando todos os campos e invariantes canônicos (`progress: None`, `certified: 0`, `canonical_writeback: False`, `ENUMERATED_NOT_ASSESSED`):

- `requirement_rows`: 87 requisitos individuais (16 camadas + 12 módulos + 12 verticais + 47 pacotes), cada um com `coordinator`, `executors` (executores distintos do coordenador — resolve INC-05), `binding_candidates` e `bind_status` (CANDIDATE/HOLD_MAPPING/UNBOUND — resolve INC-04 na dimensão de requisitos);
- `tests` e `test_gap` por requisito e por camada/módulo, derivados da delivery matrix (resolve INC-02 com lacuna explícita, sem inferir cobertura);
- `associated_executions` + `association_basis` substituem o campo que associava EXECs como `dependencies` (resolve INC-01);
- validação de escopo das verticais com paridade às horizontais (`owner_in_declared_refs`, `vertical_scope_mismatch` — resolve INC-06);
- membros de grupos com `individualization` INDIVIDUAL_MAPPING (46 mapeados) ou GROUP_INHERITED (INC-04);
- `assessment` mensurável por estrutura (resolve INC-07 como diagnóstico; INC-08 permanece por desenho: gravação canônica continua desabilitada até writeback autorizado).

O executor da EXEC-000074 (`executors.py`, artefato da EXEC-000096) recebe seis checks que exercitam a nova capacidade — todos devem passar sem alterar nenhum check existente. Testes de regressão do census acrescentados em `tools/program/test_pending_inventory.py` com fixtures herméticos. Os 346 casos E05–E07 seguem dependentes do inventário funcional (slots 54/146/146 por contrato do executor).

### 4. Efeitos no WF central

Com 97/97 EXECs destinadas e os 87 requisitos individualmente enumerados com binding único, o WF central passa a consumir a matriz de camadas diretamente do censo (`requirement_rows`) — cada requisito tem coordenador, executores e gap de teste explícito. A verificação executável por requisito (4.6–4.7) e a medição de progresso por camada (4.8) seguem como próximos microlotes sobre essa base.


**Traço da PR:** a contagem autoritativa do `pr_trace` para esta candidata é de 163 caminhos alterados entre `695343b` e o head corrente (o master-plan já constava do diff do Lote 2); o corpo da PR #13 declara os valores computados pelo motor.


---

## Adendo 4 — Execução por requisito no WF central (microlotes 4.4–4.8, 02/01/2027)

Execução da cadeia 4.4 → 4.5 → 4.6 → 4.7 sobre o motor existente, sem novos arquivos, workflows ou EXECs, e sem novos literais de EXEC em código escaneado. Arquivos alterados: `tools/efx/individualization.py`, `tools/efx/executors.py`, `tools/program/test_pending_inventory.py` e este relatório.

### 1. Microlote 4.4 — atividades e subatividades reconciliadas por requisito

Cada um dos 87 requisitos passa a declarar `activities` (atividades oficiais cujo dono pertence às EXECs do requisito, da activity linkage) com `activity_gap` explícito, e `subactivities` (vínculos EXEC_SUBACTIVITY do requisito). O censo anterior tratava atividades apenas no nível de EXEC.

### 2. Microlote 4.5 — scripts e testes existentes vinculados

`scripts` por requisito, derivado das listas `code` da delivery matrix menos os testes, com `script_gap` explícito. Os 87 requisitos passam a declarar a tríade binding × testes × scripts; lacunas permanecem nomeadas, nunca inferidas.

### 3. Microlote 4.6 — requisitos no grafo de execução

Cada requisito é avaliável pelo executor da EXEC-000074 dentro dos JOBs existentes (JOB_004/JOB_010): o binding por requisito conecta o requisito aos nós já descobertos (scripts, testes, etapas de CI), sem novo grafo paralelo.

### 4. Microlote 4.7 — execução integrada ao WF central

`requirement_execution(requirement_rows)` avalia cada requisito: `EXECUTABLE_PASS` quando há binding único, teste e script vinculados; `EXECUTABLE_HOLD` com gaps nomeados caso contrário. Dois checks novos no executor (`requirements_executed_in_workflow`, `layer_progress_automated`) executam dentro do fluxo P0 existente e alimentam os artefatos atuais — o WF central passa a controlar requisitos individualmente, sem workflow novo.

### 5. Microlote 4.8 — progresso por camada automatizado

`progress` diagnóstico por estrutura (40 linhas: 16 H + 12 M + 12 E) e por camada-paciente dos 47 pacotes, com pass/hold e cobertura de testes e scripts; denominador reconciliado (87). O `progress` canônico permanece `None` até writeback autorizado — medição é diagnóstico, não aceite.

### 6. Microlotes 4.9 e 4.10

- **4.9**: Master, Counter e Ledger permanecem reconciliados (delta 0); a transação candidata segue idempotente e válida (JOB_008 prepara, não publica, por desenho). Os novos campos de diagnóstico entram nos registros apenas por writeback autorizado.
- **4.10**: os dois checks novos constituem o gate técnico de cobertura executável (87/87 avaliados, zero unbound, progresso medido); a certificação formal integral permanece sujeita à revisão independente assinada (M10) e à evidência dinâmica de dependências — gates humanos externos ao repositório.
