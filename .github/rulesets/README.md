# Rulesets do EFX (EXEC-000094, EXEC-000078)

| Caminho | O que é |
|---|---|
| `*.json` | Contratos versionados. É o estado que o GitHub **deve** ter; a CI compara com o que está aplicado. |
| `history/AAAA-MM-DD/*.live.json` | Retrato do que o GitHub tinha na data, com o ID e os atores com exceção. |
| `proposed/` | Alternativas ainda não adotadas. Não são lidas pela CI. |
| `archive/` | Versões antigas geradas pelo job de arquivamento. |

## Diferença entre contrato e GitHub em 31/12/2026

- **RS-005:** no GitHub inclui a `ChuchuBeleza` e exige o check `WF-01-Execution-Orchestration`, nome que não existe nos workflows.
  No contrato, exclui `main` e `ChuchuBeleza` e não exige check.
- **RS-006:** no GitHub cobre `main` e `ChuchuBeleza`, sem check. No contrato, cobre só a `ChuchuBeleza` e exige
  `JOB_017-EXEC_000094_required_check`.
- **RS-001 a RS-004:** mesmo estado de ativação nos dois lados.

Enquanto houver diferença, o job de governança acusa `RULESET_DRIFT`.

## Ordem para aplicar

1. Desativar a RS-005 e a RS-006 no GitHub e integrar a PR.
2. Atualizar a RS-005 e a RS-006 com o conteúdo dos contratos e reativar.
3. Rodar a CI e salvar um novo retrato em `history/`.

Os contratos da RS-005 e da RS-006 exigem 1 aprovação. Com um único mantenedor, o autor não aprova a própria PR
e não há ator com exceção. `proposed/EFX-RS-006-MANTENEDOR-UNICO.json` mostra a opção sem aprovação; adotá-la
exige decisão do proprietário e ajuste do validador de workflows.

Toda mudança de ruleset deve entrar por PR, junto com o retrato anterior.
