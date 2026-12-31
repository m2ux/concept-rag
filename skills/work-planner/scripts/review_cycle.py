"""The review cycle of a pull request, as Review Cycle in protocols/review-cycle.md and Agent Review in
artifacts/agent-review.md state it: the one module that reads the published records of agent reviews.

A script given published reviews holds them as Reviews, which load reads from the one file they are saved in, and
asks of a pull request alone: cycle says whether its head has passed and why not, passed whether it has, and
open_finding whether its last record holds a finding, whichever head it read. What a record holds, how many passes
there are and what keeps one current are stated nowhere else.
"""
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlparse

from body_text import links_to
from initiative_branch import carried, integrates
from issue_records import pr_repo
from tooling import git

# The one form that names a pull request, its owner and repository in any case.
PULL = re.compile(r'https://github\.com/[^/\s]+/[^/\s]+/pull/[1-9]\d*')
# The most review passes that may find something: the pull request is held once the last of them has.
LIMIT = 5


class Cycle(NamedTuple):
    """Where a pull request's review cycle stands."""

    # Why the pull request's head has not passed, or None when it has.
    problem: str | None
    # How many of its passes found something, of the LIMIT that may.
    used: int = 0
    # Whether the last pass the cycle allows found something, so no further pass is made.
    held: bool = False

    def lacks(self) -> str:
        """The problem as a run reports it, with the passes used while the cycle is open, or '' when there is none."""
        if not self.problem or self.held:
            return self.problem or ''
        return f'{self.problem}; {self.used} of {LIMIT} review passes used'


class Reviews:
    """The published reviews a run is given, none unless it is given any."""

    def __init__(self, records: list | tuple = (), project: str = ''):
        """records is each pull request's review records in published order, and project the checkout holding
        their heads and bases. A record that names no pull request raises ValueError, since no pull request it may
        speak against could then be held."""
        for number, record in enumerate(records, 1):
            if not isinstance(record, dict) or not _pull(record.get('pull_request')):
                raise ValueError(f'record {number} names no pull request by its full URL: {json.dumps(record)[:120]}')
        self._records = records
        self._project = project

    @classmethod
    def load(cls, path: str | None) -> 'Reviews':
        """The reviews saved at path, as Published Reviews in artifacts/agent-review.md states the file, or none
        where no path is given. A file not of that form ends the run with one line saying why."""
        if not path:
            return cls()
        try:
            saved = json.loads(Path(path).read_text(), object_pairs_hook=_named_once)
            if (not isinstance(saved, dict) or not isinstance(saved.get('records'), list)
                    or not isinstance(saved.get('project'), str) or not saved['project']):
                raise ValueError('they are a JSON object of project, a checkout, and records, a list')
            return cls(saved['records'], saved['project'])
        except (OSError, ValueError) as fault:
            raise SystemExit(f'{path}: published reviews cannot be read: {fault}') from None

    def passed(self, pull: dict) -> bool:
        """Whether the pull request's head has passed its review."""
        return self.cycle(pull).problem is None

    def open_finding(self, pull: dict) -> str:
        """What keeps a finding of the pull request's last record open, whichever head and authors it names, so a
        push leaves it open until a later pass finds nothing; '' when none is. A pull request with no record holds
        none."""
        if self._records and not _pull(pull.get('html_url')):
            return 'cannot be matched to a pull request without its full URL'
        made = self._of(pull)
        if not made:
            return ''
        if early := _out_of_order(made):
            return f'has records out of order: {early}'
        if not _found_something(made[-1]):
            return ''
        if not _head(made[-1]):
            return 'cannot be read'
        return 'has an open finding' + ('' if _authors(made[-1]) else ' and names no authors, so a new review pass is due')

    def cycle(self, pull: dict, awaited: list | tuple = ()) -> Cycle:
        """Where the review cycle of the pull request stands: its head has passed only once the last record is a
        complete, published pass that found nothing and is current. A record of a branch that gathers others' work
        is current while it names the head and the target it read. Any other pull request is reviewed for its change
        alone: its record names the head and the base branch, and holds while that branch moves on or is only taken
        in. awaited is the open reviews this one waits for: a record names exactly the bases of theirs its own head
        carries, each with its current head."""
        finding = [record for record in self._passes(pull) if _found_something(record)]
        if len(finding) >= LIMIT:
            listed = finding[LIMIT - 1].get('findings')
            named = '; '.join(str(f.get('description') if isinstance(f, dict) else f) for f in listed or [])
            return Cycle(f'held: review pass {LIMIT} found something and none follows it: '
                         f'{named or "its record cannot be read"}', LIMIT, True)
        return Cycle(self._problem(pull, awaited), len(finding))

    def _of(self, pull: dict) -> list[dict]:
        """The pull request's own records, in published order."""
        named = _pull(pull.get('html_url'))
        return [r for r in self._records if _pull(r['pull_request']) == named]

    def _passes(self, pull: dict) -> list[dict]:
        """The records of the pull request's review passes, in published order. A record naming no author of what
        it read is no pass. One that could not be read, which names no head, is."""
        return [r for r in self._of(pull) if _authors(r) or not _head(r)]

    def _problem(self, pull: dict, awaited: list | tuple) -> str | None:
        """Why the last record leaves the head unpassed, or None when it is a clean pass of it."""
        if not _pull(pull.get('html_url')) or not all(isinstance(pull.get(k), dict) for k in ('head', 'base')):
            return 'full REST pull request metadata required'
        made = self._of(pull)
        if not made:
            return 'missing agent review'
        record = made[-1]
        if early := _out_of_order(made):
            return f'agent review records out of order: {early}'
        if not _head(record):
            return 'the last agent review record cannot be read: it names no head'
        head, base = pull['head'].get('sha'), pull['base'].get('sha')
        if not all(isinstance(s, str) and re.fullmatch(r'[0-9a-f]{40}', s) for s in (head, base)):
            return 'missing current integration head or target SHA'
        base_ref = pull['base'].get('ref')
        if not isinstance(base_ref, str) or not base_ref.strip():
            return 'missing current integration target branch'
        branch = pull['head'].get('ref') or ''
        if integrates(branch):
            current = (record['head'], record.get('base')) == (head, base)
        else:
            current = record.get('base_ref') == base_ref and only_took_base(self._project, record['head'], head, base_ref)
        if not current:
            return 'stale agent review: integration head or target changed'
        bases = carried(pr_repo(pull), branch, awaited)
        if (record.get('prerequisites') or {}) != bases:
            named = ', '.join(f'{ref} {sha}' for ref, sha in sorted(bases.items())) or 'none'
            return f'stale agent review: its unmerged prerequisite bases are {named}'
        for name in ('base', 'reviewer', 'reviewed_at', 'scope', 'criteria', 'validation'):
            if not isinstance(record.get(name), str) or not record[name].strip():
                return f'incomplete agent review: {name}'
        if not _made_at(record):
            return 'incomplete agent review: reviewed_at is no ISO time'
        if not _authors(record):
            return 'incomplete agent review: authors'
        if record['reviewer'].strip().lower() in _authors(record):
            return f"invalid agent review: its reviewer {record['reviewer'].strip()} wrote what it read"
        url = record.get('url')
        if not _web_url(url) or not links_to(pull.get('body'), url):
            return 'agent review record is not linked from the pull request'
        findings = record.get('findings')
        if not isinstance(findings, list):
            return 'incomplete agent review: findings'
        for finding in findings:
            if (not isinstance(finding, dict) or not str(finding.get('description') or '').strip()
                    or finding.get('severity') not in ('blocking', 'nonblocking')):
                return 'invalid agent review finding'
        return 'unresolved agent review finding' if findings else None


