from pathlib import Path
import json
import shutil
import tempfile
import unittest

from tools.execution import orchestrator


class ExecutionIdPointerTests(unittest.TestCase):
    """A derived pointer whose EXEC list fell behind the plan gets a guarded proposal."""

    def test_stale_execution_ids_are_proposed_and_applied(self):
        ledger = json.loads(orchestrator.LEDGER.read_text(encoding='utf-8'))
        plan = {'items': []}
        for entry in ledger['entries']:
            if entry.get('completion_plan', {}).get('items'):
                plan = entry['completion_plan']
        expected = [row['id'] for row in plan['items']]
        target = 'registers/r.r.register-reconciliation.register.json'
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for path, keys in orchestrator.REGISTER_POINTERS:
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(orchestrator.ROOT / path, root / path)
            data = json.loads((root / target).read_text(encoding='utf-8'))
            data['active_plan_reconciliation']['execution_ids'] = expected[:1]
            (root / target).write_text(json.dumps(data), encoding='utf-8')
            proposals = orchestrator.register_candidates(root, ledger, plan, {'status_counts': {}})
            proposal = next(p for p in proposals if p['path'] == target)
            operation = next(o for o in proposal['operations']
                             if o['op'] == 'replace' and o['path'].endswith('/execution_ids'))
            self.assertEqual(operation['value'], expected)
            orchestrator.validate_register_candidate((root / target).read_bytes(), proposal)


if __name__ == '__main__':
    unittest.main()
