"""Validate a pull request's published agent review records against its current metadata, printing why its head has
not passed its review cycle, as review_records.cycle reads it, with the review pass it is due, or that it has.
"""
import argparse
import json
from pathlib import Path

from issue_records import pr_repo
from review_records import carried, cycle, load_records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pr', required=True, help='fresh REST pull request JSON')
    parser.add_argument('--agent-reviews', required=True, help='published review records as a JSON list')
    parser.add_argument('--prerequisites', nargs='*', default=[],
                        help="fresh REST pull request JSON of each open review this one waits for")
    parser.add_argument('--project', default='',
                        help='a checkout holding the current head and base, which shows a head that only took its base in')
    args = parser.parse_args()
    pull = json.loads(Path(args.pr).read_text())
    prerequisites = [json.loads(Path(path).read_text()) for path in args.prerequisites]
    read = cycle(pull, load_records(args.agent_reviews),
                 carried(pr_repo(pull), (pull.get('head') or {}).get('ref') or '', prerequisites), args.project)
    print('current agent review: its last pass found nothing' if not read.problem
          else read.problem if read.held else f'{read.problem}; review pass {read.due} is due')
    return bool(read.problem)


if __name__ == '__main__':
    raise SystemExit(main())
