"""The declarations a project makes to this skill on its tooling branch, read at one revision.

Usage:
  python3 tooling.py auto-close --project <checkout>

Every declaration lives under config/ on the tooling branch, read at its remote head, TOOLING_BRANCH, in
the repository a checkout locates, whatever branch a run evaluates, as Tooling Branch in
artifacts/delivery-branches.md states: config/branches, the long-lived branch names,
config/required-criteria.json, the criteria a project requires of its epics, and config/auto-close, the
word disabled once the user has confirmed that the repository does not close an issue when its linked pull
requests merge. This module is the one home of those reads, of the checkout's origin repository, of git
invocation and of the planning-records branch's name, for every script that needs them.

auto-close prints disabled and exits 0 where the project declares it. It exits 1 with unconfirmed: where
nothing is declared, and with fault: where the declaration holds anything else or cannot be read. Each names
the declaration's source on standard error.
"""
import argparse
import json
import re
import subprocess
import sys
from typing import NamedTuple

# The tooling branch's remote head, where config/ holds every project's declarations: its long-lived
# branches, the criteria it requires of its epics and its auto-close setting.
TOOLING_BRANCH = 'origin/workspace'
# The planning-records branch: direct pushes and no epic base, as Planning-Records Branch in
# artifacts/delivery-branches.md states.
RECORDS_BRANCH = 'engineering'
DECLARATION = 'config/required-criteria.json'
AUTO_CLOSE, DISABLED = 'config/auto-close', 'disabled'
DECLARED_FIELDS = ('branch', 'paths', 'criterion', 'phrase', 'row')


class Required(NamedTuple):
    """The criteria a project requires of its epics and the source they were read from.

    unevaluable names the fault when the declaration cannot be read, and then criteria is empty."""
    criteria: tuple[dict, ...]
    source: str
    unevaluable: str = ''


def filled(value, field: str) -> bool:
    """A declared field holds a non-empty string, and paths a non-empty list of them."""
    if field == 'paths':
        return isinstance(value, list) and bool(value) and all(filled(v, 'path') for v in value)
    return isinstance(value, str) and bool(value.strip())


def required_criteria(project: str) -> Required:
    """The required criteria config/required-criteria.json declares at the commit TOOLING_BRANCH resolves to.

    The checkout locates the repository and nothing more: its working files, and which of the
    repository's worktrees it is, do not choose the criteria. The source names the declaration path,
    the resolved commit and the repository's shared git directory, which every worktree of it
    resolves to. A missing or empty declaration at that commit, or an empty array, requires no
    criterion. A tooling branch that resolves to no commit, unreadable JSON, a value other than an
    array, or an entry lacking a field leaves the criteria unevaluable."""
    resolved = git(project, 'rev-parse', '--verify', '--quiet', '--end-of-options', f'{TOOLING_BRANCH}^{{commit}}')
    if resolved.returncode != 0:
        source = f'{DECLARATION} at {TOOLING_BRANCH} in {project}'
        return Required((), source, f'{TOOLING_BRANCH} resolves to no commit in {project}')
    commit = resolved.stdout.strip()
    repository = git(project, 'rev-parse', '--path-format=absolute', '--git-common-dir').stdout.strip()
    source = f'{DECLARATION} at {commit} in {repository}'
    stated = git(project, 'cat-file', 'blob', f'{commit}:{DECLARATION}')
    if stated.returncode != 0 or not stated.stdout.strip():
        return Required((), source)
    try:
        entries = json.loads(stated.stdout)
    except json.JSONDecodeError:
        return Required((), source, f'{source} is not JSON')
    if not isinstance(entries, list):
        return Required((), source, f'{source} is not an array')
    for entry in entries:
        missing = [f for f in DECLARED_FIELDS if not isinstance(entry, dict) or not filled(entry.get(f), f)]
        if missing:
            return Required((), source, f'an entry in {source} lacks {", ".join(missing)}')
    return Required(tuple(entries), source)


class Branches(NamedTuple):
    """The long-lived branch names one config/branches statement declares, and its source.

    problem is empty when the statement is readable and names a branch; otherwise it says why the
    names are unevaluable, and names is empty."""
    names: tuple[str, ...]
    source: str
    problem: str = ''


