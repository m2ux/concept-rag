"""Published agent review records and the one rule that reads them: loading them, cycle, which counts a pull
request's review passes and says whether its head has passed, and epic_check, which asks it of an epic's
integration pull requests, for every script that reads them. What keeps a record current is the kind's to
state, as kinds.review_of gives it. A record on an epic review whose base carries unmerged prerequisite
bases, as carried reads them, also names each of those bases with its head. open_finding reads whether a pull
request's last record holds a finding, whichever head it read. epic_reviews finds an epic's review pull
requests by their heads, and unlinked_reviews and unreviewed_bases what they leave unlinked and uncovered.
"""
import json
import re
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlparse

from initiative_branch import epic_base, merge_target
from issue_records import links_issue, pr_repo
from title_tags import is_epic, tags
from kinds import Tips, review_of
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


def rendered_markdown_lines(body):
    """The body outside comments and code blocks, with empty lines at block boundaries."""
    fence = None
    body = re.sub(r'<!--.*?-->', '', body or '', flags=re.S)
    for line in body.splitlines():
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            yield ''
        elif marker:
            fence = marker[1]
            yield ''
        elif line.startswith(('    ', '\t')):
            yield ''
        else:
            yield line


def linked_record(body, url):
    """Find a rendered Markdown link outside fenced and inline code examples."""
    for line in rendered_markdown_lines(body):
        line = re.sub(r'(`+).*?\1', '', line)
        if re.search(r'(?<!!)\[[^]\n]+\]\(' + re.escape(url) + r'\)', line):
            return True
    return False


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
    """Whether the pull request's last review record holds a finding, whichever head and authors it names, so a push
    leaves the finding open until a later pass finds nothing. A pull request with no record holds none."""
    made = records_of(pr, records)
    return bool(made) and found_something(made[-1])


def cycle(pr, records, prerequisites=None, project=''):
    """Where the review cycle of the pull request stands, as Review Cycle in protocols/review-cycle.md states it
    for every pull request: its head has passed only once the last record is a complete, published pass that found
    nothing and is current. A record is current as kinds.review_of states, following the base in the project
    checkout, and while its prerequisites field names exactly the unmerged prerequisite bases given with their
    current heads."""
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
    rule = review_of(pr, Tips(head, base, base_ref))
    changed = [name for name, value in rule.current.items() if record.get(name) != value]
    if changed and not (changed == ['head'] and rule.follows_base
                        and only_took_base(project, record['head'], head, base_ref)):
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
    if not web_url(url) or not linked_record(pr.get('body'), url):
        return 'agent review record is not linked from the pull request'
    findings = record.get('findings')
    if not isinstance(findings, list):
        return 'incomplete agent review: findings'
    for finding in findings:
        if (not isinstance(finding, dict) or not str(finding.get('description') or '').strip()
                or finding.get('severity') not in ('blocking', 'nonblocking')):
            return 'invalid agent review finding'
    if findings:
        return 'unresolved agent review finding'
    before = matching[-2] if len(matching) > 1 else {}
    if before.get('head') == record['head'] and found_something(before) and not str(record.get('settled') or '').strip():
        return ('unresolved agent review finding: the last pass read the head it was found at, and its record does not '
                'state what settles it')
    return None


def integration(pr, initiative, epic, declared):
    """Whether the pull request merges an epic base of Ixx:Eyy, i{xx}/e{yy}/<branch>, into its merge target,
    as initiative_branch.merge_target gives it from the initiative's declared branches, declared."""
    head, base = (pr.get('head') or {}).get('ref', ''), (pr.get('base') or {}).get('ref', '')
    return bool(epic_base(head, initiative, epic)) and base == merge_target(head, declared)


def integrations(epic, prs, declared):
    """Every open or merged integration pull request belonging to the epic, its merge target read from its
    initiative's declared branches, declared."""
    initiative, number, _ = tags(epic['title'])
    home = epic.get('html_url', '').split('/issues/')[0]
    return [p for p in prs if (p.get('state') == 'open' or p.get('merged_at'))
            and p.get('html_url', '').startswith(home + '/pull/')
            and integration(p, initiative, number, declared)]


def open_integrations(epic, prs, declared):
    """Those of the epic's integration pull requests still open, as integrations finds them."""
    return [p for p in integrations(epic, prs, declared) if p.get('state') == 'open']


def epic_reviews(prs, initiative, epic, names=None):
    """The open and merged review pull requests of Ixx:Eyy, in number order: those whose head is one of the
    epic's bases, in any repository and whatever branch each targets. One closed without merging delivers
    nothing and is none. names is the declared long-lived branches a base may name, any where it is None."""
    return sorted((p for p in prs if (p.get('merged_at') or p.get('state') == 'open')
                   and epic_base((p.get('head') or {}).get('ref') or '', initiative, epic, names)),
                  key=lambda p: p['number'])


def unlinked_reviews(prs, initiative, epic, key, names=None):
    """The epic's review pull requests, as epic_reviews finds them, whose Development field does not link its
    issue, key, as Issue Links in artifacts/pull-request.md requires."""
    return [p for p in epic_reviews(prs, initiative, epic, names) if not links_issue(p, key)]


def unreviewed_bases(prs, initiative, epic):
    """The epic's bases a pull request has merged into and no review pull request has as its head, each as its
    repository and name. Each base has its own review, one per long-lived branch and repository."""
    reviewed = {(pr_repo(p), p['head']['ref']) for p in epic_reviews(prs, initiative, epic)}
    landed = {(pr_repo(p), p['base']['ref']) for p in prs if p.get('merged_at')
              and epic_base((p.get('base') or {}).get('ref') or '', initiative, epic)}
    return sorted(landed - reviewed)


def carried(repo, base, prerequisites):
    """The unmerged prerequisite bases the epic base of repo carries, each mapped to its head: those of
    prerequisites, the open integration pull requests of the epics it is built on, in the same repository and
    for the same long-lived branch, as Carried Bases in artifacts/delivery-branches.md states."""
    return {p['head']['ref']: p['head'].get('sha') for p in prerequisites
            if pr_repo(p).lower() == repo.lower() and epic_base(p['head']['ref']) == epic_base(base)}


def checks_problem(pr):
    """Why the checks of the pull request's current head do not pass, or None when they do. They are read
    from the head_checks issue_records.attach_links gives it; a head with no check passes."""
    held = pr.get('head_checks') or {}
    if not held.get('head') or held['head'] != (pr.get('head') or {}).get('sha'):
        return 'head checks unread at the current head'
    if held.get('state') not in (None, 'SUCCESS'):
        return f"head checks {held['state'].lower()}"
    return None


def epic_check(epic, prs, records, declared, prerequisites=()):
    """Require current evidence for every open integration pull request belonging to the epic, as
    open_integrations finds them. prerequisites is the open integration pull requests of the unmerged epics
    it needs, whose bases its own carry."""
    if not is_epic(epic):
        return 'a task does not stand In Review'
    reviews = open_integrations(epic, prs, declared)
    if not reviews:
        return 'missing open epic integration pull request'
    for pr in reviews:
        if problem := check(pr, records, carried(pr_repo(pr), pr['head']['ref'], prerequisites)):
            return f"#{pr['number']}: {problem}"
    return None
