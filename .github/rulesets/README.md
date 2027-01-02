# Rulesets do EFX (EXEC-000094, EXEC-000078)

| Caminho | O que é |
|---|---|
| `*.json` | Contratos versionados. A CI compara cada um com o que está aplicado no GitHub. |
| `history/AAAA-MM-DD/` | Retratos anteriores e contratos retirados. |
| `proposed/` | Alternativas não adotadas. A CI não lê. |
| `archive/` | Versões antigas geradas pelo job de arquivamento. |

## RS-005 retirada em 31/12/2026

Por decisão do proprietário, a RS-005 deixou de ser requisito: a CI não a lê e o validador não a exige.
O contrato foi preservado em `history/2026-12-31/`. A regra bloqueava exclusão e escrita direta em todas
as branches, exceto `main` e `ChuchuBeleza`, o que impedia finalizá-las. Desativar ou excluir a regra no
GitHub é um passo manual do proprietário.

Continuam protegidas: `main` (RS-004) e `ChuchuBeleza` (RS-006).

Toda mudança de ruleset deve entrar por PR, junto com o retrato anterior.
