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
