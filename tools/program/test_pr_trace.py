import io
import json
import unittest
from unittest.mock import patch
from tools.program.pr_trace import check, live_pr_body, review, COHORT, RELATED, CRITERIA


class TraceTests(unittest.TestCase):
    def test_trace_reads_current_description_for_same_pr_revision(self):
        event_pr = {'base': {'sha': 'a' * 40}, 'head': {'sha': 'b' * 40},
                    'body': 'stale event body'}
        current_pr = {'base': {'sha': 'a' * 40}, 'head': {'sha': 'b' * 40},
                      'body': 'updated live body'}
        response = io.BytesIO(json.dumps(current_pr).encode())
        env = {'GITHUB_REPOSITORY': 'IndiciumFIN/indicium360',
               'GITHUB_API_URL': 'https://api.github.com', 'GH_TOKEN': 'token'}
        with patch('tools.program.pr_trace.urlopen', return_value=response) as request:
            self.assertEqual(live_pr_body(13, event_pr, env), 'updated live body')
        self.assertIn('/repos/IndiciumFIN/indicium360/pulls/13', request.call_args.args[0].full_url)
        self.assertEqual(request.call_args.args[0].get_header('Authorization'), 'Bearer token')
        self.assertEqual(request.call_args.kwargs['timeout'], 15)

    def test_trace_rejects_pr_revision_newer_than_event(self):
        event_pr = {'base': {'sha': 'a' * 40}, 'head': {'sha': 'b' * 40}}
        current_pr = {'base': {'sha': 'a' * 40}, 'head': {'sha': 'c' * 40},
                      'body': 'updated live body'}
        response = io.BytesIO(json.dumps(current_pr).encode())
        env = {'GITHUB_REPOSITORY': 'IndiciumFIN/indicium360', 'GH_TOKEN': 'token'}
        with patch('tools.program.pr_trace.urlopen', return_value=response):
            with self.assertRaisesRegex(ValueError, 'PR_EVENT_STALE:head'):
                live_pr_body(13, event_pr, env)

    def test_trace_requires_api_credentials(self):
        with self.assertRaisesRegex(RuntimeError, 'PR_TRACE_API_CREDENTIALS_REQUIRED'):
            live_pr_body(13, {'base': {'sha': 'a'}, 'head': {'sha': 'b'}},
                         {'GITHUB_REPOSITORY': 'IndiciumFIN/indicium360'})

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
