# Efetuar Excel · prévia 1.1

Biblioteca local de atalhos do Excel Desktop para Windows. **Homologação bloqueada.** As teclas são referências documentais. A área de laboratório separa exemplos de Python e minicursos da avaliação do MVP.

## Executar

Linux, Python 3.12, Node.js 20 ou superior. A página funciona localmente sem servidor. Não abra os HTML antigos em archive para avaliar a versão atual.

```sh
python3 -B tools/build.py
python3 -B tools/bench.py
```

Abrir dist/index.html para consultas e dist/bench.html para os ensaios de homologação. A pesquisa não requer cadastro, conexão nem envio de arquivos. Referências externas só são acessadas ao seguir seus links. A opção de idioma afeta as variantes e a ordenação por tecla. Não reconhece automaticamente o teclado físico.

## Validar

```sh
python3 -m venv .venv
.venv/bin/python -m pip install jsonschema==4.26.0
.venv/bin/python -B tools/check.py
.venv/bin/python -B tools/check.py --browser
```

O último comando requer Chrome ou Chromium. O conjunto não publica a página. Para rastrear ensaios, consultar o [plano operacional](PLANO.md), o [dossiê técnico](docs/execucao.md) e o [registro de entregas](gestao/entregas.json).

## Proveniência

O PR anterior foi conferido contra a árvore Git 2f1757fe757e99e757aff7f4444d3a14bd6862aa. Os três controles antigos em planilha ficam no histórico anterior ao PR e suas grades em gestao/origem. Os demais 13 arquivos originais foram reduzidos a dez conteúdos únicos. [Mapa de nomes e hashes](archive/origem.json). SHA256SUMS verifica os dez conteúdos preservados. Os ZIPs e páginas históricos têm finalidade de auditoria. Os dados ativos residem em products/shortcuts e as projeções são geradas sem editar os pacotes.

Para obter o pacote de prévia com os dois HTML e os respectivos hashes, execute python3 -B tools/package_preview.py depois das duas compilações. Para reproduzir os testes do CI em Linux, consulte .github/workflows/efx.yml e tools/ci-requirements.txt. A interface assistiva humana e os atalhos no aplicativo ainda aguardam homologação.

## Revisão R4 · 21/12/2026

A v0.9 está **SUPERSEDED**. A marca VERIFIED não comprova execução. Não hospedar archive, os ZIPs originais ou suas páginas extraídas. As duas páginas avulsas foram preservadas como texto. O empacotador compara os dois HTML com uma reconstrução limpa antes de gerar a prévia. O nome histórico do PNG de duplicatas não comprova seu conteúdo. Manter a revisão na base efx, sem mesclar a árvore inteira na main.

O painel G1 do PMO v0.5.0 e as microtarefas D04, D06 e D07 são históricos. As referências a 8 apontamentos, 116 pendências e 20,5% não representam o estado atual. Há 146 revisões documentais, 11 apontamentos e zero ensaios reais. As grades históricas ficam em gestao/origem. Consultar gestao/registros para a operação.

## Reconciliação do catálogo e do piloto

Os 73 atalhos representam ações. F4 se repete em contextos distintos. Das 72 sequências US únicas, a união com cinco variantes pt-BR ganha Ctrl+N e Ctrl+Alt+T, totalizando 74. As alternativas Ctrl+2 e Ctrl+Alt+N para negrito e Ctrl+4 para sublinhado aparecem como ressalvas. A promoção a tecla canônica depende de ensaio e revisão. Ver [decisões](gestao/revisao-r4.json).

O piloto tem 27 casos por ambiente, com 15 básicos, cinco contextos de F4, Ctrl+A, Alt+= e hora atual, um Ctrl+F5 e seis guias da faixa. CTX-004 permanece reservado sem justificativa histórica disponível. Para Alt+H, N, A, M, W e R, registrar a tecla exibida, o nome local da guia e a guia efetivamente aberta em cada ambiente. G2, G3 e G4 somam 346 casos planejados. Nenhum teste automatizado concede aceite funcional.

Controle de atividades por PR: [docs/controle-atividades.md](docs/controle-atividades.md) e [gestao/atividades.json](gestao/atividades.json). Agentes de IA seguem [AGENTS.md](AGENTS.md).
