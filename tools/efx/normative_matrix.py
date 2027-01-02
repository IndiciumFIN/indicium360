"""Validate the consolidated candidate matrix without promoting its status."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from validators.register_versions import latest


def load_matrix(root=ROOT):
    root = Path(root).resolve()
    path = latest(root, 'normative-matrix')
    return json.loads(path.read_text(encoding='utf-8')), path


def diagnostics(matrix, master):
    errors = []

    def require(condition, message):
        if not condition:
            errors.append(message)

    require(matrix.get('status') == 'CANDIDATE_DISCOVERY_ONLY', 'MATRIX_STATUS_PROMOTED')
    require(matrix.get('certified') is False, 'MATRIX_CERTIFIED')
    require(matrix.get('formal_closure') is False, 'MATRIX_FORMALLY_CLOSED')
    require(matrix.get('approval') == 'PENDING', 'MATRIX_APPROVAL_NOT_PENDING')

    sources = matrix.get('source_catalog') or []
    source_ids = [row.get('id') for row in sources]
    require(all(source_ids) and len(source_ids) == len(set(source_ids)), 'DUPLICATE_OR_EMPTY_SOURCE_ID')
    source_id_set = set(source_ids)
    for row in sources:
        require(row.get('certified') is False, 'SOURCE_CERTIFIED:' + str(row.get('id')))
        require(row.get('formal_closure') is False, 'SOURCE_FORMALLY_CLOSED:' + str(row.get('id')))
        require(row.get('approval') == 'PENDING', 'SOURCE_APPROVAL_NOT_PENDING:' + str(row.get('id')))
        require(row.get('applicability') == 'NOT_ASSESSED', 'SOURCE_APPLICABILITY_PROMOTED:' + str(row.get('id')))

    groups = matrix.get('candidate_reference_groups') or []
    group_ids = [row.get('id') for row in groups]
    require(all(group_ids) and len(group_ids) == len(set(group_ids)), 'DUPLICATE_OR_EMPTY_REFERENCE_GROUP_ID')
    group_id_set = set(group_ids)
    for row in groups:
        require(set(row.get('reference_ids') or []) <= source_id_set, 'UNKNOWN_GROUP_SOURCE:' + str(row.get('id')))
        require(row.get('status') == 'CANDIDATE', 'REFERENCE_GROUP_NOT_CANDIDATE:' + str(row.get('id')))
        require(row.get('approval') == 'PENDING', 'REFERENCE_GROUP_APPROVAL_NOT_PENDING:' + str(row.get('id')))
        require(row.get('applicability') == 'NOT_ASSESSED', 'REFERENCE_GROUP_APPLICABILITY_PROMOTED:' + str(row.get('id')))

    platforms = matrix.get('reference_platforms') or []
    platform_ids = [row.get('id') for row in platforms]
    require(all(platform_ids) and len(platform_ids) == len(set(platform_ids)), 'DUPLICATE_OR_EMPTY_PLATFORM_ID')
    platform_id_set = set(platform_ids)
    for row in groups:
        require(set(row.get('authority_portal_ids') or []) <= platform_id_set,
                'UNKNOWN_AUTHORITY_PORTAL:' + str(row.get('id')))
    for row in sources:
        require(set(row.get('candidate_platform_ids') or []) <= platform_id_set,
                'UNKNOWN_SOURCE_PLATFORM:' + str(row.get('id')))

    pilots = matrix.get('pilots') or []
    pilot_ids = [row.get('pilot_id') for row in pilots]
    require(len(pilots) == 137, 'PILOT_COUNT_MISMATCH')
    require(all(pilot_ids) and len(pilot_ids) == len(set(pilot_ids)), 'DUPLICATE_OR_EMPTY_PILOT_ID')
    for row in pilots:
        require(row.get('applicability') == 'NOT_ASSESSED', 'PILOT_APPLICABILITY_PROMOTED:' + str(row.get('pilot_id')))
        require(row.get('approval') == 'PENDING', 'PILOT_APPROVAL_NOT_PENDING:' + str(row.get('pilot_id')))
        require(set(row.get('candidate_source_refs') or []) <= source_id_set,
                'UNKNOWN_PILOT_SOURCE:' + str(row.get('pilot_id')))

    controls = matrix.get('control_catalog') or []
    control_ids = [row.get('id') for row in controls]
    require(len(controls) == 40, 'CONTROL_COUNT_MISMATCH')
    require(all(control_ids) and len(control_ids) == len(set(control_ids)), 'DUPLICATE_OR_EMPTY_CONTROL_ID')
    control_id_set = set(control_ids)
    for row in controls:
        identifier = str(row.get('id'))
        require(row.get('status') == 'CANDIDATE_NOT_IMPLEMENTED', 'CONTROL_IMPLEMENTATION_PROMOTED:' + identifier)
        require(row.get('certified') is False, 'CONTROL_CERTIFIED:' + identifier)
        require(row.get('formal_closure') is False, 'CONTROL_FORMALLY_CLOSED:' + identifier)
        require(row.get('approval') == 'PENDING', 'CONTROL_APPROVAL_NOT_PENDING:' + identifier)
        require(row.get('applicability') == 'NOT_ASSESSED', 'CONTROL_APPLICABILITY_PROMOTED:' + identifier)
        require(set(row.get('reference_group_refs') or []) <= group_id_set, 'UNKNOWN_CONTROL_REFERENCE_GROUP:' + identifier)
        require(set(row.get('layer_refs') or []) <= control_layer_ids, 'UNKNOWN_CONTROL_LAYER:' + identifier)

    platform_controls = matrix.get('platform_controls') or []
    platform_control_ids = [row.get('id') for row in platform_controls]
    require(all(platform_control_ids) and len(platform_control_ids) == len(set(platform_control_ids)),
            'DUPLICATE_OR_EMPTY_PLATFORM_CONTROL_ID')
    for row in platform_controls:
        identifier = str(row.get('id'))
        require(row.get('status') == 'CANDIDATE_NOT_IMPLEMENTED', 'PLATFORM_CONTROL_IMPLEMENTED:' + identifier)
        require(row.get('certified') is False, 'PLATFORM_CONTROL_CERTIFIED:' + identifier)
        require(set(row.get('reference_group_refs') or []) <= group_id_set,
                'UNKNOWN_PLATFORM_CONTROL_REFERENCE:' + identifier)

    require(matrix.get('candidate_sector_reference_group') in group_id_set, 'UNKNOWN_SECTOR_REFERENCE_GROUP')
    require((matrix.get('internal_source_inventory') or {}).get('status') == 'NOT_IDENTIFIED',
            'INTERNAL_SOURCE_INVENTORY_PROMOTED')
    require(not (matrix.get('internal_source_inventory') or {}).get('records'),
            'UNVERIFIED_INTERNAL_SOURCE_RECORDS')

    expected = {}
    links = (master.get('identifier_reconciliation') or {}).get('links') or {}
    for dimension in ('vertical', 'layer'):
        for row in links.get(dimension, []):
            expected[row['id']] = set(row.get('execution_refs') or [])
    crosswalk = matrix.get('layer_crosswalk') or []
    crosswalk_ids = [row.get('id') for row in crosswalk]
    require(len(crosswalk) == 28, 'LAYER_CROSSWALK_COUNT_MISMATCH')
    require(all(crosswalk_ids) and len(crosswalk_ids) == len(set(crosswalk_ids)),
            'DUPLICATE_OR_EMPTY_CROSSWALK_ID')
    require(set(crosswalk_ids) == set(expected), 'LAYER_CROSSWALK_ID_MISMATCH')
    exec_refs = set()
    for row in crosswalk:
        identifier = str(row.get('id'))
        actual_refs = row.get('execution_refs') or []
        require(bool(actual_refs), 'EMPTY_EXEC_CROSSWALK:' + identifier)
        require(len(actual_refs) == len(set(actual_refs)), 'DUPLICATE_EXEC_CROSSWALK:' + identifier)
        require(set(actual_refs) == expected.get(identifier, set()), 'EXEC_CROSSWALK_DRIFT:' + identifier)
        exec_refs.update(actual_refs)
        require(row.get('status') == 'CANDIDATE', 'CROSSWALK_NOT_CANDIDATE:' + identifier)
        require(row.get('certified') is False, 'CROSSWALK_CERTIFIED:' + identifier)
        require(row.get('formal_closure') is False, 'CROSSWALK_FORMALLY_CLOSED:' + identifier)
        require(set(row.get('reference_group_refs') or []) <= group_id_set, 'UNKNOWN_CROSSWALK_REFERENCE:' + identifier)
        require(set(row.get('control_refs') or []) <= control_id_set, 'UNKNOWN_CROSSWALK_CONTROL:' + identifier)
    require(len(exec_refs) == 97, 'EXEC_LINK_COVERAGE_NOT_97')

    if matrix.get('candidate_sector_reference_group') in group_id_set:
        sector_group = next(row for row in groups if row['id'] == matrix['candidate_sector_reference_group'])
        require(sector_group.get('applicability') == 'NOT_ASSESSED', 'SECTOR_APPLICABILITY_PROMOTED')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    matrix, path = load_matrix(args.root)
    master = json.loads((args.root / 'planning/p.m.master-plan.plan.json').read_text(encoding='utf-8'))
    errors = diagnostics(matrix, master)
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    horizontal = sum(row['dimension'] == 'horizontal' for row in matrix['layer_crosswalk'])
    vertical = sum(row['dimension'] == 'vertical' for row in matrix['layer_crosswalk'])
    exec_count = len({ref for row in matrix['layer_crosswalk'] for ref in row['execution_refs']})
    print(f'{path.name}: {len(matrix["source_catalog"])} references, {len(matrix["pilots"])} pilots, '
          f'{len(matrix["control_catalog"])} controls, {horizontal} H/{vertical} E, {exec_count} EXEC links; '
          'candidate only, not certified or formally closed')
    return 0


control_layer_ids = {f'H{i:02d}' for i in range(1, 17)} | {f'E{i:02d}' for i in range(1, 13)}


if __name__ == '__main__':
    raise SystemExit(main())
