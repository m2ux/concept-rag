"""An epic's review pull requests: the one home of finding them, for every script that reads them.

epic_reviews finds an epic's by their heads, integrations those into their merge target, unlinked_reviews and
unreviewed_bases what they leave unlinked and uncovered, and epic_check whether each open one has passed.
"""
from initiative_branch import epic_base, merge_target
from issue_records import links_issue, pr_repo
from title_tags import is_epic, tags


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


def open_reviews(prs, initiative, epic, names=None):
    """Those of the epic's review pull requests still open, as epic_reviews finds them."""
    return [p for p in epic_reviews(prs, initiative, epic, names) if p.get('state') == 'open']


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


def epic_check(epic, prs, reviews, declared, awaited=()):
    """Why an open integration pull request of the epic, as open_integrations finds them, has not passed its review
    in the published reviews, or None when each has. awaited is the open integration pull requests of the unmerged
    epics it needs."""
    if not is_epic(epic):
        return 'a task does not stand In Review'
    pulls = open_integrations(epic, prs, declared)
    if not pulls:
        return 'missing open epic integration pull request'
    for pull in pulls:
        if problem := reviews.cycle(pull, awaited).problem:
            return f"#{pull['number']}: {problem}"
    return None
