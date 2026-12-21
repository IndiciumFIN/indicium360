# EFX · execução e aceite por etapa

[Entregas E01 a E12](gestao/entregas.json) · [Plano histórico](archive/plano-anterior.md) · [Gates](gestao/registros/gates.json)

| Etapa | Resultado técnico | Condição ainda necessária |
|---|---|---|
| E01 | Cadastro, referências e matriz bilíngue conciliados | Revisão humana das divergências em G1 |
| E02 | Exclusão de inativos na compilação e consulta | Regressão a cada alteração |
| E03 | Idioma, perfil, variantes e alerta de conflito | Verificar combinação local e contexto no Excel |
| E04 | 11 apontamentos de 10 atalhos, incluindo dois para 030 | Parecer por risco, responsável, destino, evidência e aprovação G1 |
| E05 | G2 preparado com 37 casos | Executar 21 em E01 e 16 em E02 |
| E06 | G3 preparado com 146 casos | 73 por ambiente nativo |
| E07 | G4 preparado com 146 casos | 73 por ambiente cruzado |
| E08 | Interface responsiva, semântica e controle de foco | Medir contraste, zoom, teclado e leitor de tela com avaliadores |
| E09 | CSP, hashes, compilação determinística e restauração ensaiada | Revisar dependências e recuperar a versão aprovada em máquina independente |
| E10 | Pré-validação de liberação com bloqueio por padrão | Decisão humana, versão, aprovador, canal, prazo e plano de retirada |
| E11–E12 | Laboratório de quatro exercícios e 38 exemplos | Direitos, demanda, revisão editorial, resultados semânticos e escopo de entrega separados |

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

Gates são sequenciais. A aprovação no registro exige revisor diferente dos executores funcionais. O responsável independente confirma identidade, evidência e conflitos no PR. Não há assinatura digital embutida. Reexecutar caso após correção. Antes de liberar, usar python3 -B tools/release.py DIRETORIO_PRIVADO para conferir os hashes dos 329 anexos e os estados. O comando não faz deploy.

Em incidente, suspender distribuição, identificar o build por SHA-256, recuperar a última revisão aprovada em diretório isolado, confirmar SHA256SUMS, reconstruir e repetir a bateria. Sem versão aprovada, manter indisponível. Não usar os protótipos antigos como versão de produção.

## Bancada de homologação desconectada

Execute python3 -B tools/bench.py e abra dist/bench.html em navegador moderno. Escolha um dos seis lotes. A página apresenta os 329 roteiros e recolhe somente resultados informados após execução real no Windows. Utilize identificador pseudônimo, entrada sintética e anexo sem dados pessoais. A bancada calcula SHA-256 localmente e indica como nomear o arquivo fora do repositório. Exporte a sessão antes de fechar. A página não mantém resultados entre sessões.

Em ambiente privado com Python 3.12, execute python3 -B tools/verify_session.py CAMINHO_JSON DIRETORIO_DE_ANEXOS. A verificação recusa caso repetido, ambiente divergente e hash inválido. Não publique a sessão. Após revisão, transcreva somente metadados sanitizados para os registros, preservando anexos privados. A bancada não automatiza o Excel nem comprova a veracidade de uma declaração humana.