def _pull(value) -> str | None:
    """The pull request a full URL names, or None for a value that is none."""
    return value.lower() if isinstance(value, str) and PULL.fullmatch(value) else None


def _named_once(pairs: list[tuple]) -> dict:
    """A JSON object, refused where it names a field twice, since reading one would drop the other."""
    found = dict(pairs)
    if len(found) < len(pairs):
        names = [name for name, _ in pairs]
        raise ValueError(f'one object names {next(n for n in names if names.count(n) > 1)} twice')
    return found


def _head(record: dict) -> str:
    """The head the record names, or '' where it names none, which makes it one that could not be read."""
    head = record.get('head')
    return head if isinstance(head, str) else ''


def _made_at(record: dict) -> tuple[datetime, bool] | None:
    """When the pass was made and whether its time of day is given, or None where the record gives no ISO time."""
    said = record.get('reviewed_at')
    try:
        at = datetime.fromisoformat(said.strip().replace('Z', '+00:00'))
    except (AttributeError, ValueError):
        return None
    return at if at.tzinfo else at.replace(tzinfo=timezone.utc), len(said.strip()) > len('2026-12-31')


def _out_of_order(made: list[dict]) -> str:
    """Why the last record listed is not the last one made, or '' when none before it was made after it. Two are
    compared by date where either gives no time of day."""
    last = _made_at(made[-1])
    for record in made[:-1]:
        at = _made_at(record)
        if at and last and (at[0] > last[0] if at[1] and last[1] else at[0].date() > last[0].date()):
            return f"the last is of {made[-1]['reviewed_at']} and one before it of {record['reviewed_at']}"
    return ''


def _web_url(value) -> bool:
    return isinstance(value, str) and urlparse(value).scheme == 'https' and bool(urlparse(value).netloc)


def _authors(record: dict) -> list[str]:
    """Who the record says wrote what the pass read, or an empty list unless it names each."""
    named = record.get('authors')
    if not isinstance(named, list) or not all(isinstance(n, str) and n.strip() for n in named):
        return []
    return [name.strip().lower() for name in named]


def _found_something(record: dict) -> bool:
    """Whether the pass found something. One that could not be read, or lists no findings, counts as having."""
    return not _head(record) or record.get('findings') != []


def only_took_base(project: str, since: str, head: str, base: str) -> bool:
    """Whether head is since, or since with nothing but merges of the base branch on it, each one git makes itself:
    its files are exactly what git merges from its two parents, so it holds no resolved conflict and no other
    change. A head, commit or base the project checkout does not hold leaves it false. The merges git makes to
    compare are written outside the repository, so a read-only checkout serves."""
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
