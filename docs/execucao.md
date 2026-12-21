# EFX · evidências e fronteiras operacionais

A arquitetura atende uma aplicação estática local com entrega versionada. Os controles operacionais passam pelo GitHub. A área experimental não amplia o escopo de homologação do MVP.

## E01

73 ações e 73 atalhos, 74 sequências, 73 vínculos, 73 evidências, 5 variantes e 2 fontes saem do pacote atomizado. A matriz reconcilia 146 pares por identificação, título e tecla US. A revisão documental anterior é preservada sem inferir execução funcional. O validador verifica hashes, relações reversas, referências e domínio das fontes. Os testes de corrupção e ausência de status estão em tests/integrity.py.

## E02

O compilador exige ação e atalho ativos. A busca filtra novamente, inclusive por ID e relacionados. tests/search.cjs exercita 20 consultas, 4 negativas e 73 desativações. Os documentos HTML históricos não são a fonte de execução. A busca é determinística. Não há geração de combinações por modelo de linguagem.

## E03

A interface é PT-BR. Há quatro perfis para cruzar idioma do aplicativo e teclado. As combinações em inglês aparecem como referência US. Cinco candidatas locais permanecem sinalizadas. A consulta por F4 mantém dois contextos. Ctrl+A exige diferenciar abertura e seleção. Ctrl+F5 requer comparar janela e atualização de dados. tests/matrix.cjs consulta por combinação e título nos 329 casos. Não aciona o Excel.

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
