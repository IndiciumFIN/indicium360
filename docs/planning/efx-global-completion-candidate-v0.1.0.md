# Plano candidato de conclusão global EFX — v0.1.0

Baseline f724c172c09fa93bc67ef2f918b55a09858ecef9. Estado CANDIDATE / HOLD de ratificação. Pesos são orçamento provisório de contribuição em pontos percentuais, não medição de progresso ou esforço; a distribuição final depende de inventário integral, complexidade, criticidade e dependências verificadas. Nenhuma nova EXEC atribuída. Referências abaixo são EXECs existentes candidatas a vinculação, não alteração de escopo. Cada pacote tem uma única camada proprietária; cruzamentos verticais não somam peso. Crédito somente por aceite verificável e sem duplicidade. Não atribuir zero a trabalho existente não auditado: estado NOT_ASSESSED. Não calcular progresso global antes de reconciliar denominador. O dono da camada de cada pacote atua como coordenador e consta na lista de EXECs do pacote; as demais EXECs executam. Coordenação e execução são papéis distintos e declarados.

## Atividades candidatas

| Pacote | Camada | EXECs a reconciliar | Entrega e aceite | Peso pp | Estado |
|---|---|---|---|---:|---|
| H01.01 | Governança | 063 | Políticas e autoridades: reconciliar regras executáveis e exceções; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H01.02 | Governança | 076, 63 | Novas atividades: deduplicar e registrar EXECs; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H01.03 | Governança | 048, 049, 63 | Reconciliar histórico 001–045 sem inferir fechamento; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H02.01 | Arquitetura | 066 | Inventariar camadas, interfaces e contratos arquiteturais; comprovar contrato, teste, evidência CI e registro reconciliado | 2.33 | NOT_ASSESSED |
| H02.02 | Arquitetura | 093, 66 | Validar contratos e referências cruzadas; comprovar contrato, teste, evidência CI e registro reconciliado | 2.33 | NOT_ASSESSED |
| H02.03 | Arquitetura | 090, 66 | Integrar inventário dinâmico ao kernel; comprovar contrato, teste, evidência CI e registro reconciliado | 2.34 | NOT_ASSESSED |
| H03.01 | Metamodelagem | 047 | Validar metamodelos e CI; comprovar contrato, teste, evidência CI e registro reconciliado | 2.33 | NOT_ASSESSED |
| H03.02 | Metamodelagem | 087, 47 | Validar metamodelo normativo; comprovar contrato, teste, evidência CI e registro reconciliado | 2.33 | NOT_ASSESSED |
| H03.03 | Metamodelagem | 074, 47 | Individualizar tipos, templates e entregáveis; comprovar contrato, teste, evidência CI e registro reconciliado | 2.34 | NOT_ASSESSED |
| H04.01 | Dados e metadados | 069 | Reconciliar árvores, blobs e inventários das 15 branches; comprovar contrato, teste, evidência CI e registro reconciliado | 2.25 | NOT_ASSESSED |
| H04.02 | Dados e metadados | 070, 072, 69 | Classificar duplicidades, obsolescência e destinação; comprovar contrato, teste, evidência CI e registro reconciliado | 2.25 | NOT_ASSESSED |
| H04.03 | Dados e metadados | 071, 092, 69 | Resolver vínculos, identidades, versões e aliases; comprovar contrato, teste, evidência CI e registro reconciliado | 2.25 | NOT_ASSESSED |
| H04.04 | Dados e metadados | 073, 091, 69 | Reconciliar registers e contador por transação; comprovar contrato, teste, evidência CI e registro reconciliado | 2.25 | NOT_ASSESSED |
| H05.01 | Segurança e IAM | 078, 83 | Segregar identidades e permissões; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H05.02 | Segurança e IAM | 083 | Validar segurança e autorização de publicação; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H05.03 | Segurança e IAM | 088, 83 | Validar proveniência e hashes de dependências; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H06.01 | Integração | 066,093 | Inventariar e validar interfaces entre módulos, APIs e eventos; comprovar contrato, teste, evidência CI e registro reconciliado | 1.66 | NOT_ASSESSED |
| H06.02 | Integração | 069, 66 | Integrar diferenças aprovadas sem perdas; comprovar contrato, teste, evidência CI e registro reconciliado | 1.66 | NOT_ASSESSED |
| H06.03 | Integração | 074, 66 | Testar contratos de integração ponta a ponta; comprovar contrato, teste, evidência CI e registro reconciliado | 1.68 | NOT_ASSESSED |
| H07.01 | Motor de execução | 067 | Vincular EXEC, executor, critérios e correções determinísticas; comprovar contrato, teste, evidência CI e registro reconciliado | 3.00 | NOT_ASSESSED |
| H07.02 | Motor de execução | 095, 67 | Resolver DAG, ciclos, invalidação e checkpoints; comprovar contrato, teste, evidência CI e registro reconciliado | 3.00 | NOT_ASSESSED |
| H07.03 | Motor de execução | 067,095 | Implementar retries seletivos, retomada e ondas; comprovar contrato, teste, evidência CI e registro reconciliado | 3.00 | NOT_ASSESSED |
| H07.04 | Motor de execução | 096, 67 | Contratos executor e auditor; fechamento por evidência; comprovar contrato, teste, evidência CI e registro reconciliado | 3.00 | NOT_ASSESSED |
| H08.01 | DevSecOps | 094 | Descobrir scripts Ruby Shell Python e testes; resolver referências; comprovar contrato, teste, evidência CI e registro reconciliado | 2.66 | NOT_ASSESSED |
| H08.02 | DevSecOps | 067,094 | Consolidar automações no WF-01 sem duplicação; comprovar contrato, teste, evidência CI e registro reconciliado | 2.66 | NOT_ASSESSED |
| H08.03 | DevSecOps | 094 | Reconciliar 120 requisitos AUT com controles executáveis; comprovar contrato, teste, evidência CI e registro reconciliado | 2.68 | NOT_ASSESSED |
| H09.01 | Qualidade | 064 | Qualificar testes específicos por EXEC e módulo; comprovar contrato, teste, evidência CI e registro reconciliado | 2.25 | NOT_ASSESSED |
| H09.02 | Qualidade | 064 | Validar 346 casos funcionais e testes nativos aplicáveis; comprovar contrato, teste, evidência CI e registro reconciliado | 2.25 | NOT_ASSESSED |
| H09.03 | Qualidade | 074, 64 | Reconciliar 137 pilotos e 5480 entregáveis por aplicabilidade; comprovar contrato, teste, evidência CI e registro reconciliado | 2.25 | NOT_ASSESSED |
| H09.04 | Qualidade | 075, 64 | Validar completude, regressão e casos negativos; comprovar contrato, teste, evidência CI e registro reconciliado | 2.25 | NOT_ASSESSED |
| H10.01 | Observabilidade | 067, 74 | Medir duração, custo, falhas e desempenho; comprovar contrato, teste, evidência CI e registro reconciliado | 1.33 | NOT_ASSESSED |
| H10.02 | Observabilidade | 090, 74 | Vincular logs, run, tentativa, SHA e métricas; comprovar contrato, teste, evidência CI e registro reconciliado | 1.33 | NOT_ASSESSED |
| H10.03 | Observabilidade | 074 | Calcular progresso por evidência sem contagem dupla; comprovar contrato, teste, evidência CI e registro reconciliado | 1.34 | NOT_ASSESSED |
| H11.01 | Design System | 074 | Inventariar componentes, tokens e templates M01-R22–R24; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H11.02 | Design System | 064, 74 | Validar acessibilidade e consistência dos produtos aplicáveis; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H12.01 | Gestão documental | 074 | Reconciliar documentação, templates, manuais e ZIPs candidatos; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H12.02 | Gestão documental | 048, 049, 74 | Gerar dossiês retrospectivos e evidências versionadas; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H13.01 | Normativos | 065, 084, 86 | Reconciliar relações e 60 propostas normativas; comprovar contrato, teste, evidência CI e registro reconciliado | 2.33 | NOT_ASSESSED |
| H13.02 | Normativos | 085, 86 | Validar fontes oficiais e licenças REG-30; comprovar contrato, teste, evidência CI e registro reconciliado | 2.33 | NOT_ASSESSED |
| H13.03 | Normativos | 086 | Validar aplicabilidade, vigência e cobertura; comprovar contrato, teste, evidência CI e registro reconciliado | 2.34 | NOT_ASSESSED |
| H14.01 | Auditoria e certificação | 068,075 | Auditar completude por módulo e EXEC; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H14.02 | Auditoria e certificação | 079, 080, 75 | Validar independência e autenticação de pareceres; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H14.03 | Auditoria e certificação | 077, 082, 75 | Certificar evidências consolidadas e pós-integração; comprovar contrato, teste, evidência CI e registro reconciliado | 2.00 | NOT_ASSESSED |
| H15.01 | Continuidade | 089 | Validar backup, restauração e namespaces isolados; comprovar contrato, teste, evidência CI e registro reconciliado | 1.50 | NOT_ASSESSED |
| H15.02 | Continuidade | 095, 89 | Validar rollback, retenção e recuperação de checkpoints; comprovar contrato, teste, evidência CI e registro reconciliado | 1.50 | NOT_ASSESSED |
| H16.01 | Releases | 081,097 | Validar publicação condicionada e auditoria pós-commit; comprovar contrato, teste, evidência CI e registro reconciliado | 1.50 | NOT_ASSESSED |
| H16.02 | Releases | 082, 97 | Certificar destinação e retirada de branches mediante autorização; comprovar contrato, teste, evidência CI e registro reconciliado | 1.50 | NOT_ASSESSED |

