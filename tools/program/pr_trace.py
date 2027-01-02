"""Trace PR scope against git and the delivery matrix without issuing approvals."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import Request, urlopen

from tools.efx.delivery_matrix import CRITERIA, REGISTER, REQUIRED, render

# Historical review cohort in PR 13. The dossier census is broader.
COHORT = [50,51,52,53,59,60,63,67,69,73,75,78,80,81,82,83,89,90,91,92,93,94,96,97]
RELATED = (1, 3, 4, 7, 9, 10, 11, 84, 111, 112, 113)


def git(*args):
    return subprocess.check_output(['git', *args]).decode('utf-8', 'surrogateescape')


def snapshot(base, head):
    for ref in (base, head):
        if not re.fullmatch('[0-9a-f]{40}', ref):
            raise ValueError('INVALID_GIT_SHA')
    commits = git('rev-list', '--reverse', base + '..' + head).splitlines()
    names = git('diff', '--name-only', '-M', '-z', base + '...' + head).split('\0')
    return commits, sorted(filter(None, names))


def check(body, number, base, head, count, files):
    line = f'| {head} | {base} | {count} | {files} |'
    if body.splitlines().count(line) != 1:
        raise ValueError('STALE_PR_DESCRIPTION expected ' + line)
    if number == 13:
        for n in COHORT:
            if not any(s.startswith(f'| {n:03d} | #{n+13} |') for s in body.splitlines()):
                raise ValueError(f'INCOMPLETE_PR_COHORT {n}')
        refs = set(map(int, re.findall(r'#([0-9]+)\b', body)))
        if set(RELATED) - refs:
            raise ValueError('MISSING_PR_RELATIONS')


def live_pr_body(number, event_pr, env):
    repository = env.get('GITHUB_REPOSITORY')
    token = env.get('GH_TOKEN')
    if not repository or not token:
        raise RuntimeError('PR_TRACE_API_CREDENTIALS_REQUIRED')
    api_url = env.get('GITHUB_API_URL', 'https://api.github.com').rstrip('/')
    headers = {
        'Accept': 'application/vnd.github+json',
        'Authorization': f'Bearer {token}',
        'X-GitHub-Api-Version': '2022-11-28',
    }
    request = Request(
        f'{api_url}/repos/{repository}/pulls/{number}',
        headers=headers,
    )
    with urlopen(request, timeout=15) as response:
        current_pr = json.loads(response.read())
    for ref in ('base', 'head'):
        if current_pr[ref]['sha'] != event_pr[ref]['sha']:
            raise ValueError('PR_EVENT_STALE:' + ref)
    return current_pr.get('body') or ''


def review(row, paths):
    if sorted(c['id'] for c in row['criteria']) != sorted(CRITERIA):
        raise ValueError('INCOMPLETE_CRITERIA ' + row['id'])
    # Keep formal status, reservations and potential sources separate.
    return dict(row, changed_code=sorted(set(paths).intersection(row['code'])),
                changed_tests=sorted(set(paths).intersection(row['tests'])),
                criteria=[dict(c, required=REQUIRED[c['id']],
                               review='CLOSED' if c['closed'] else
                               'REVIEW_REFERENCE' if c['evidence'] else 'NEEDS_EVIDENCE')
                          for c in row['criteria']])


def main(output):
    if os.environ.get('GITHUB_EVENT_NAME') != 'pull_request':
        return
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_bytes())
    pr = event['pull_request']
    number = event['number']
    base, head = pr['base']['sha'], pr['head']['sha']
    commits, paths = snapshot(base, head)
    body = pr.get('body') or ''
    if number == 13 or '<!-- efx-trace:v1 -->' in body:
        body = live_pr_body(number, pr, os.environ)
        check(body, number, base, head, len(commits), len(paths))
    raw = Path(REGISTER).read_text(encoding='utf-8')
    if render(Path.cwd()) != raw:
        raise ValueError('STALE_DELIVERY_MATRIX')
    rows = [review(r, paths) for r in json.loads(raw)['executions']]
    cohort = [r for r in rows if int(r['id'].split('-')[-1]) in COHORT]
    if number == 13 and len({r['id'] for r in cohort}) != len(COHORT):
        raise ValueError('MISSING_EXEC')
    refs = {p: [] for p in paths}
    for row in rows:
        for path in set(row['changed_code'] + [s['workflow'] for s in row['ci_steps']]
                        + ['audit/executions/' + row['id'] + '.json']):
            if path in refs:
                refs[path].append(row['id'])
    report = dict(pr=number, head=head, base=base, checkout=os.environ['GITHUB_SHA'],
                  run=os.environ['GITHUB_RUN_ID'], attempt=os.environ['GITHUB_RUN_ATTEMPT'],
                  commits=commits, path_candidates=refs,
                  unidentified=[p for p in refs if not refs[p]],
                  executions=rows, formal_closure=False, canonical_write=False)
    if number == 13:
        report['original_scope'] = [r['id'] for r in cohort]
        report['dossier_pr'] = {r['id']: int(r['id'].split('-')[-1])+13 for r in rows
                                if 1 <= int(r['id'].split('-')[-1]) <= 97}
    Path(output).write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    message = (f"PR #{number} | {len(commits)} commits | {len(paths)} paths | "
               f"{len(report['unidentified'])} without direct candidate | "
               f"{len(rows)} executions | {sum(len(r['criteria']) for r in rows)} criteria")
    print(message)
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as out:
        out.write('### PR trace\n\n' + message + '\n\nCandidate references only. See program-metrics/pr-trace.json.\n')


if __name__ == '__main__':
    main(sys.argv[1])
