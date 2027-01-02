# EFX — Lote 01: plano de execução por microlotes

Data de referência: 31/12/2026. Base da auditoria: PR #13, 506407f257c2e8434d30dc87f80162de0dc0f70a. Status: PROPOSTA DE EXECUÇÃO, não altera a prioridade formal do Ledger. Branch operacional: ChuchuBeleza; main isolada.

Objetivo: consolidar o motor existente e seus auxiliares congelados em um único fluxo de entrada, com artefatos reaproveitados, evidências, registros e dependências rastreáveis.

| Microlote | EXECs principais e complementares | Atividade, entregável e aceite técnico |
| --- | --- | --- |
| 01.0 | 067, 091, 094 | Corrigir exportação vazia de candidate.patch; teste regressivo; PR #13 passa pelos checks obrigatórios. |
| 01.1 | 067, 095, 066 | Reutilizar dependency_diagnostics e checkpoints existentes; DAG integral, ordem topológica, rejeição de ciclos e referências desconhecidas, recálculo transitivo e replay na mesma SHA. Nenhuma dependência MERGED é homologada automaticamente. |
| 01.2 | 090, 071, 069, 070, 072 | Reaproveitar motor e contrato de propriedade da PR #84, sem fluxo paralelo ou padrão V3 não aprovado. Inventário observado do Git, proprietário primário, consumidores, divergências e histórico preservado; novos caminhos sem vínculo ficam HOLD; nenhum artefato excluído. |
| 01.3 | 092, 093, 094 | Reaproveitar resolução de aliases, individualização e matriz de entrega; validar colisões, renomes não reconciliados, referências órfãs, vínculos EXEC/ACT/CHK, scripts/testes/jobs; lacunas permanecem HOLD. |
| 01.4 | 066, 067, 090, 092, 093, 094, 095; 071, 091 | Integrar resultados, grafo e inventário/ownership ao pacote de evidências do motor P0 existente; executar testes e CI, preservar checks, homologação e publicação separadas; verificar replay e integridade do certificado. |

Dependências: 090 precede 091/092/094/095; 092 precede 093; 095 precede 096; 091/093/094/096 precedem 097. Diagnóstico técnico pode ser preparado antes de homologação de pré-requisitos, mas nunca encerra a EXEC. Reconciliar com as EXECs 073/074/075/076 no lote transacional seguinte; não criar nova EXEC para atividade com escopo equivalente sem prévia deduplicação.

Reutilização: motor tools/efx, tools/execution/orchestrator.py, tools/m02/identity.py, inventário histórico e código de propriedade da #84; revisar artefatos de ZIP e documentação existente antes de criar novos. Não fundir #84 integralmente: o workflow paralelo conflita com o desenho central. #111 é alternativa antiga de rulesets; #10 e #2 exigem disposição separada. 

Aceite da implantação: CI verde no commit efetivo, validação de fonte, inventário e vínculos em evidência, ausência de alteração na main, regras restauradas sem bypass, não aprovação automática dos 1.261 critérios. Validação formal, publicação dos registers e aprovação humana fora do escopo deste aceite técnico.

Posição na emissão: 01.0 candidato testado em regressão; 01.1–01.4 preparados localmente, testes focados passaram (36 antes das novas regressões); suíte ampliada local não pôde concluir porque o acervo Git de backup não contém a árvore esperada do pin f370 para casos funcionais. Não inferir CI verde nem implantação remota. A auditoria global em audit/au.pendencias-globais.report.md é fotografia anterior, não fonte oficial viva.

Controle de custo: um commit por microlote lógico; testar mudanças focadas antes de publicar; reaproveitar checks/cache existentes, não alterar gates para reduzir custo; não repetir auditorias totais a cada passo.
