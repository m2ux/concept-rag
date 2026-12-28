"""Write the issue-link snapshot for a pull-request collection, read from the pull-request end.

Usage:
  python3 links-by-pull-request.py --prs prs.json --out links.json

prs.json holds pull requests as JSON lines, as the REST API returns them and sync.py reads them, from
any number of repositories. The snapshot written to --out is what every script's --links reads: an
array of {repo, number, closingIssuesReferences: [{repo, number}], checks: {head, state}}, one entry for
each pull request in the collection, its linked issues or an empty array, and its last commit with the
state GitHub rolls that commit's checks up to, null where it has none. A collection holding no pull request gives an
empty array.

Each batch of pull requests costs one `gh api graphql` call, so the script runs where `gh` reaches
the tracker. A relation the tracker could not read is named, no snapshot is written, and the run
exits 1.
"""
import argparse
import json
import sys
from pathlib import Path

from development import PULL_REQUEST, read, report
from issue_records import pr_repo, records


def checks(node: dict) -> dict:
    """The pull request's last commit and the state its checks roll up to, or {} when the tracker names no commit."""
    last = [c['commit'] for c in (node.get('commits') or {}).get('nodes') or [] if c and c.get('commit')]
    return {'head': last[-1]['oid'], 'state': (last[-1].get('statusCheckRollup') or {}).get('state')} if last else {}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--prs', required=True, help='the pull requests, as JSON lines')
    parser.add_argument('--out', required=True, help='the issue-link snapshot to write')
    args = parser.parse_args()

    keys = list(dict.fromkeys((pr_repo(p), p['number']) for p in records(args.prs)))
    if any(not repo for repo, _ in keys):
        sys.exit('a pull request names no repository in its html_url')
    subjects: dict = {}
    held, unreadable = read(PULL_REQUEST, keys, subjects=subjects)
    if unreadable:
        return report(unreadable, 'pull request')
    snapshot = [{'repo': repo, 'number': number,
                 'closingIssuesReferences': [{'repo': i['repository']['nameWithOwner'], 'number': i['number']}
                                             for i in held[repo, number]],
                 'checks': checks(subjects[repo, number])}
                for repo, number in keys]
    Path(args.out).write_text(json.dumps(snapshot, indent=2) + '\n')
    print(f'{len(snapshot)} pull request(s), {sum(len(e["closingIssuesReferences"]) for e in snapshot)} link(s)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
