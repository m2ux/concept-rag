"""Issue and pull request records as the REST API returns them: the one home of reading record files, an
issue's identity and completion, a pull request's repository, the Development links between them and the
state of a pull request's head checks, for every script that reads them.
"""
import json
import re
from pathlib import Path

# An issue's repository, as owner/name, and its number.
Key = tuple[str, int]

ISSUE_URL = re.compile(r'/issues/(\d+)$')
PULL_URL = re.compile(r'/pull/(\d+)$')
PULL_REF = re.compile(r'github\.com/([^/]+/[^/]+)/pull/\d+')


def records(path: str) -> list[dict]:
    """Every record in a file of JSON values written one after another: JSON lines, concatenated
    REST pages, or a single object."""
    text, decoder, items, i = Path(path).read_text(), json.JSONDecoder(), [], 0
    while True:
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            return items
        value, i = decoder.raw_decode(text, i)
        items += value if isinstance(value, list) else [value]


def load_issues(paths: list[str]) -> list[dict]:
    """Each issue file, as gh api repos/{owner}/{repo}/issues/<n> writes it."""
    return [json.loads(Path(path).read_text()) for path in paths]


def issue_key(issue: dict) -> Key:
    """The issue as repository and number, the form links_issue matches."""
    return issue['repository_url'].split('/repos/', 1)[1], issue['number']


def issue_done(issue: dict) -> bool:
    """Whether the issue is closed as completed."""
    return issue['state'] == 'closed' and issue.get('state_reason') == 'completed'


def completed(paths: list[str]) -> dict[int, bool]:
    """Each issue file's issue, by number, mapped to whether it is closed as completed."""
    return {issue['number']: issue_done(issue) for issue in load_issues(paths)}


def pr_repo(pr: dict) -> str:
    """The owner/name of the repository holding the pull request, or '' when its URL names none."""
    home = PULL_REF.search(pr.get('html_url') or '')
    return home[1] if home else ''


def attach_links(prs: list[dict], path: str) -> None:
    """Give each pull request the closing issue references GitHub holds for it, and the state of its head's
    checks as head_checks.

    The file is what Fetch Pull Request Issue Links writes: an array of
    {repo, number, closingIssuesReferences: [{repo, number}], checks: {head, state}}. A pull request the
    file does not name holds no link, and its checks are unread."""
    held = {(entry.get('repo', '').lower(), entry['number']): entry
            for entry in json.loads(Path(path).read_text())}
    for pr in prs:
        entry = held.get((pr_repo(pr).lower(), pr['number']), {})
        pr['closingIssuesReferences'] = entry.get('closingIssuesReferences') or []
        pr['head_checks'] = entry.get('checks') or {}


def checks_problem(pr):
    """Why the checks of the pull request's current head do not pass, or None when they do. They are read
    from the head_checks attach_links gives it; a head with no check passes."""
    held = pr.get('head_checks') or {}
    if not held.get('head') or held['head'] != (pr.get('head') or {}).get('sha'):
        return 'head checks unread at the current head'
    if held.get('state') not in (None, 'SUCCESS'):
        return f"head checks {held['state'].lower()}"
    return None


def links_issue(pr: dict, key: Key) -> bool:
    """Whether the issue is among the pull request's closing issue references, which is what its
    Development field shows. Repository names match in any case."""
    repo, number = key
    return any(ref.get('number') == number and (ref.get('repo') or '').lower() == repo.lower()
               for ref in pr.get('closingIssuesReferences') or [])


def label_names(issue: dict) -> list[str]:
    """The names of the labels the issue carries, each given as a name or a label record."""
    return [label['name'] if isinstance(label, dict) else label for label in issue.get('labels', [])]
