"""Published agent reviews as the tests supply them: every test outside the review cycle's own takes them from here,
so a change to what a record holds, or to how records are saved, reaches no other test.
"""
import sys

from fixtures import SCRIPTS, pr

sys.path.insert(0, str(SCRIPTS))
from review_cycle import Cycle, Reviews  # noqa: E402

REVIEW_URL = 'https://github.com/o/r/blob/engineering/review.json'
GAP = {'description': 'Gap', 'severity': 'blocking'}


def record_of(pull: dict, url: str = REVIEW_URL, bases: dict[str, str] | None = None) -> dict:
    """The record of a review pass that found nothing at the pull request's head and target, naming the head of
    each prerequisite base given."""
    return {'pull_request': pull['html_url'], 'head': pull['head']['sha'], 'base': pull['base']['sha'],
            'base_ref': pull['base']['ref'], 'url': url, 'reviewer': 'review agent', 'authors': ['delivery agent'],
            'reviewed_at': '2026-12-09T10:00:00Z', 'scope': 'Complete target...head diff, definitions and callers.',
            'criteria': 'Every criterion verified against the head.', 'validation': 'Planner suite passed.',
            'findings': [], **({'prerequisites': bases} if bases else {})}


def reviewed(pull: dict, head: str = 'a' * 40) -> dict:
    """The published record of a review pass that found nothing at the pull request's head, which takes the
    head and target SHAs and the record link the review cycle checks."""
    pull.setdefault('head', {})['sha'] = head
    pull['base']['sha'] = 'b' * 40
    pull['body'] = (pull.get('body') or '') + f'\n## References\n\n[Agent review]({REVIEW_URL})\n'
    return record_of(pull)


def reviewed_pr(tag: str = '07:E00') -> tuple[dict, dict]:
    """The draft review pull request of an epic, with the published record of a pass that found nothing at its head."""
    initiative, epic = tag.split(':E')
    pull = pr(10, f'[I{tag}] Integration', base='workspace', head=f'i{initiative}/e{epic}/workspace', draft=True)
    return pull, reviewed(pull)


def hotfix_pr() -> tuple[dict, dict]:
    """The pull request of a hot-fix, with the same."""
    pull, record = reviewed_pr()
    pull['title'], pull['head']['ref'] = '[F04] Reject Bad Keys', 'f04-reject-bad-keys'
    return pull, record


def finding(record: dict) -> dict:
    """The record of a pass that found something."""
    return {**record, 'findings': [GAP]}


def unlisted(record: dict) -> dict:
    """The record of a pass that does not say what it found."""
    return {**record, 'findings': None}


def dated(record: dict, when: str) -> dict:
    """The record of a pass made at the time given."""
    return {**record, 'reviewed_at': when}


def stale(record: dict) -> dict:
    """The record of a pass that read another head."""
    return {**record, 'head': 'c' * 40}


def unread(pull: dict) -> dict:
    """The record of a pass whose published file cannot be read."""
    return {'pull_request': pull['html_url']}


def saved(records=(), project: str = '.') -> dict:
    """The content of the file published reviews are saved in, project being the checkout holding their heads."""
    return {'project': project, 'records': list(records)}


def cycle(pull: dict, records, project: str = '') -> Cycle:
    return Reviews(records, project).cycle(pull)


def check(pull: dict, records) -> str | None:
    return cycle(pull, records).problem


def open_finding(pull: dict, records) -> str:
    return Reviews(records).open_finding(pull)
