"""Candidate global completion over twenty dimensions, read from the existing registers.

A dimension without a defined measure is reported as not measured, never as zero.
Eligibility for review is not completion, and a merged execution is not a closed
activity. The weighted percentage stays unpublished until the Master policy is
approved and every weighted group is fully measured. Nothing is written back.
"""
import argparse
import json
from pathlib import Path

from tools.efx.delivery_matrix import LEDGER, MASTER, build
from tools.efx.official_linkage import _population
from tools.efx.pending_gates import module_certification
from validators.register_versions import latest


def _json(root, path):
    return json.loads((Path(root) / path).read_text(encoding='utf-8'))


def measures(root, results=None, layers=None):
    """(done, total, rule) for each measurable dimension; a missing key is not measured."""
    root = Path(root)
    rows = build(root)['executions']
    population = _population(_json(root, LEDGER))
    criteria = [c for r in rows for c in r['criteria']]
    subactivities = [s for r in rows for s in r['subactivities'] if s['parent'] is None]
    activities = _json(root, MASTER)['activities']
    artifacts = _json(root, latest(root, 'artifact-work-status'))['artifacts']
    owned = {p for r in rows for p in r['owned_artifacts']}
    modules = module_certification(root)
    pilots = [p for p in _json(root, latest(root, 'pilot-registry'))['pilots'] if p.get('type') != 'UNASSIGNED']
    normative = _json(root, 'registers/normative-matrix.v0.3.0.json')['pilots']
    identifiers = [r['id'] for r in rows]
    out = {
        'D01': (sum(r['status'] == 'CONCLUIDO' for r in rows), len(rows), 'STATUS_CONCLUIDO'),
        'D02': (sum(a.get('status') == 'CONCLUIDO' for a in activities), len(activities), 'ACTIVITY_STATUS_CONCLUIDO'),
        'D03': (sum(s['status'] == 'CONCLUIDO' for s in subactivities), len(subactivities), 'SUBACTIVITY_STATUS_CONCLUIDO'),
        'D04': (sum(c['status'] == 'APROVADO' and c['closed'] for c in criteria), len(criteria), 'APPROVED_AND_CLOSED'),
        'D06': (sum(a['path'] in owned and a['stages']['classification'] == 'DONE' for a in artifacts), len(artifacts), 'OWNED_AND_CLASSIFIED'),
        'D10': (modules['certified_count'], len(modules['modules']), 'MODULE_CERTIFIED_FLAG'),
        'D11': (sum(bool(p.get('contract_ref')) for p in pilots), len(pilots), 'CONTRACT_PRESENT'),
        'D12': (sum(p.get('approval') != 'PENDING' for p in normative), len(normative), 'NORMATIVE_NOT_PENDING'),
        'D18': (sum(population[i].get('certified') is True for i in identifiers), len(identifiers), 'CERTIFIED_FLAG'),
    }
    if results:
        out['D14'] = (sum(all(c['ok'] for c in v['checks']) for v in results.values()), len(results), 'EXECUTION_CHECKS')
    if layers:
        for key, name in (('D07', 'horizontal_layers_certified'), ('D08', 'vertical_layers_certified')):
            done, total = (int(v) for v in layers[name].split('/'))
            out[key] = (done, total, 'LAYER_CERTIFIED_REPORT')
    return out


def evaluate(policy, found):
    dimensions = []
    for row in policy['dimensions']:
        value = found.get(row['id'])
        measured = bool(value and value[1])
        dimensions.append({**row, 'measured': measured, 'rule': value[2] if value and len(value) > 2 else None,
                           'done': value[0] if measured else None, 'total': value[1] if measured else None,
                           'ratio': value[0] / value[1] if measured else None})
    ratios = {d['id']: d['ratio'] for d in dimensions}
    groups = []
    for group in policy['groups']:
        values = [ratios[i] for i in group['dimensions']]
        complete = all(v is not None for v in values)
        groups.append({**group, 'progress': sum(values) / len(values) if complete else None,
                       'unmeasured': [i for i in group['dimensions'] if ratios[i] is None]})
    approved = policy.get('approved') is True
    usable = approved and all(g['progress'] is not None for g in groups)
    percent = None
    if usable:
        percent = round(100 * sum(g['weight'] * g['progress'] for g in groups) / sum(g['weight'] for g in groups), 2)
    return {'policy_version': policy['version'], 'policy_approved': approved,
            'dimensions': dimensions, 'groups': groups,
            'measured_dimensions': sum(d['measured'] for d in dimensions),
            'global_percent': percent,
            'global_status': 'COMPUTED' if usable else 'HOLD_POLICY_NOT_APPROVED' if not approved else 'HOLD_UNMEASURED',
            'canonical_writeback': False}


def report(root, results=None, layers=None):
    return evaluate(_json(root, MASTER)['completion_policy'], measures(root, results, layers))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--executions', help='executions.json written by tools.efx.p0')
    parser.add_argument('--layers', help='report written by tools.efx_layer_auditor')
    args = parser.parse_args(argv)
    results = json.loads(Path(args.executions).read_text(encoding='utf-8')) if args.executions else None
    layers = json.loads(Path(args.layers).read_text(encoding='utf-8'))['position_summary'] if args.layers else None
    print(json.dumps(report(Path.cwd(), results, layers), ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
