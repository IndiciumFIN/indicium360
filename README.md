# Indicium360

[Plano de recuperação e evolução](PLANO.md) · [Registro de entregas](gestao/entregas.json)

Acervo financeiro de 20/12/2026. O diretório [sistema-contabil-financeiro](sistema-contabil-financeiro) reproduz os 37 arquivos da origem `22190d57795faf75f683691d0d8b9de2c531bc93` sem alterações. São 18 arquivos de backend, 17 de frontend e 2 de documentação. O índice em referencias é histórico e descreve a página da raiz da main.

## Limitações

O sistema não foi homologado. Os 11 arquivos abaixo contêm a mesma resposta de erro 500 em vez do código esperado. O [inventário](INVENTARIO.tsv) registra os identificadores Git para conferência. A recuperação das versões funcionais continua pendente.

- sistema-contabil-financeiro/backend/balancete_service.py
- sistema-contabil-financeiro/backend/balancetes.py
- sistema-contabil-financeiro/backend/consulta_rfb.py
- sistema-contabil-financeiro/backend/empresa.py
- sistema-contabil-financeiro/backend/empresas.py
- sistema-contabil-financeiro/backend/main.py
- sistema-contabil-financeiro/backend/plano_contas_service.py
- sistema-contabil-financeiro/frontend/App.jsx
- sistema-contabil-financeiro/frontend/CadastroEmpresas.jsx
- sistema-contabil-financeiro/frontend/ImportarBalancetes.jsx
- sistema-contabil-financeiro/frontend/PlanoContas.jsx

A branch preserva o histórico da main. Não mesclar diretamente na main, pois a árvore contém somente o acervo financeiro e seus registros.

