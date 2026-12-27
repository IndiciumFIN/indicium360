"""Regression for the pending census. Tests only; no operational action."""
import copy
import subprocess
import unittest
from pathlib import Path
from pending_inventory import (ACTIVITIES, HANDOFF, LEDGER, MASTER, NORMS, PILOTS, PLAN,
                               RECONCILIATION, WORK, enumerate_pending, read_snapshot)
from program_run import ABSORPTION, ROOT, rows_by_id
from validators.register_versions import latest
from validators.validate_registers import pilot_relationship_diagnostics


class PendingInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sha = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],
                                          text=True).strip()
        paths = {name: name for name in (LEDGER, MASTER, WORK, RECONCILIATION, HANDOFF, PLAN)}
        for logical, name in ((ACTIVITIES, 'activity-registry'), (PILOTS, 'pilot-registry'), (NORMS, 'normative-matrix')):
            paths[logical] = latest(ROOT, name).relative_to(ROOT).as_posix()
        cls.data, cls.sources = read_snapshot(ROOT, cls.sha, paths)

    def census(self, data=None, rows=None, proof=None):
        data = self.data if data is None else data
        direct, planned = rows_by_id(data[LEDGER])
        if rows is None:
            rows = [{'branch':'ChuchuBeleza','path':'fixture.txt','commit':self.sha,
                     'blob_sha':'a'*40,'classification':'PRESERVE','reason':'fixture'}]
        if proof is None:
            proof = {'rows':len(rows),'occurrences':len(rows),'complete':True}
        return enumerate_pending(data, direct, planned, {'branches':{'ChuchuBeleza':self.sha}},
                                 rows, proof, {'controls':[]},
                                 pilot_relationship_diagnostics(data[WORK],data[MASTER]),
                                 self.sources, self.sha, ABSORPTION)

    def test_complete_known_source_populations(self):
        c = self.census()
        count = c['counts_by_population']
        direct, planned = rows_by_id(self.data[LEDGER])
        self.assertEqual(count['EXEC'],len(set(direct)|set(planned)))
        self.assertEqual(count['LEGACY_ACTIVITY'],len({x['id'] for x in
                          self.data[MASTER]['activities']+self.data[ACTIVITIES]['activities']}))
        self.assertEqual(count['PILOT_DELIVERABLE'],sum(len(p['documentation']) for p in self.data[MASTER]['pilots']))
        self.assertEqual(count['ARTIFACT_STAGE'],len(self.data[WORK]['stages'])*len(self.data[WORK]['artifacts']))
        self.assertEqual(count['AUT_REQUIREMENT'],120)
        self.assertEqual(count['AUTOMATION_FRONT'],18)
        self.assertEqual(count['TECHNICAL_PENDING'],24)
        self.assertEqual(count['GLOBAL_GATE'],20)
        self.assertEqual(count['MODULE'],12)
        self.assertEqual(count['VERTICAL_DELIVERY'],12)
        self.assertFalse(c['global_completeness_certified'])
        self.assertFalse(c['canonical_writeback'])
        self.assertFalse(c['counts_additive'])
        self.assertEqual(c['record_count'],sum(count.values()))
        self.assertEqual(c,self.census())

    def test_reject_duplicate_occurrence(self):
        row = {'branch':'ChuchuBeleza','path':'fixture.txt','commit':self.sha,
               'blob_sha':'a'*40,'classification':'PRESERVE'}
        with self.assertRaisesRegex(ValueError,'DUPLICATE_SOURCE_RECORD'):
            self.census(rows=[row,row])

    def test_fail_closed_when_proof_incomplete(self):
        c = self.census(proof={'rows':1,'occurrences':2,'complete':False})
        self.assertFalse(c['global_completeness_certified'])
        self.assertTrue(any(x.get('proof_complete') is False for x in c['findings']))

    def test_missing_aut_row_is_not_hidden(self):
        data = dict(self.data)
        data[HANDOFF] = '\n'.join(l for l in data[HANDOFF].splitlines() if not l.startswith('| AUT-01.01 '))
        c = self.census(data)
        self.assertEqual(c['counts_by_population']['AUT_REQUIREMENT'],119)
        self.assertTrue(any(x.get('kind') == 'AUT_REQUIREMENT' for x in c['findings']))

    def test_duplicate_legacy_criteria_refused(self):
        data = dict(self.data)
        data[ACTIVITIES] = copy.deepcopy(data[ACTIVITIES])
        data[ACTIVITIES]['activities'].append(data[ACTIVITIES]['activities'][0])
        with self.assertRaisesRegex(ValueError,'DUPLICATE_OR_EMPTY_SOURCE_KEY'):
            self.census(data)
