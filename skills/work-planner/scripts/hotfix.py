"""The hot-fix kind: a hot-fix's identity and lifecycle, as artifacts/hotfix-body.md and artifacts/hotfix.md state them.

An issue whose title opens with [F00] is a hot-fix, and it carries the priority: 10 label. Its
Overview names the long-lived branch it fixes in one Target: line. This module supplies the hot-fix
kind to the script registry, kinds.py: each operation of its Kind interface, with the inputs and
results that interface states, reads a hot-fix's tag, its title, label and body rules, body faults,
target, the pull request body sections carrying a Target: line, board status, linking and delivering
pull requests, the state of its delivery unit and what keeps an agent review record of its pull request
current. The module defines no other public name, and only the registry imports it.
"""
import re

from review_records import check
from body_text import criteria_met, label_field, label_lines, malformed_label, open_questions, prose, split_sections
from issue_records import Key, issue_done, links_issue, pr_repo
from kinds import OFF_BOARD, Review, Tips, unit_review
from priority import label as _label

_TAG = re.compile(r'^\[(F\d\d)\]')
_PRIORITY = 10
_ITEM = re.compile(r'^(?:[-*+]|\d+[.)])\s')
# The Target: field's label and its case rule, as Target in artifacts/hotfix-body.md states them: read in any case.
_LABEL = {'label': 'Target', 'any_case': True}


def tag(item: dict) -> str | None:
    """The [F00] tag an issue's or pull request's title opens with, which makes an issue a hot-fix."""
    matched = _TAG.match(item.get('title') or '')
    return matched[1] if matched else None


def unit() -> bool:
    """A hot-fix is a delivery unit of its own."""
    return True


def claims(issue: dict) -> bool:
    """An issue whose title opens with the hot-fix tag."""
    return bool(tag(issue))


def level() -> int | None:
    """A hot-fix belongs to no initiative."""
    return None


def rows() -> str | None:
    """A hot-fix's pull request delivers it; its body holds no rows of delivery."""
    return None


def body_artifact() -> str:
    """A hot-fix's body follows the standalone body, its Overview naming its Target."""
    return 'standalone-body.md'


def plan_body() -> bool:
    """A hot-fix's body is no plan's."""
    return False


def type_label() -> str | None:
    return 'type:hot-fix'


def themed() -> bool | None:
    """A hot-fix sits on its theme's board."""
    return True


def non_goals() -> str:
    """A hot-fix's Proposal states its boundary."""
    return 'Non-Goals: a hot-fix states its boundary in the Proposal'


def title_rest(title: str) -> str | None:
    """The title after the [F00] tag."""
    return _TAG.sub('', title)


def title_faults(issue: dict) -> list[str]:
    return []


def criteria_faults(lines: list[str]) -> list[str] | None:
    """A hot-fix's criteria follow the shared rule of one invariant each."""
    return None


def coverage_faults(cited: list[tuple[str, set[int]]]) -> list[str]:
    return []


def table_faults(table: str) -> list[str]:
    return []


def row_form() -> re.Pattern | None:
    return None


def dependency_form() -> re.Pattern | None:
    return None


def project_reads() -> str:
    return ''


def labels(issue: dict) -> list[str]:
    """The priority label for priority 10, which a hot-fix carries beside type:hot-fix and its theme."""
    return [_label(_PRIORITY)]


def faults(issue: dict) -> list[str]:
    """The conditions of a hot-fix body that no other kind carries, each the issue fails: one Target:
    line, no open question, and an Acceptance Criteria section holding a criterion. format.py reports
    these beside its own checks."""
    found = [malformed_label(line, _LABEL['label'], 'target branch', '<long-lived branch>')
             for line in label_lines(issue.get('body') or '', **_LABEL)[1]]
    named = _targets(issue)
    if len(named) != 1:
        found.append(f'{len(named) or "no"} Target: lines in the Overview; it names one target branch')
    if open_questions(issue):
        found.append('open questions remain')
    _, sections = split_sections((issue.get('body') or '').replace('\r\n', '\n'))
    for heading, lines in sections:
        if heading == 'Acceptance Criteria' and not any(_ITEM.match(line) for line in lines):
            found.append('no acceptance criterion')
    return found


