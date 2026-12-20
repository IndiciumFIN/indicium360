# A · Governança e controle

## H01
Revisões fixas no repositório IndiciumFIN/indicium360. A coluna origem é relativa a cada revisão. O histórico preserva o conteúdo da main. Nenhum item de enfermagem deve ser reintegrado por merge da main.

## H02
| Revisão | Arquivos | Diretórios | Evidência |
|---|---:|---:|---|
| main 22190d57795faf75f683691d0d8b9de2c531bc93 | 248 | 33 | [281 itens](../gestao/inventario-main.tsv) |
| indicium360 d9c82fbb1199ea3cdd743d277d6193fa4d00f5f9 | 40 | 5 | [45 itens](../gestao/inventario-base.tsv) |
| PR anterior 1c855390ed45b49eb16a65e97584a90732ad850e | 44 | 7 | [51 itens](../gestao/inventario-head.tsv) |

## H03
Classificação por caminho, tipo, igualdade de conteúdo e finalidade. PRESERVADO conserva o acervo ou a função. ERRO_500 identifica o conteúdo literal inválido. DUPLICATA designa outro caminho do mesmo blob. PASTA_ERRADA indica material externo ao recorte financeiro. DESATUALIZADO identifica registros substituídos. INUTIL exige comprovação de ausência de consumidor e valor histórico. Nenhum descarte por essa categoria. Não houve revisão semântica de cada arquivo clínico.

## H04
Na main, 166 entradas sob 00.Template incluindo a própria pasta e 41 no núcleo incluindo quatro diretórios. Os 240 itens externos permanecem referenciados pelo commit de origem, sem cópia nem exclusão na main. A árvore financeira já estava segregada.

## H05
Dos 37 caminhos financeiros, 11 respostas 500 viraram texto, 22 arquivos permanecem em archive/legado e quatro caminhos documentais apontam para dois documentos em docs/legado. O validador reconstrói o identificador Git de cada destino. Não importar o legado na aplicação. Investigar os originais antes de reimplementar.

## H06
O catálogo de arquitetura contém 9 capacidades horizontais, 13 produtos e 4 suportes. Os README delimitam escopo futuro. O registro I01–I18 foi congelado em archive. I01–I06 correspondem a H, B e C01–C02. I07–I12 correspondem a C03–C07 e D. I13–I18 passam a E e F. M&A aguarda decisão de escopo.

## H07
Usar git add nos caminhos revisados e executar python3 tools/inventario.py --gerar. Revisar e adicionar gestao/inventario.json. Executar python3 gestao/validar.py e python3 -B -m unittest discover -s tests. O manifesto cobre arquivos rastreados, salvo ele próprio. A validação de higiene não certifica segurança ou dados pessoais. A revisão humana deve examinar dados sintéticos e conteúdo sensível. Reverter o commit da etapa por PR se houver perda de referência.

## A01
COSO orienta controles internos e riscos. COBIT orienta responsabilidades, mudança e medição de TI. Os códigos abaixo são controles propostos do Indicium360. A revisão envolve um segundo responsável. G01–G03 têm decisão local testável. A execução persistente de todos os controles depende de B e C.

| ID | Risco e controle | Executor / revisor | Frequência, evidência e indicador |
|---|---|---|---|
| G01 | Acesso cruzado. Validar empresa, tenant e papel | IAM / segurança | Por operação, decisão por versão, zero permissões cruzadas |
| G02 | Autoaprovação. Separar elaboração e aceite | Produto / auditoria | Por aprovação, IDs internos segregados, zero aceitações próprias |
| G03 | Alteração fechada. Exigir nova versão ligada à anterior | Dados / controladoria | Por escrita, vínculo e justificativa, zero sobrescritas |
| G04 | Perda de prova. Trilha imutável e logs operacionais sem PII | SRE / privacidade | Por evento e restauração, integridade, cobertura e perda medida |
| G05 | Mudança indevida. PR, testes e decisão independente | Engenharia / gestor de mudança | Por PR, SHA, resultados e reversão comprovada |
| G06 | Regra inadequada. Conferir aplicabilidade por entidade e período | Contabilidade / revisor técnico | Por versão de regra, fonte, vigência e caso de referência |

## A02
O protótipo em platform/governance/policy_kernel.py lê a política declarativa. Exige identificadores canônicos confiáveis, inclusive versão, e devolve decisão, motivo e versão da política. Os atributos dos testes são sintéticos. Não recebe credenciais e não valida identidade externa. B deve vincular identidade comprovada, aplicar a decisão no servidor e banco, impedir corrida no fechamento e gravar a trilha imutável. O código local não é controle produtivo.

## A03
Pendente. Revisor independente deve registrar SHA, resultado por controle, risco residual, exceções com responsável e prazo e decisão. Rejeição mantém a fase B bloqueada. Nenhuma aprovação pode ser inferida do CI.
