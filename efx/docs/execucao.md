# EFX · evidências e fronteiras operacionais

A arquitetura atende uma aplicação estática local com entrega versionada. Os controles operacionais passam pelo GitHub. A área experimental não amplia o escopo de homologação do MVP.

## E01

73 ações e 73 atalhos, 74 sequências, 73 vínculos, 73 evidências, 5 variantes e 2 fontes saem do pacote atomizado. A matriz reconcilia 146 pares por identificação, título e tecla US. A revisão documental anterior é preservada sem inferir execução funcional. O validador verifica hashes, relações reversas, referências e domínio das fontes. Os testes de corrupção e ausência de status estão em tests/integrity.py.

## E02

O compilador exige ação e atalho ativos. A busca filtra novamente, inclusive por ID e relacionados. tests/search.cjs exercita 20 consultas, 4 negativas e 73 desativações. Os documentos HTML históricos não são a fonte de execução. A busca é determinística. Não há geração de combinações por modelo de linguagem.

## E03

A interface é PT-BR. Há quatro perfis para cruzar idioma do aplicativo e teclado. As combinações em inglês aparecem como referência US. Cinco candidatas locais permanecem sinalizadas. A consulta por F4 mantém dois contextos. Ctrl+A exige diferenciar abertura e seleção. Ctrl+F5 requer comparar janela e atualização de dados. tests/matrix.cjs consulta por combinação e título nos 346 casos. Não aciona o Excel.

## Laboratório

Os exemplos Python usam apenas o catálogo CORE em rascunho. A estrutura é validada com o schema do acervo. Os 38 exemplos são testados em processos separados no Linux, em diretórios temporários com entradas fictícias. O teste de stat usa apenas metadados. Um código de saída zero não prova correção financeira ou equivalência com Windows. O backlog de extensões não é executado. Os minicursos incluem SOMASES, CONT.SES, Table.SelectRows e Table.Group com entradas pequenas e resposta verificável. As questões e os exercícios foram testados no fluxo simulado. As expressões precisam de validação nos aplicativos.

## Camadas horizontais

| Camada | Implementação e controle | Fronteira |
|---|---|---|
| G | Registros, papéis, risco, histórico Git, gates e recusa de liberação | Política do repositório e aprovação independente devem ser verificadas pelo responsável |
| Experiência | SMART, EFX e FAMILIAR consultam os mesmos objetos. Busca, categoria, foco, aviso, links e feedback local | Ensaios de acessibilidade humana pendentes |
| Domínio | Contratos de ação, atalho, tecla, fonte e evidência. Identificadores estáveis | Propostas de idioma não viram aprovação |
| T1 | Sem conta ou token de cliente, nenhum upload, CSP com hash de script e conteúdo textual seguro | IAM e cofre de serviço ficam condicionados à futura oferta conectada |
| T2 | Leitura local, contratos JSON e exportação de roteiros JSONL | Sem gateway, broker ou serviço remoto instalado |
| T3 | Duração e resultado dos ensaios em console, limite de tempo e de tamanho, sem registro de consultas | Sem SLO de produção ou telemetria de usuários |
| T4 | Extração controlada, validação de IDs, inventário SHA-256 e reconciliação com fontes | Não há lago de dados ou informação de clientes |
| T5 | CI de PR com permissões de leitura, geração reprodutível, dependências web externas ausentes e limite de 400 kB | Sem infraestrutura em nuvem nem custos provisionados |
| T6 | ZIP de recuperação em diretório temporário, restauração e comparação binária | RTO e RPO de operação real ainda não aferidos |

## Evidência e responsabilidade

A bateria de testes é executável em tools/check.py. Resultado de CI não é aceite humano. Para preservar privacidade, guardar capturas, nomes e arquivos de trabalho fora do Git. Revisar fontes e políticas em cada mudança de versão do Excel, inclusive conflitos de idioma e contexto. Dados de execução não devem ser enviados ao navegador.

## Fluxo de evidências

O ensaio tests/roundtrip.py requer Chrome e Playwright para Python 1.51.0. Ele interage com a página gerada sem modificar o HTML, anexa um arquivo fictício por lote, baixa uma sessão, compara seis hashes, retoma os registros e testa a rejeição de duplicata e importação inválida. Os fixtures temporários não entram nos registros operacionais.

## Revisão documental G1 · 20/12/2026