## Cobertura vertical obrigatória
M01–M12: recuperar escopo oficial, vincular cada requisito e entregável à camada proprietária, testar interfaces, aplicar gates e certificar por módulo. Cruzar M01-R01–R48, A01–A18, AUT01–AUT22 (120 requisitos), PT01–PT24, G01–G20, 137 pilotos e 40 tipos de documentação por piloto. Avaliar aplicabilidade individual; não criar 5480 atividades artificialmente. Desmembrar somente entregas com aceite independente. Registrar lacunas reais como novas EXECs após deduplicação e sequência oficial.

## Branches — censo atual (não equivale a auditoria de conteúdo)
| Branch | SHA | Destinação |
|---|---|---|
| ChuchuBeleza | f724c172c09fa93bc67ef2f918b55a09858ecef9 | OPERACIONAL |
| auto/efx/a-e12-01-limitacoes | 49df6a2a6a7d6e3df6ad711efe61009508528a80 | HOLD; comparar árvores, commits, equivalência semântica e dependências |
| auto/efx/governanca-register | 2f903838a0b8883837bbc78022d881450c49b263 | HOLD; comparar árvores, commits, equivalência semântica e dependências |
| claude/efx-fixes-main | f370583a225b0a305b173b7268484c767cb8e85d | HOLD; comparar árvores, commits, equivalência semântica e dependências |
| claude/efx-m02 | a57aea460474848e92c25340d5e9881e822b02f4 | HOLD; comparar árvores, commits, equivalência semântica e dependências |
| claude/efx-p0 | fedb8d8044c313fc5428cce60be82504e679026e | HOLD; comparar árvores, commits, equivalência semântica e dependências |
| efx | b96cf86c88fc708ff604fca3e6808ad4fc1133ca | HOLD; comparar árvores, commits, equivalência semântica e dependências |
| indicium360 | d9c82fbb1199ea3cdd743d277d6193fa4d00f5f9 | HOLD; comparar árvores, commits, equivalência semântica e dependências |
| main | 6dfec93cadf69ff8f872e324518e23db3871dea5 | PRESERVE; baseline histórica somente |
| plano/efx-controle-atividades-r7 | 05f6702001221a282083aa06323060611c207f2e | HOLD; comparar árvores, commits, equivalência semântica e dependências |
| plano/efx-homologacao | 51770c9822edc39f90c3911108b32f18b57207f6 | HOLD; comparar árvores, commits, equivalência semântica e dependências |
| plano/efx-testes-nativos | ed8b1ad5999f89cd7416934e9bb1a0901cd0e5d8 | HOLD; comparar árvores, commits, equivalência semântica e dependências |
| plano/indicium360-recuperacao | df3496935e357856d544136fea0fe4bcd8343d5d | HOLD; comparar árvores, commits, equivalência semântica e dependências |
| revert-3-plano/efx-controle-atividades-r7 | a19a243d5ac961da6d83b08216cf0b8da5b58d7e | HOLD; comparar árvores, commits, equivalência semântica e dependências |
| test/efx-pilots | 613aaf8d3b69b84ee5250842bc5b506d6f361604 | HOLD; comparar árvores, commits, equivalência semântica e dependências |

## Critério por atividade
Identidade, escopo, origem, dependências, artefatos, reuso, contrato, implementação, testes positivos/negativos, CI SHA/run/attempt, evidência, ressalvas, atualização transacional e aprovação aplicável. Estados de execução e certificação separados. HOLD não recebe crédito de conclusão. Recalibrar pesos antes da ratificação; preservar histórico. Sem exclusão ou publicação definitiva automática. Auditoria de conteúdo das 15 branches, inventário completo dos módulos, evidências e ZIPs ainda pendentes.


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
