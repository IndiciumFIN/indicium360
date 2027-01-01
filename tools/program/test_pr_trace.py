import unittest
from tools.program.pr_trace import check, review, COHORT, RELATED, CRITERIA


class TraceTests(unittest.TestCase):
    def test_scope(self):
        header = '| h | b | 27 | 149 |'
        rows = [f'| {n:03d} | #{n+13} | info |' for n in COHORT]
        refs = ' '.join(f'#{n}' for n in RELATED)
        body = '\n'.join([header, refs] + rows)
        check(body, 13, 'b', 'h', 27, 149)
        for bad in (body.replace('h |', 'x |'), body.replace('149', '150'),
                    body.replace(refs, ''), body.replace(rows[0], ''),
                    body + '\n' + header):
            with self.assertRaises(ValueError):
                check(bad, 13, 'b', 'h', 27, 149)

    def test_evidence_is_not_approval(self):
        row = dict(id='example', tests=['t'], code=['t', 'p'],
                   criteria=[dict(id=k, closed=False, evidence=['candidate']) for k in CRITERIA])
        result = review(row, ['t'])
        self.assertEqual(result['changed_code'], ['t'])
        self.assertTrue(all(c['review']=='REVIEW_REFERENCE' and not c['closed'] for c in result['criteria']))
        row['criteria'].pop()
        with self.assertRaises(ValueError):
            review(row, [])