def git(project: str, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """Git run in the checkout, in this process's environment unless env gives another."""
    return subprocess.run(['git', '-C', project, *args], capture_output=True, text=True, env=env)


def origin_repository(project: str) -> str:
    """The owner/name the checkout's origin remote URL ends in, whatever its form: scp-like with any
    host alias, ssh:// or https. '' when the checkout has no origin."""
    url = git(project, 'remote', 'get-url', 'origin').stdout.strip().rstrip('/')
    found = re.search(r'([^/:\s]+)/([^/:\s]+?)(?:\.git)?$', url)
    return f'{found[1]}/{found[2]}' if found else ''


class Stated(NamedTuple):
    """The text of one declaration file and its source. problem says why there is no text, and absent whether
    that is because the repository declares nothing: it lacks the file or the tooling branch."""
    source: str
    text: str = ''
    problem: str = ''
    absent: bool = False


def stated(project: str, path: str) -> Stated:
    """The declaration file path holds at the commit TOOLING_BRANCH resolves to.

    The checkout locates the repository and nothing more: its working files, and which of the
    repository's worktrees it is, do not choose the text. The source names the configuration path,
    the resolved commit and the repository's shared git directory, which every worktree of it
    resolves to; for a tooling branch that resolves to no commit it names the branch."""
    common = git(project, 'rev-parse', '--path-format=absolute', '--git-common-dir')
    repository = common.stdout.strip() if common.returncode == 0 else project
    resolved = git(project, 'rev-parse', '--verify', '--quiet', '--end-of-options', f'{TOOLING_BRANCH}^{{commit}}')
    if resolved.returncode != 0:
        return Stated(f'{path} at {TOOLING_BRANCH} in {repository}',
                      problem='is unreadable: the tooling branch resolves to no commit', absent=common.returncode == 0)
    commit = resolved.stdout.strip()
    source = f'{path} at {commit} in {repository}'
    kind = git(project, 'cat-file', '-t', f'{commit}:{path}')
    if kind.returncode != 0:
        return Stated(source, problem='is absent', absent=True)
    if kind.stdout.strip() != 'blob':
        return Stated(source, problem=f'is unreadable: a {kind.stdout.strip()}, not a file')
    blob = subprocess.run(['git', '-C', project, 'cat-file', 'blob', f'{commit}:{path}'], capture_output=True)
    if blob.returncode != 0:
        return Stated(source, problem='is unreadable')
    try:
        return Stated(source, blob.stdout.decode('utf-8'))
    except UnicodeDecodeError:
        return Stated(source, problem='is unreadable: not UTF-8 text')


def read_branches(project: str) -> Branches:
    """The long-lived branches config/branches states, as stated reads it. An absent, empty or unreadable
    statement, and a tooling branch resolving to no commit, leave the names unevaluable."""
    found = stated(project, 'config/branches')
    names = tuple(sorted({line.strip() for line in found.text.splitlines() if line.strip()}))
    return Branches(names, found.source, found.problem or ('' if names else 'names no branch'))


def long_lived_names(project: str) -> Branches:
    """The long-lived branches the tooling branch declares, exiting on unevaluable names.

    The exit message is prefixed unevaluable: and names the source and why."""
    branches = read_branches(project)
    if branches.problem:
        sys.exit(f'unevaluable: {branches.source} {branches.problem}')
    return branches


def undeclared(branch: str, names: tuple[str, ...]) -> str:
    """Why branch is no long-lived branch of names, the ones config/branches declares, or '' when it is one."""
    return '' if branch in names else f'{branch} is no long-lived branch config/branches declares'


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('declaration', choices=['auto-close'])
    parser.add_argument('--project', required=True, help='any checkout of the repository')
    found = stated(parser.parse_args().project, AUTO_CLOSE)
    if found.text.strip() == DISABLED:
        print(DISABLED)
        print(f'source: {found.source}', file=sys.stderr)
        return 0
    print(f"{'unconfirmed' if found.absent else 'fault'}: {found.source} "
          f"{found.problem or f'holds something other than {DISABLED}'}", file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