def board_status(issue: dict, held: str | None, delivering: list[dict], reviews: list[dict],
                 project: str = '') -> str | None:
    """The status Board Status gives a hot-fix holding held, with its delivering pull requests and the
    published agent review records: Done when closed as completed, OFF_BOARD when closed otherwise; when
    open, In Review while a delivering pull request is open, every acceptance criterion is ticked and
    each open delivering pull request has passed its review, as review_records.check reads it with the project
    checkout, In Progress while one is open
    and any of these fails or the hot-fix holds In Progress or In Review, else Ready. A pull request's
    draft state decides nothing: it leaves draft once the hot-fix stands In Review."""
    if issue['state'] == 'closed':
        return 'Done' if issue_done(issue) else OFF_BOARD
    pending = [p for p in delivering if (p.get('state') or 'open') == 'open' and not p.get('merged_at')]
    if pending and criteria_met(issue) and not any(check(p, reviews, project=project) for p in pending):
        return 'In Review'
    return 'In Progress' if pending or held in ('In Progress', 'In Review') else 'Ready'


def _targets(issue: dict) -> list[str]:
    """The branch each Target: line of the issue's Overview names, in order, outside fenced code."""
    return label_lines(issue.get('body') or '', **_LABEL)[0]


def target(issue: dict) -> str:
    """The branch a hot-fix fixes, or '' unless its Overview names exactly one."""
    named = _targets(issue)
    return named[0] if len(named) == 1 else ''


def issue_fields(body: str) -> list[str]:
    """Each section of a pull request body holding a line opening with the Target: label in any case, as
    body_text.label_field finds it, outside fenced code: the field a hot-fix's Overview carries."""
    _, sections = split_sections((body or '').replace('\r\n', '\n'))
    field = label_field(**_LABEL)
    held = [heading for heading, lines in sections if any(field.match(line) for line in prose(lines))]
    return list(dict.fromkeys(held))


def linking_pulls(prs: list[dict], key: Key) -> list[dict]:
    """The pull requests whose Development field links the hot-fix, by number."""
    return sorted((p for p in prs if links_issue(p, key)), key=lambda p: p['number'])


def delivery_fault(pull: dict, key: Key, issue: dict) -> str:
    """Why the pull request does not deliver the hot-fix, or '' when it does: its title opens with the
    hot-fix's tag, it lives in the hot-fix's repository, its base is the hot-fix's target, and its
    Development field links the hot-fix."""
    fixed, branch = tag(issue), target(issue)
    base = (pull.get('base') or {}).get('ref') or ''
    if tag(pull) != fixed:
        return f'its title does not open with [{fixed}]'
    if pr_repo(pull).lower() != key[0].lower():
        return f'it lives in {pr_repo(pull)}, not {key[0]}'
    if not branch:
        return f'#{key[1]} names no target in one Target: line'
    if base != branch:
        return f"its base is {base or 'unknown'}, not the target {branch}"
    if not links_issue(pull, key):
        return f'its Development field does not link #{key[1]}'
    return ''


def delivering_pulls(prs: list[dict], key: Key, issue: dict) -> list[dict]:
    """The pull requests that deliver the hot-fix, as delivery_fault tests each, by number."""
    return sorted((p for p in prs if not delivery_fault(p, key, issue)), key=lambda p: p['number'])


def unit_state(issue: dict, held: str | None, linking: list[dict], delivering: list[dict]) -> str | None:
    """Where an open hot-fix's Delivery Unit stands: unrecorded once a delivering pull request has
    merged, running while any linking pull request is open, hold while In Progress, unit while Ready,
    and None otherwise."""
    if issue['state'] != 'open':
        return None
    if any(p.get('merged_at') for p in delivering):
        return 'unrecorded'
    if any((p.get('state') or 'open') == 'open' and not p.get('merged_at') for p in linking):
        return 'running'
    return {'In Progress': 'hold', 'Ready': 'unit'}.get(held)


def reviews(pull: dict) -> bool:
    """A pull request titled with a hot-fix's tag."""
    return bool(tag(pull))


def review(tips: Tips) -> Review:
    """A hot-fix's pull request is reviewed for its change alone."""
    return unit_review(tips)
