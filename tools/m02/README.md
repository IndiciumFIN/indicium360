# M02: inventory of all branches (candidate)

Modules `branch_census` to `m02_pipeline` come from the package `EFX_M02_CORR07_v0.1.0` (118 tests).
`dependency_extraction`, `format_validation`, `identity`, `ownership`, `disposition`, `secret_scan`
and `m02_run` complete the run over every branch.

    python -m unittest discover -s tools/m02
    python tools/m02/m02_run.py https://github.com/IndiciumFIN/indicium360 /tmp/m02-out

Read-only towards the remote. `PASS_CANDIDATE` is not formal closure; no result authorizes
deleting a branch. Canonical registers are not updated by these scripts.
