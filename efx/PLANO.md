# EFX · execução e aceite por etapa

[Entregas E01 a E12](gestao/entregas.json) · [Plano histórico](archive/plano-anterior.md) · [Gates](gestao/registros/gates.json)

| Etapa | Resultado técnico | Condição ainda necessária |
|---|---|---|
| E01 | Cadastro, referências e matriz bilíngue conciliados | Revisão humana das divergências em G1 |
| E02 | Exclusão de inativos na compilação e consulta | Regressão a cada alteração |
| E03 | Idioma, perfil, variantes e alerta de conflito | Verificar combinação local e contexto no Excel |
| E04 | 11 apontamentos de 10 atalhos, incluindo dois para 030 | Parecer por risco, responsável, destino, evidência e aprovação G1 |
| E05 | G2 preparado com 54 casos | Executar 27 em E01 e 27 em E02 |
| E06 | G3 preparado com 146 casos | 73 por ambiente nativo |
| E07 | G4 preparado com 146 casos | 73 por ambiente cruzado |
| E08 | Interface responsiva, semântica e controle de foco | Medir contraste, zoom, teclado e leitor de tela com avaliadores |
| E09 | CSP, hashes, compilação determinística e restauração ensaiada | Repetir o controle em cada revisão. Prévia anterior restaurada no CI, sem autorização produtiva |
| E10 | Pré-validação de liberação com bloqueio por padrão | Decisão humana, versão, aprovador, canal, prazo e plano de retirada |
| E11–E12 | Laboratório de quatro exercícios e 38 exemplos | Direitos, demanda, revisão editorial, validação nativa e escopo de entrega separados |

## Execução em Windows

Usar arquivo sintético descartável e versão autorizada do Excel. Registrar sistema, build, idioma, layout e estado da seleção. E01 é PT-BR com ABNT2, E02 inglês com US, E03 PT-BR com US e E04 inglês com ABNT2. A matriz é um plano de ensaio. Gerar o roteiro JSONL em local privado com um comando por ambiente.

```sh
python3 -B tools/session.py G2 E01
python3 -B tools/session.py G2 E02
python3 -B tools/session.py G3 E01
python3 -B tools/session.py G3 E02
python3 -B tools/session.py G4 E03
python3 -B tools/session.py G4 E04
```

Para G1, registrar decisão e Parecer em riscos.json após verificar a fonte. Para G2, atualizar observações em g2_casos.json. Para G3 e G4, usar ensaios.json com Caso ID, Status funcional, Executor, Versão/build, Resultado observado, Arquivo evidência e SHA256. Usar identificadores sem nomes pessoais. Conservar anexos fora do repositório, com caminhos relativos. Status aceitos incluem PENDENTE para casos ainda não submetidos no piloto e PASSOU, FALHOU ou BLOQUEADO para observações. Preservar tentativas anteriores no histórico.

Gates são sequenciais. A aprovação no registro exige revisor diferente dos executores funcionais. O responsável independente confirma identidade, evidência e conflitos no PR. Não há assinatura digital embutida. Reexecutar caso após correção. Antes de liberar, usar python3 -B tools/release.py DIRETORIO_PRIVADO para conferir os hashes dos 346 anexos e os estados. O comando não faz deploy.

Em incidente, suspender distribuição, identificar o build por SHA-256, recuperar a última revisão aprovada em diretório isolado, confirmar SHA256SUMS, reconstruir e repetir a bateria. Sem versão aprovada, manter indisponível. Não usar os protótipos antigos como versão de produção.

## Bancada de homologação desconectada

Execute python3 -B tools/bench.py e abra dist/bench.html em navegador moderno. Escolha um dos seis lotes. A página apresenta os 346 roteiros e recolhe somente resultados informados após execução real no Windows. Utilize identificador pseudônimo, entrada sintética e anexo sem dados pessoais. A bancada calcula SHA-256 localmente e indica como nomear o arquivo fora do repositório. Exporte a sessão antes de fechar. A página não mantém resultados entre sessões.

Em ambiente privado com Python 3.12, execute python3 -B tools/verify_session.py CAMINHO_JSON DIRETORIO_DE_ANEXOS. A verificação recusa caso repetido, ambiente divergente e hash inválido. Não publique a sessão. Após revisão, transcreva somente metadados sanitizados para os registros, preservando anexos privados. A bancada não automatiza o Excel nem comprova a veracidade de uma declaração humana.

### Retomada e conferência da sessão

Na bancada, use **Retomar registros exportados** para selecionar um JSON exportado pela própria ferramenta. A carga inteira é recusada se houver um caso já registrado, campos obrigatórios ausentes, hash malformado ou divergência no roteiro. Um hash com formato correto ainda requer comparação com o anexo. Use **Próximo caso pendente no lote** para avançar. Os resultados retomados permanecem travados. Exporte novamente antes de sair.

A conferência local e a pré-liberação usam o mesmo controle de arquivo. Conserve cada evidência diretamente na pasta privada com nome igual ao ID do caso e extensão opcional de 1 a 10 caracteres alfanuméricos. Limite de 20 MiB. Não use links simbólicos. Os registros públicos G3 e G4 precisam identificar Atalho ID e Ambiente pelo código curto E01, E02, E03 ou E04 conforme o roteiro. O JSON privado apresenta o idioma e layout por extenso. Não copie informações pessoais para o Git.

Em G1, escolher um aprovador distinto de todos os responsáveis pelos pareceres. Registrar Decisão como RESOLVIDO ou ENCAMINHADO_G2, preencher Parecer, Responsável e Evidência por risco. Um encaminhamento só autoriza o ensaio contextual. A aprovação documental não comprova compatibilidade real.

## Completude R6

Execute `python3 -B gestao/validar.py` na raiz. A base são as doze entregas de gestao/entregas.json. Cada peso_pct é inteiro positivo e a soma deve ser 100. A proporção simples divide as entregas concluídas por 12. A ponderada soma os pesos das concluídas após validação do plano. Os pesos são a convenção de acompanhamento proposta na revisão de 21/12/2026, sem crédito parcial nem efeito sobre a decisão de publicação.

O estado CONCLUIDO requer referência de evidência e dependências concluídas. E04 a E07 exigem ainda aprovação do respectivo gate. A conferência humana da suficiência das evidências permanece necessária. O validador verifica o piloto por ambiente e confronta a descrição de E05 com a matriz. Os ensaios preparados e as consultas simuladas não contam como execução no Excel.
