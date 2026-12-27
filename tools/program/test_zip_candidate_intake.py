import unittest
from zip_candidate_intake import reconcile


class CandidateIntakeTests(unittest.TestCase):
    def setUp(self):
        self.commit = 'a'*40
        self.eid = 'EXEC-000001'
        self.source = {'version': 1, 'source_baseline': self.commit, 'source_spreadsheet': 'fixture.xlsx',
                       'packages': [{'name': 'sample.zip', 'source_sha256': 'b'*64, 'members': [
                           ['test.py', 'one', 10, 'CODE'],
                           ['tools/changed.py', 'two', 20, 'CODE'],
                           ['bad.py', 'bad', 20, 'SHA_ONLY_CRITERIA:7'],
                           ['inner.zip', 'zip', 12, 'NESTED_ARCHIVE', [['x.py','three',3,'CODE']]]]}],
                       'missing_packages': ['absent.zip'],
                       'links': [[self.eid, 'sample.zip', 'test.py; tools/changed.py','DECLARED','not proof'],
                                 [self.eid, 'sample.zip', 'missing.py','DECLARED','not proof']],
                       'fronts': [{'id':'M01-R01'},{'id':'M01-R02'}],
                       'activities': [{'origin':'EXEC','id':self.eid,'fronts':['M01-R01']},
                                      {'origin':'AUT','id':'AUT-01','fronts':['M01-R01']}]}
        self.census = {'source_commit': self.commit, 'records': [
            {'kind':'EXEC','origin_ref':[self.eid]},
            {'kind':'EXEC_CRITERION','origin_ref':[self.eid,'CHK-01'],'recorded_status':'PENDENTE'},
            {'kind':'AUT_REQUIREMENT','source':'policy','origin_ref':['AUT-01'],'recorded_status':'PENDENTE','candidate_exec_refs':[self.eid]}]}
        self.tree = {'new/test.py':'one','tools/changed.py':'old'}

    def run_case(self):
        return reconcile(self.source,self.tree,self.census,self.commit)

    def test_reuse_does_not_approve(self):
        s,p,a,e,f,o = self.run_case()
        self.assertEqual(s['member_occurrences'],5)
        self.assertEqual(s['rejected_sha_only_criteria'],7)
        self.assertEqual(s['matrix_links_identified'],1)
        self.assertEqual(s['fronts_without_activity'],['M01-R02'])
        self.assertEqual(s['dispositions']['ALREADY_PRESENT_BYTES'],1)
        self.assertEqual(s['dispositions']['HOLD_COMPARE_NO_OVERWRITE'],1)
        self.assertEqual(e[self.eid]['criteria'][0]['recorded_status'],'PENDENTE')
        self.assertFalse(e[self.eid]['formal_closure'])
        self.assertFalse(a[1]['new_exec_assigned'])
        self.assertEqual(o[0]['zip_packages'],['sample.zip'])

    def test_duplicate_package_rejected(self):
        self.source['packages'] *= 2
        with self.assertRaisesRegex(ValueError,'DUPLICATE_PACKAGE'):
            self.run_case()

    def test_wrong_snapshot_rejected(self):
        self.census['source_commit'] = 'different'
        with self.assertRaisesRegex(ValueError,'SOURCE_MISMATCH'):
            self.run_case()

    def test_source_sha256_must_match_bytes_when_present(self):
        self.source['packages'][0]['source_sha256'] = 'zz' + 'b' * 62
        with self.assertRaisesRegex(ValueError, 'INVALID_SOURCE_SHA256'):
            self.run_case()
        payload = b'zip-bytes'
        self.source['packages'][0]['source_sha256'] = 'b' * 64
        self.source['packages'][0]['bytes'] = payload
        with self.assertRaisesRegex(ValueError, 'SOURCE_SHA256_MISMATCH'):
            self.run_case()
        self.source['packages'][0]['source_sha256'] = __import__('hashlib').sha256(payload).hexdigest()
        summary, packages, *_ = self.run_case()
        self.assertTrue(packages[0]['source_sha256_bytes_verified'])
        self.assertFalse(summary['formal_closure'])

    def test_missing_links_never_count_as_identified(self):
        self.source['links'][0][2] = 'test.py; missing.py'
        s, *_ = self.run_case()
        self.assertEqual(s['matrix_links_identified'], 0)
