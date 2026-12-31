"""Validate a pull request's published agent reviews against its current state, printing why its head has not passed
its review cycle, as review_cycle reads it, with the review passes used, or that it has.
"""
import argparse
import json
from pathlib import Path

from review_cycle import Reviews


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pr', required=True, help='fresh REST pull request JSON')
    parser.add_argument('--agent-reviews', required=True, help='the saved published reviews')
    parser.add_argument('--prerequisites', nargs='*', default=[],
                        help="fresh REST pull request JSON of each open review this one waits for")
    args = parser.parse_args()
    pull, *awaited = [json.loads(Path(path).read_text()) for path in (args.pr, *args.prerequisites)]
    read = Reviews.load(args.agent_reviews).cycle(pull, awaited)
    print(read.lacks() or 'current agent review: its last pass found nothing')
    return bool(read.problem)


if __name__ == '__main__':
    raise SystemExit(main())
