# Motor central EFX — 26/12/2026

Análise anterior à integração. Comparações GitHub por SHA, em commits à frente/atrás. A última coluna conta caminhos do lado da origem desde o ancestral comum com a candidata. A API limita a lista a 300. Não equivale ao diff entre árvores finais.

| Branch | SHA | main | ChuchuBeleza | Caminhos |
|---|---|---:|---:|---:|
| ChuchuBeleza | 32d8ca2d05dd5646200f8b58ca9ea7a696f6a822 | 692/0 | 0/0 | 0 |
| auto/efx/a-e12-01-limitacoes | 49df6a2a6a7d6e3df6ad711efe61009508528a80 | 19/69 | 19/761 | ≥300 |
| auto/efx/governanca-register | 2f903838a0b8883837bbc78022d881450c49b263 | 101/69 | 101/761 | ≥300 |
| claude/efx-fixes-main | f370583a225b0a305b173b7268484c767cb8e85d | 1/0 | 1/692 | 7 |
| claude/efx-m02 | a57aea460474848e92c25340d5e9881e822b02f4 | 622/0 | 4/74 | 6 |
| efx | b96cf86c88fc708ff604fca3e6808ad4fc1133ca | 16/69 | 16/761 | ≥300 |
| indicium360 | d9c82fbb1199ea3cdd743d277d6193fa4d00f5f9 | 1/69 | 1/761 | 214 |
| main | 6dfec93cadf69ff8f872e324518e23db3871dea5 | 0/0 | 0/692 | 0 |
| plano/efx-controle-atividades-r7 | 05f6702001221a282083aa06323060611c207f2e | 13/69 | 13/761 | ≥300 |
| plano/efx-homologacao | 51770c9822edc39f90c3911108b32f18b57207f6 | 9/69 | 9/761 | ≥300 |
| plano/efx-testes-nativos | ed8b1ad5999f89cd7416934e9bb1a0901cd0e5d8 | 12/69 | 12/761 | ≥300 |
| plano/indicium360-recuperacao | df3496935e357856d544136fea0fe4bcd8343d5d | 3/69 | 3/761 | 298 |
| revert-3-plano/efx-controle-atividades-r7 | a19a243d5ac961da6d83b08216cf0b8da5b58d7e | 17/69 | 17/761 | ≥300 |
| test/efx-pilots | 613aaf8d3b69b84ee5250842bc5b506d6f361604 | 595/0 | 2/99 | 1 |

12 origens com histórico exclusivo, nove divergentes da main. A tabela do handoff já indicava 11 apesar do resumo de 10. A operacional acrescenta duas revisões em tools/execution/orchestrator.py. Há mudança no tratamento de gates sem aprovação e na origem do inventário funcional. Preservar até teste comparativo. A claude/efx-m02 propõe identidade do Ledger por blob e último commit do arquivo, além de alterar workflow e quatro registros. Validar a transação em conjunto antes de absorver. Isolar os sete caminhos de frontend e checksums de claude/efx-fixes-main. Preservar o histórico das demais origens para análise de equivalência e reversões. Nenhuma exclusão autorizada.

Ledger 0.161.2, 51 itens, 13 MERGED, 14 PARCIAL e 24 PLANEJADO. Restam 38 contra 42 declarados. Dez sem dependências declaradas e 28 com dependências. Ausência de dependência não autoriza encerramento.

## Contrato da integração candidata

Escopo existente das EXEC-000069, 090, 091, 094 e 095. Reutiliza a CI M02 e os produtos de program e consolidation. Em Actions na ChuchuBeleza, python -B -m tools.efx --all --resume processa até finalize. audit, reconcile, execute, certify e finalize delimitam a última fase, com pré-requisitos. execute processa critérios, candidatos e fila. certify avalia prontidão. finalize confere cobertura e registra HOLD. Nenhum desses comandos aprova EXECs. A transação restrita preexistente permanece em job separado.

central-checkpoint.json registra o SHA, execução, tentativa, hashes de insumos e produtos. Reuso somente no mesmo job com arquivos íntegros. A CI repete o comando para verificar retomada. Até três tentativas para leitura transitória dos hashes. central-result.json consolida pendências, camadas do grafo e commits distintos por origem com base no espelho da CI. Sucesso técnico não autoriza homologação.

Pendências incluem retomada autenticada entre runs, execução funcional específica por EXEC, prova de equivalência, reconciliação do contador canônico, certificação de recuperação e fechamento dos gates. Manter HOLD para publicação definitiva e desativação de branches.