As onze análises técnicas em gestao/registros/riscos.json apontam a ação observável e o ensaio sugerido para cada risco. As seções do Excel para Windows nas referências [pt-BR](https://support.microsoft.com/pt-br/accessibility/excel/keyboard-shortcuts-in-excel) e [en-US](https://support.microsoft.com/en-us/accessibility/excel/keyboard-shortcuts-in-excel) foram confrontadas por função. A proposta ENCAMINHADO_G2 não é aprovação. Decisão permanece HOLD_HUMAN até revisão independente.

A seção de atalhos frequentes e a seção de formatação apresentam alternativas divergentes para negrito em português. A biblioteca preserva a variante original, sinaliza a divergência e orienta a conferência de cada alternativa. Ctrl+A exige verificar separadamente abertura e extensão da seleção. F4 depende de edição de fórmula ou repetição da última ação. Ctrl+F5 requer observar o estado da janela e a atualização dos dados. Distinguir o acento grave de apóstrofo durante o ensaio físico. Os roteiros privados antigos permanecem reconhecíveis porque os novos avisos são apresentados sem alterar as chaves de importação.

## Experiência e recuperação

O teste tests/accessibility.py executa com Chrome, Playwright e axe-core 4.10.3. Confere quatro larguras, percurso pelo teclado, comportamento do foco, ausência de requisições HTTP externas durante o fluxo e regras automatizadas WCAG 2.0 e 2.1 A/AA. O navegador não substitui avaliação com leitor de tela e usuários. O tempo do evento load é uma amostra de laboratório e não uma garantia de desempenho.

O teste tests/restore.py extrai o commit 8efe6532 em diretório temporário, confere os arquivos preservados e compara os dois HTML reconstruídos aos hashes anteriores. É necessário dispor do objeto Git dessa revisão. Manter a revisão acessível para futura recuperação. Restaurar uma prévia não autoriza a distribuição.

## E09

[Execução de referência](https://github.com/IndiciumFIN/indicium360/actions/runs/50711040166) no commit 648224c7. A reconstrução em diretório limpo recuperou os dois HTML do commit 8efe6532, com hashes idênticos. A navegação não gerou requisições externas no percurso testado. Os tempos indicativos do evento load foram 72,8 ms na biblioteca e 32,6 ms na bancada. O axe não apontou violações automáticas nos seis estados avaliados. A avaliação assistiva manual permanece em E08.

O pacote de prévia inclui apenas os dois documentos offline e o manifesto SHA256SUMS. As dependências Python do CI são fixadas em tools/ci-requirements.txt e verificadas com pip check. Isso testa consistência das versões instaladas. Não representa varredura de vulnerabilidades ou certificação. O pacote funciona sem essas dependências. Em cada revisão comparar os hashes do CI com o build local antes de distribuir para teste.

## R5 · revisão independente e resultados esperados

Em G1, o aprovador não pode ser o responsável por nenhum dos pareceres. O validador compara identificadores após remover espaços externos e normalizar maiúsculas. A confirmação da identidade continua humana. tests/review.py trabalha em cópia temporária e exercita aprovação sintética, autoaprovação, parecer vazio e falta de evidência.

Os 38 exemplos Python têm verificações por identificador no catálogo fixado por hash. Elas conferem variáveis, saídas, arquivos ou propriedades de cada exemplo em Linux. O caso zip_longest demonstra alinhamento por posição e não deve ser interpretado como conciliação por chave. Os quatro gabaritos são recalculados em Python a partir de entradas sintéticas independentes. A execução nativa de SOMASES, CONT.SES e das duas consultas M continua pendente. Esta revisão não altera os HTML da R4 nem promove itens DRAFT.

## R6 · portabilidade dos testes

A suíte confere o hash do catálogo original. Para quatro exemplos com caminhos absolutos, troca os literais de unidade por caminhos relativos ao diretório temporário de cada processo, com separadores nativos. O fluxo inclui um trabalho Windows com Python 3.12. O resultado desse trabalho deve ser consultado por commit. Mesmo após sucesso, a execução comprova apenas os exemplos com entradas sintéticas e caminhos adaptados. Os diretórios corporativos e o Excel Desktop ficam fora do teste.

[Log Linux da R5](https://github.com/IndiciumFIN/indicium360/actions/runs/50744790956/job/156588001276). A contagem de 73 desativações corresponde ao laço de tests/search.cjs sobre os registros compilados.

## Verificação complementar da R6

O fluxo Windows executa primeiro o modo portátil com quatro substituições de caminho. O segundo passo usa os 38 trechos originais em uma máquina Windows descartável do GitHub. O teste reserva as pastas Finance e Fechamento na unidade C com criação exclusiva e remove somente as pastas que conseguiu criar. O catálogo permanece fixado por hash. Os dados são sintéticos e a execução não abre o Excel. A equivalência funcional de E12 continua sujeita a revisão humana.

Para FIN-PY-PATH-STAT-007, o arquivo tem 21 bytes e instante Unix 1700000000. A saída esperada é fixa em UTC, 2023-11-14 22:13:20. O limite por processo é de 15 segundos no Windows e 6 no Linux. O registro de falha identifica o exemplo.

O validador formal exige arquivo interno existente e verifica se a seção indicada corresponde à entrega. Ele não avalia a suficiência do conteúdo.
