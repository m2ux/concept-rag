"""Validate published agent review evidence against a current integration pull request, printing the
problem review_records.check finds, or that the current record holds no unresolved finding.
"""
import argparse
import json
from pathlib import Path

from issue_records import pr_repo
from review_records import carried, check, load_records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pr', required=True, help='fresh REST pull request JSON')
    parser.add_argument('--agent-reviews', required=True, help='published review records as a JSON list')
    parser.add_argument('--prerequisites', nargs='*', default=[],
                        help="fresh REST pull request JSON of each open review whose base this one's base carries")
    args = parser.parse_args()
    pull = json.loads(Path(args.pr).read_text())
    prerequisites = [json.loads(Path(path).read_text()) for path in args.prerequisites]
    problem = check(pull, load_records(args.agent_reviews),
                    carried(pr_repo(pull), (pull.get('head') or {}).get('ref') or '', prerequisites))
    print(problem or 'current agent review: no unresolved findings')
    return bool(problem)


if __name__ == '__main__':
    raise SystemExit(main())
