"""Replace an existing issue's body from a file, unless the body changed after the change was read.

Usage:
  python3 patch-body.py --issue owner/repo#943 --read issue-943.json --body body.md

A body is written whole, so one derived from a copy another session has since replaced would revert that
session's write. --read is the issue record the change was derived from. The script fetches the issue's
current body and patches it with --body only when that body equals the one --read holds, line endings
aside. A write landing between that fetch and the patch is not seen.

Exit 0 prints the patched issue's number. Exit 1 prints `changed:` naming the issue and the record it no
longer matches, so the caller reads the issue again and derives the change from what it holds, or
`failed:` with the step and its error: a body file that is absent, a record that is unreadable, not
JSON, or of another issue, or the tracker's error. Neither writes anything. Exit 2 is a malformed
argument. The script calls `gh` itself, so it runs where `gh` reaches the tracker.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SUBJECT = re.compile(r'([\w.-]+/[\w.-]+)#(\d+)')


def subject(text: str) -> tuple[str, int]:
    match = SUBJECT.fullmatch(text)
    if not match:
        raise argparse.ArgumentTypeError(f'{text!r} is not owner/repo#number')
    return match[1], int(match[2])


def body_of(record: dict) -> str:
    """An issue record's body with line endings as the tracker's editor may rewrite them made alike."""
    return (record.get('body') or '').replace('\r\n', '\n')


def gh(step: str, *args: str) -> str:
    out = subprocess.run(['gh', 'api', *args], capture_output=True, text=True)
    if out.returncode:
        sys.exit(f'failed: {step}: {(out.stderr or out.stdout).strip()}')
    return out.stdout


def record(step: str, text: str, number: int) -> dict:
    """An issue record read as JSON, which must be the record of the issue at number."""
    try:
        found = json.loads(text)
    except json.JSONDecodeError as error:
        sys.exit(f'failed: {step}: not an issue record: {error}')
    if not isinstance(found, dict) or found.get('number') != number:
        sys.exit(f'failed: {step}: not the record of issue #{number}')
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n', 1)[0])
    parser.add_argument('--issue', type=subject, required=True, help='the issue, as owner/repo#number')
    parser.add_argument('--read', required=True, help='the issue record the change was derived from')
    parser.add_argument('--body', required=True, help='the complete body to write')
    args = parser.parse_args()
    (repo, number), path = args.issue, f'repos/{args.issue[0]}/issues/{args.issue[1]}'
    if not Path(args.body).is_file():
        sys.exit(f'failed: body: no file at {args.body}')
    try:
        held = Path(args.read).read_text()
    except (OSError, UnicodeDecodeError) as error:
        sys.exit(f'failed: read: {error}')
    read = body_of(record('read', held, number))
    current = body_of(record('fetch', gh('fetch', path), number))
    if current != read:
        print(f'changed: {repo}#{number} has changed since {args.read} was read; '
              'read it again and derive the change from what it holds')
        return 1
    print(gh('patch', '--method', 'PATCH', path, '-F', f'body=@{args.body}', '--jq', '.number').strip())
    return 0


if __name__ == '__main__':
    sys.exit(main())
