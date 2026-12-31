"""Published agent review records and the rule that holds one current for a pull request: loading them,
checking a pull request's current record, and checking an epic's integration pull requests, for every
script that reads them. A record is current while it names the pull request's head and base SHAs, and every
finding passes only once fixed, with its evidence linked. On a pull request whose title opens with the tag
of a delivery-unit kind kinds.py registers, the kind's review rule decides which record fields hold a
record current. A record on an epic review whose base carries unmerged prerequisite bases, as carried reads
them, also names each of those bases with its head. Either rule reads the head and base SHAs and the base
branch only once validated, so a pull request lacking any of them has no current record. open_finding reads
whether a pull request's records leave a finding open, whichever head they name. epic_reviews finds an epic's
review pull requests by their heads, and unlinked_reviews and unreviewed_bases what they leave unlinked and
uncovered.
"""
import json
import re
from pathlib import Path
from urllib.parse import urlparse

from initiative_branch import epic_base, merge_target
from issue_records import links_issue, pr_repo
from title_tags import is_epic, tags
from kinds import Tips, general_review, interface, kind_of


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


def review(pr, tips):
    """The review rule of the pull request's delivery-unit kind, given the validated tips, or, when it has
    none, the general rule holding a record current for the validated head and base SHAs."""
    kind = kind_of(pr)
    if kind:
        return interface(kind).review(tips)
    return general_review(tips)


def check(pr, records, prerequisites=None):
    """Return a finding unless one complete, published review matches both current tips and names, in its
    prerequisites field, exactly the unmerged prerequisite bases given with their current heads, and the pull
    request's last record could be read."""
    identity = pr.get('html_url')
    if not web_url(identity) or not all(isinstance(pr.get(k), dict) for k in ('head', 'base')):
        return 'full REST pull request metadata required'
    matching = [r for r in records if isinstance(r, dict) and r.get('pull_request') == identity]
    if not matching:
        return 'missing agent review'
    if not matching[-1].get('head'):
        return 'agent review record cannot be read'
    head, base = (pr.get('head') or {}).get('sha'), (pr.get('base') or {}).get('sha')
    if not all(isinstance(s, str) and re.fullmatch(r'[0-9a-f]{40}', s) for s in (head, base)):
        return 'missing current integration head or target SHA'
    base_ref = pr['base'].get('ref')
    if not isinstance(base_ref, str) or not base_ref.strip():
        return 'missing current integration target branch'
    rule = review(pr, Tips(head, base, base_ref))
    current = [r for r in matching if all(r.get(name) == value for name, value in rule.current.items())]
    if not current:
        return 'stale agent review: integration head or target changed'
    current = [r for r in current if (r.get('prerequisites') or {}) == (prerequisites or {})]
    if not current:
        named = ', '.join(f'{ref} {sha}' for ref, sha in sorted((prerequisites or {}).items())) or 'none'
        return f'stale agent review: its unmerged prerequisite bases are {named}'
    # The last record for this revision is authoritative, including a later blocking finding.
    record = current[-1]
    for name in ('reviewer', 'reviewed_at', 'scope', 'criteria', 'validation'):
        if not isinstance(record.get(name), str) or not record[name].strip():
            return f'incomplete agent review: {name}'
    url = record.get('url')
    if not web_url(url) or not linked_record(pr.get('body'), url):
        return 'agent review record is not linked from the pull request'
    findings = record.get('findings')
    if not isinstance(findings, list):
        return 'incomplete agent review: findings'
    for finding in findings:
        if not isinstance(finding, dict) or not str(finding.get('description') or '').strip():
            return 'invalid agent review finding'
        severity, disposition = finding.get('severity'), finding.get('disposition')
        if severity not in ('blocking', 'nonblocking') or disposition not in ('open', 'fixed'):
            return 'invalid finding severity or disposition'
        if disposition != 'fixed':
            return 'unresolved agent review finding'
        if not web_url(finding.get('evidence')):
            return 'fixed finding lacks linked evidence'
    return None


def open_finding(pr, records):
    """Whether the last record naming the pull request's head, or, while none does, its last record, holds a
    finding not fixed, so a push leaves one open until a later record fixes it. A last record that could not be
    read, which names no head, counts as holding one, as does a record with no list of findings. A pull request
    with no record holds none."""
    matching = [r for r in records if isinstance(r, dict) and r.get('pull_request') == pr.get('html_url')]
    if not matching:
        return False
    if not matching[-1].get('head'):
        return True
    current = [r for r in matching if r.get('head') == (pr.get('head') or {}).get('sha')]
    findings = (current or matching)[-1].get('findings')
    return not isinstance(findings, list) or any(
        not isinstance(finding, dict) or finding.get('disposition') != 'fixed' for finding in findings)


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
