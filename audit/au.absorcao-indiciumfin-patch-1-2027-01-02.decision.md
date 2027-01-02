# Decisão de absorção em IndiciumFIN-patch-1 (2027-01-02)

Registro de trilha. Não é register canônico, não cria identidade EFX-FINALIZATION, não altera o ledger 0.161.2, não aprova critério, não fecha EXEC e não autoriza publicação nem merge.

Base lida: `af1b78f1ed3e2ada04f0c07175320094e5f570f7`. Workflow central permanece só o WF-01 (`.github/workflows/efx-m02.yml`), com gatilho em ChuchuBeleza. `main` e os rulesets vivos não são alterados.

## EXEC-000051..097 — promoção a entries: recusada

O ledger `registers/execution/r.e.execution-ledger.register.json` 0.161.2 tem 50 entries, EXEC-000001..050. As identidades 051–097 já existem no plano ativo `EXEC-000050.completion_plan.items` (51 itens, EXEC-000047..097). `validators/validate_registers.py` trata esse plano como a fonte das execuções ainda não iniciadas como entry: a união é `entries` mais os itens do plano cujo id ainda não é entry. `tests/test_execution_closure.py::test_historical_plan_snapshots` fixa esse contrato (entries[:50] e o restante no plano).

Promover 051–097 a entries inventaria execução. No plano, 24 desses 47 itens estão PLANEJADO, sem commit de execução para os campos que as entries 001–050 carregam. Os 47 dossiês em `audit/executions/` estão `formal_closure_status=PENDENTE_VALIDACAO`, `publication_authorized=false` e `formal_closure_authorized=false`. O `ledger_status` de cada dossiê coincide com o `status` do plano (PLANEJADO 24, MERGED 12, PARCIAL 11). MERGED/PARCIAL aí é rótulo de plano, não fechamento. Copiar esse rótulo para `entries[].status` seria lido como execução concluída.

Única divergência de espelho, registrada e não “corrigida” neste passo: CHK-01 dos dossiês EXEC-000051..068 está PENDENTE e o plano aninhado marca CHK-01 como PARCIAL. Nos dossiês 051–097, CHK-01 está PENDENTE em todos os 47. Subir o dossiê a PARCIAL afirmaria evidência que o dossiê não carrega. Descer o plano a PENDENTE reescreveria o plano canônico sem decisão de critério. Nenhum critério passa a APROVADO.

`tools/execution/orchestrator.py::historical_candidate_evidence` continua exigindo as entries 1..49. Entries adicionais não preenchem essa população histórica e não apagam a obrigação já contada pela união. Não há identidade ausente a criar.

## PR #112 (`fix/m02-pinned-mirror-p0-1`, `f081953`) — absorção parcial

Já estavam em `af1b78f`, e não foram recopiadados: `reset_changed_evidence` em `tools/efx/inventory_sync.py`, o teste em `tools/efx/test_runtime_coverage.py`, `MISSING_OPERATIONAL_COMMIT` e `test_missing_pinned_commit_refused`.

Entra agora só o que ainda faltava no delta de três pontos:

- `tools/m02/branch_backup.py` e `tools/m02/commit_divergence.py`: `git -c safe.bareRepository=all`, para o Git não recusar o mirror bare.
- `tools/m02/m02_run.py`: antes do `cat-file` do SHA pinado, `fetch --no-tags --no-recurse-submodules` desse objeto, com `allowed=(0, 128)`. Falha de fetch não vira sucesso; objeto ausente continua `MISSING_OPERATIONAL_COMMIT`.

A PR #112 não é mergeada. O inventário da branch antiga não substitui o de patch-1.

## `fix/efx-ruleset-gate` (`c02b51d`) — cherry-pick recusado

O commit é pai de ChuchuBeleza `695343b` e pede os seis ids, inclusive `EFX-RS-005-OPERATIONAL-WRITE-ALLOWED` `30601320`. Em patch-1, `live_rules()` já lista RS-001..004 e RS-006 (`30943962`) e não lista 30601320. RS-005 está em `.github/rulesets/history/` como retirada. O cherry-pick sobre `af1b78f` conflita em add/add nos JSON de RS-001..004 e RS-006, em rename/rename de RS-005/RS-006 e em conteúdo de `tools/efx/__main__.py`. Resolver a favor do commit recolocaria o ruleset de escrita operacional e perderia a leitura de fork e a limitação `update_allows_fetch_and_merge` de repositório não-fork já presentes no gate. Rulesets vivos não são alterados. Nada deste commit entra.

## `stages.py` de IndiciumFIN-patch-2 e patch-3 — já absorvido, sem segundo edit

Os dois ramos têm o mesmo diff de quatro linhas contra ChuchuBeleza: trocam `refs/remotes/origin/test/efx-pilots` pela tag `refs/tags/backup/2026-12-31/test/efx-pilots` e pelo SHA `613aaf8d3b69b84ee5250842bc5b506d6f361604`. patch-1 já faz isso em `PILOT_TAG` / `pilot_baseline()`, e ainda falha com `PILOT_BASELINE_TAG_MISSING` se a tag não existe. O cherry-pick de `d686cbd` conflita com essa função. Permanece a forma já em patch-1. Não há terceiro `stages.py`.

## PR #84 — sem workflow paralelo e sem troca de base

Head `23204351368ca0d24d89754ce674588c2ca0ddd8`, base ChuchuBeleza, draft, `mergeable_state=blocked`. O parent do head é `695343b`, não patch-1. Trocar a base para IndiciumFIN-patch-1 nesse head inverteria o que patch-1 já tem à frente de ChuchuBeleza. A base não muda neste passo. A PR não é mergeada.

Não entra em patch-1:

- `.github/workflows/efx-implementation.yml` (segundo workflow, gatilho na branch de evidência). A linha `fetch-depth: 0` que a PR adicionava em `efx-m02.yml` já está no JOB_003 de patch-1.
- `governance/g.efx-rulesets-observation.contract.json`, porque a observação inclui o id `30601320`.
- `tools/efx/artifact_ownership.py`, o contrato de 206 artefatos com baseline `695343b`, e `tools/efx/test_artifact_ownership.py`. Na árvore de `af1b78f` a suíte não fecha: `apply()` atual não aceita a assinatura antiga; o estado sai `HOLD_MAPPING` e não `CANDIDATE_MAPPING_COMPLETE`; caminho fora do contrato (`.github/CODEOWNERS`) aparece como revisão. Não se liga isso ao `workflow_gate`.
- Os ganchos antigos de `__main__.py`, `executors.py`, `program_run.py`, `inventory_sync.py`, `official_linkage.py` e `runtime_coverage.py` dessa branch. São a árvore anterior e reabririam gate bloqueante e o RS-005.

Entra, sem chamada a partir do WF-01, porque `tools.efx.test_delivery_v3_validator` passa isolado (18 testes) e o contrato declara `formal_compliance_claim=false`, `canonical_writeback=false`, `publication_authorized=false`, `certification_authorized=false`, `status=CANDIDATE_PENDING_RATIFICATION`:

- `governance/g.efx-delivery-standard-v3.contract.json`
- `governance/g.efx-delivery-standard-v3.schema.json`
- `tools/efx/efx_delivery_v3_validator.py`
- `tools/efx/test_delivery_v3_validator.py`

A retirada do workflow na branch `efx-exec/exec-000071-evidence` é o commit `77054574a3db4d8dc58400a6b02a668fe5dabea8` (pai `23204351368ca0d24d89754ce674588c2ca0ddd8`), fast-forward, sem force-push. Não reescreve os commits de evidência já publicados. A base da PR #84 continua ChuchuBeleza.
