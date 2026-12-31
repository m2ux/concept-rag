"""Published agent review records and the one rule that reads them: loading them, and cycle, which counts a pull
request's review passes and says whether its head has passed, for every script that reads them. A record on an
epic review whose base carries unmerged prerequisite bases also names each of those bases with its head.
open_finding reads whether a pull request's last record holds a finding, whichever head it read.
"""
import json
import re
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlparse

from body_text import links_to
from initiative_branch import integrates
from taken_base import only_took_base

# The most review passes that may find something: the pull request is held once the last of them has.
LIMIT = 5


def load_records(path):
    """Read a list of review records; absent evidence is an empty list."""
    if not path:
        return []
    records = json.loads(Path(path).read_text())
    if not isinstance(records, list):
        raise ValueError('agent reviews must be a JSON list')
    return records


def web_url(value):
    return isinstance(value, str) and urlparse(value).scheme == 'https' and bool(urlparse(value).netloc)


class Cycle(NamedTuple):
    """Where a pull request's review cycle stands."""

    # Why the pull request's head has not passed, or None when it has.
    problem: str | None
    # How many of its passes found something, of the LIMIT that may.
    used: int = 0
    # Whether the last pass the cycle allows found something, so no further pass is made.
    held: bool = False

    def lacks(self):
        """The problem as a run reports it, with the passes used while the cycle is open, or '' when there is none."""
        if not self.problem or self.held:
            return self.problem or ''
        return f'{self.problem}; {self.used} of {LIMIT} review passes used'


def records_of(pr, records):
    """The pull request's own review records, in published order."""
    return [r for r in records if isinstance(r, dict) and r.get('pull_request') == pr.get('html_url')]


def passes(pr, records):
    """The records of the pull request's review passes, in published order. A record naming no author of what
    it read is no pass. One that could not be read, which names no head, is."""
    return [r for r in records_of(pr, records) if authors(r) or not r.get('head')]


def authors(record):
    """Who the record says wrote what the pass read, or an empty list unless it names each."""
    named = record.get('authors')
    if not isinstance(named, list) or not all(isinstance(n, str) and n.strip() for n in named):
        return []
    return [name.strip().lower() for name in named]


def found_something(record):
    """Whether the pass found something. One that could not be read, or lists no findings, counts as having."""
    return not record.get('head') or record.get('findings') != []


def open_finding(pr, records):
    """What keeps a finding of the pull request's last review record open, whichever head and authors it names, so a
    push leaves it open until a later pass finds nothing; '' when none is. A pull request with no record holds none."""
    made = records_of(pr, records)
    if not made or not found_something(made[-1]):
        return ''
    if not made[-1].get('head'):
        return 'cannot be read'
    return 'has an open finding' + ('' if authors(made[-1]) else ' and names no authors, so a new review pass is due')


def cycle(pr, records, prerequisites=None, project=''):
    """Where the review cycle of the pull request stands, as Review Cycle in protocols/review-cycle.md states it
    for every pull request: its head has passed only once the last record is a complete, published pass that found
    nothing and is current. A record of a branch that integrates others' work is current while it names the head
    and the target it read. Any other pull request is reviewed for its change alone: its record names the head and
    the base branch, and holds while that branch moves on or, read in the project checkout, is only taken in. Its
    prerequisites field names exactly the unmerged prerequisite bases given with their current heads."""
    made = passes(pr, records)
    finding = [r for r in made if found_something(r)]
    if len(finding) >= LIMIT:
        listed = finding[LIMIT - 1].get('findings')
        named = '; '.join(str(f.get('description') if isinstance(f, dict) else f) for f in listed or [])
        return Cycle(f'held: review pass {LIMIT} found something and none follows it: '
                     f'{named or "its record cannot be read"}', LIMIT, True)
    return Cycle(_problem(pr, records, prerequisites or {}, project), len(finding))


def check(pr, records, prerequisites=None, project=''):
    """Why the pull request's head has not passed its review cycle, or None when it has."""
    return cycle(pr, records, prerequisites, project).problem


def _problem(pr, records, prerequisites, project):
    """Why the last record leaves the head unpassed, or None when it is a clean pass of it."""
    if not web_url(pr.get('html_url')) or not all(isinstance(pr.get(k), dict) for k in ('head', 'base')):
        return 'full REST pull request metadata required'
    matching = records_of(pr, records)
    if not matching:
        return 'missing agent review'
    record = matching[-1]
    if not record.get('head'):
        return 'agent review record cannot be read'
    head, base = pr['head'].get('sha'), pr['base'].get('sha')
    if not all(isinstance(s, str) and re.fullmatch(r'[0-9a-f]{40}', s) for s in (head, base)):
        return 'missing current integration head or target SHA'
    base_ref = pr['base'].get('ref')
    if not isinstance(base_ref, str) or not base_ref.strip():
        return 'missing current integration target branch'
    whole = integrates(pr['head'].get('ref') or '')
    if record.get('base' if whole else 'base_ref') != (base if whole else base_ref) or (
            record['head'] != head and (whole or not only_took_base(project, record['head'], head, base_ref))):
        return 'stale agent review: integration head or target changed'
    if (record.get('prerequisites') or {}) != prerequisites:
        named = ', '.join(f'{ref} {sha}' for ref, sha in sorted(prerequisites.items())) or 'none'
        return f'stale agent review: its unmerged prerequisite bases are {named}'
    for name in ('reviewer', 'reviewed_at', 'scope', 'criteria', 'validation'):
        if not isinstance(record.get(name), str) or not record[name].strip():
            return f'incomplete agent review: {name}'
    if not authors(record):
        return 'incomplete agent review: authors'
    if record['reviewer'].strip().lower() in authors(record):
        return f"invalid agent review: its reviewer {record['reviewer'].strip()} wrote what it read"
    url = record.get('url')
    if not web_url(url) or not links_to(pr.get('body'), url):
        return 'agent review record is not linked from the pull request'
    findings = record.get('findings')
    if not isinstance(findings, list):
        return 'incomplete agent review: findings'
    for finding in findings:
        if (not isinstance(finding, dict) or not str(finding.get('description') or '').strip()
                or finding.get('severity') not in ('blocking', 'nonblocking')):
            return 'invalid agent review finding'
    return 'unresolved agent review finding' if findings else None
