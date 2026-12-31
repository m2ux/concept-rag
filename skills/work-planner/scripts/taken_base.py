"""Whether a branch has only taken its base in since a commit, read in a checkout, for the review cycle.

A head that has only taken its base in is the earlier commit with nothing but merges of that base on it, each
one git makes itself: its files are exactly what git merges from its two parents, so it holds no resolved
conflict and no other change. A head, commit or base the checkout does not hold leaves it false.
"""
import os
import tempfile

from tooling import git


def only_took_base(project: str, since: str, head: str, base: str) -> bool:
    """Whether head is since, or since with merges of the base branch's remote head alone on it. The merges git
    makes to compare are written outside the repository, so a read-only checkout serves."""
    if since == head:
        return True
    if not project:
        return False
    listed = git(project, 'rev-list', '--first-parent', '--parents', '--end-of-options', f'{since}..{head}')
    merges = [line.split() for line in listed.stdout.splitlines()]
    # The merges run from head down to since, each holding its own SHA and those of its parents.
    if listed.returncode or not merges or merges[-1][1:2] != [since] or any(len(m) != 3 for m in merges):
        return False
    objects = git(project, 'rev-parse', '--path-format=absolute', '--git-path', 'objects').stdout.strip()
    with tempfile.TemporaryDirectory() as made:
        apart = {**os.environ, 'GIT_OBJECT_DIRECTORY': made, 'GIT_ALTERNATE_OBJECT_DIRECTORIES': objects}
        for merge, ours, theirs in merges:
            if git(project, 'merge-base', '--is-ancestor', theirs, f'refs/remotes/origin/{base}').returncode:
                return False
            clean = git(project, 'merge-tree', '--write-tree', ours, theirs, env=apart)
            if clean.returncode or clean.stdout.strip() != git(project, 'rev-parse', f'{merge}^{{tree}}').stdout.strip():
                return False
    return True
