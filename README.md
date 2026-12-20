# Indicium360

Plataforma de demonstrações, indicadores e controles corporativos. **Etapa A em revisão independente. Homologação e produção bloqueadas.**

- [Plano único e sequência A–F](PLANO.md)
- [Inventários, critérios e controles H01–H07 e A01–A03](docs/etapa-A.md)
- [Catálogo de arquitetura](gestao/arquitetura.json)
- [Entregas, responsáveis e critérios de aceite](gestao/entregas.json)
- [Cenário de liquidez com dados sintéticos](homologacao/liquidez.json)

A árvore pertence à branch indicium360. A main e o EFX têm escopos próprios. A pasta archive contém evidências históricas sem garantia de execução. Os documentos de 2025 descrevem intenções e resultados históricos, sem atestar a implementação atual.

## Verificação local

Na raiz do checkout, com Git e Python 3.10 ou superior, execute os dois primeiros comandos. O terceiro reproduz as falhas do legado sem validar a aplicação inteira.

```sh
python3 gestao/validar.py
python3 -B -m unittest discover -s tests
python3 tests/indicium.py archive/legado/backend/analises.py
```
