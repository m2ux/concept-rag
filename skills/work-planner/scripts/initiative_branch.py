"""An initiative's branches: the one home of reading, checking and using its Branch: declarations.

Initiative Branch in artifacts/initiative-issue-body.md states the declaration's form and validity, and
Initiative Branches and Merge Target in artifacts/delivery-branches.md where the branch lives and how an
epic base uses it. This module reads the declarations (branches, declarations), checks them (faults),
names the repositories an initiative changes (repositories), recognises an epic base (epic_base), a branch
that gathers others' work (integrates) and the long-lived branch a merge lands on (landing), and gives an
epic base's merge target (merge_target) and the prerequisite bases it carries (carried), for every script
that needs them.
"""
import re

from body_text import cells, id_cell, label_lines, malformed_label, work_table
from issue_records import pr_repo
from title_tags import is_initiative, tags
from tooling import undeclared

# The Branch: field's label and its case rule, as Initiative Branch states them: read as declared.
_LABEL = {'label': 'Branch'}
# An initiative branch: i<initiative-number>/<long-lived branch>.
INITIATIVE_BRANCH = re.compile(r'^i(\d\d)/(?!e\d\d$)([^/]+)$')
# An epic base: i<initiative-number>/e<epic-number>/<long-lived branch>, its last segment the long-lived branch;
# a task branch, i07/e00/w01-<slug>, is none.
EPIC_BASE = re.compile(r'^i\d\d/e\d\d/(?!w\d\d(?:-|$))([^/]+)$')
ISSUE_LINK = re.compile(r'github\.com/([^/\s]+/[^/\s]+)/issues/\d+')


def branches(initiative: dict) -> dict[str, str]:
    """Each long-lived branch the initiative declares an initiative branch for, mapped to that branch: every
    Branch: line of its Overview naming i<its number>/<long-lived>. A line of any other form declares nothing,
    and an initiative with none has no initiative branch."""
    number = (tags(initiative.get('title') or '') or ('',))[0]
    found = {}
    for value in label_lines(initiative.get('body') or '', **_LABEL)[0]:
        named = INITIATIVE_BRANCH.match(value)
        if number and named and named[1] == number:
            found.setdefault(named[2], value)
    return found


def declarations(issues: dict) -> dict[str, dict[str, str]]:
    """Each initiative among issues, keyed by its number, such as 07, mapped to the branches it declares by
    long-lived branch, empty where it declares none, whichever repository holds it: a declared branch
    applies in every repository the initiative changes. An initiative missing from the result was not
    given, so its declaration is unread."""
    found = {}
    for issue in issues.values():
        if is_initiative(issue):
            found.setdefault(tags(issue['title'])[0], branches(issue))
    return found


def declared_for(declared: dict[str, dict[str, str]], prs: list[dict], initiative: str) -> dict[str, str] | None:
    """The branches initiative declares, from declared, the given initiatives as declarations reads them. An
    initiative not given declares none, unless a pull request titled with its prefix, [I07, has an initiative
    branch of it, i07/<long-lived>, as its base or head: the initiative then uses a branch its record would
    name, so its declaration is unread and the result is None."""
    if initiative in declared:
        return declared[initiative]
    titled = re.compile(rf'\[I{initiative}(?!\d)')
    for pr in prs:
        refs = ((pr.get('base') or {}).get('ref') or '', (pr.get('head') or {}).get('ref') or '')
        if titled.match(pr.get('title') or '') and any(
                (named := INITIATIVE_BRANCH.match(ref)) and named[1] == initiative for ref in refs):
            return None
    return {}


def ref_initiative(ref: str) -> str:
    """The initiative number a branch or branch prefix under i<NN>/ names, such as 07, or '' for any other."""
    named = re.match(r'i(\d\d)/', ref)
    return named[1] if named else ''


def epic_base(ref: str, initiative: str = '', epic: str = '', names: tuple[str, ...] | None = None) -> str | None:
    """The long-lived branch an epic base names, its last segment, when ref is an epic base,
    i<NN>/e<YY>/<long-lived>, of initiative and epic where each is given, and its last segment is one of
    names, the long-lived branches config/branches declares, where they are given; else None. A task
    branch, i07/e00/w01-<slug>, is none. Every script recognises an epic base through this function."""
    lived = EPIC_BASE.match(ref)
    if not lived or (initiative and ref_initiative(ref) != initiative):
        return None
    if epic and not ref.startswith(f'i{ref_initiative(ref)}/e{epic}/'):
        return None
    return lived[1] if names is None or lived[1] in names else None


def integrates(ref: str) -> bool:
    """Whether the branch gathers other branches' work to merge it whole: an epic base or an initiative branch."""
    return bool(EPIC_BASE.match(ref) or INITIATIVE_BRANCH.match(ref))


def landing(base: str) -> str:
    """The long-lived branch a pull request merged into base lands on: the last segment of an epic
    base or an initiative branch, the base itself outside the initiative namespace, and empty for any
    other initiative ref, such as a task branch."""
    if lived := epic_base(base):
        return lived
    if lived := INITIATIVE_BRANCH.match(base):
        return lived[2]
    return '' if ref_initiative(base) else base


def merge_target(base: str, declared: dict[str, str]) -> str:
    """The branch an epic base, i<NN>/e<YY>/<long-lived>, is cut from and merges into: the initiative branch
    its initiative declares for that long-lived branch, given as declared, or that long-lived branch while
    it declares none. A ref that is no epic base is its own target."""
    lived = epic_base(base)
    return declared.get(lived, lived) if lived else base


def carried(repo, base, prerequisites):
    """The unmerged prerequisite bases the epic base of repo carries, each mapped to its head: those of
    prerequisites, the open integration pull requests of the epics it is built on, in the same repository and
    for the same long-lived branch, as Carried Bases in artifacts/delivery-branches.md states."""
    return {p['head']['ref']: p['head'].get('sha') for p in prerequisites
            if pr_repo(p).lower() == repo.lower() and epic_base(p['head']['ref']) == epic_base(base)}


def repositories(initiative: dict) -> set[str]:
    """The repositories, owner/name in lower case, holding an epic the Epic cell of the initiative's Work
    Breakdown row links, or the initiative's own while it links none: the repositories it changes."""
    header, rows = work_table(initiative.get('body') or '')
    found = {repo.lower() for line in rows for repo in ISSUE_LINK.findall(id_cell(header, cells(line)))}
    return found or {(initiative.get('repository_url') or '').split('/repos/', 1)[-1].lower()} - {''}


def faults(initiative: dict, checkouts: list | None = None) -> list[str]:
    """Each fault of the initiative's Branch: lines, as Initiative Branch states them: a line opening with the
    label that declares no initiative branch, quoted as written; a branch of another form or number; a
    long-lived branch two lines name; and one no repository holding an epic declares.

    checkouts is the (config/branches names, origin repository) of each --project checkout, as tooling reads
    them, or None without --project. The names are checked only against a readable checkout of every
    repository holding an epic; otherwise, while the initiative declares a branch, they are reported
    unchecked, naming each repository missing, and a checkout of another repository is named and set aside."""
    own = (tags(initiative.get('title') or '') or ('NN',))[0]
    values, malformed = label_lines(initiative.get('body') or '', **_LABEL)
    found = [malformed_label(line, _LABEL['label'], 'initiative branch', f'i{own}/<long-lived branch>')
             for line in malformed]
    lived = declared_names(initiative, checkouts, found) if values else None
    seen = set()
    for value in values:
        named = INITIATIVE_BRANCH.match(value)
        if not named or named[1] != own:
            found.append(f'Branch: `{value}` names no initiative branch; it is i{own}/<long-lived branch>')
        elif named[2] in seen:
            found.append(f'Branch: `{value}` repeats {named[2]}; an initiative has one branch per long-lived branch')
        elif lived is not None and (why := undeclared(named[2], lived)):
            found.append(f'Branch: `{value}`: {why}')
        else:
            seen.add(named[2])
    return found


def declared_names(initiative: dict, checkouts: list | None, found: list[str]) -> tuple[str, ...] | None:
    """The long-lived branches the checkouts of every repository holding an epic declare between them, or
    None, adding why to found, while any such repository has no readable checkout."""
    changed = repositories(initiative)
    supplied = {}
    for names, checkout in checkouts or []:
        if checkout.lower() in changed:
            supplied[checkout.lower()] = names
        else:
            found.append(f'initiative branches: --project is a checkout of '
                         f'{checkout or "no GitHub repository"}, which holds no epic of the initiative')
    missing = sorted(changed - set(supplied))
    unread = [f'{names.source} {names.problem}' for names in supplied.values() if names.problem]
    if missing or unread:
        why = [f"no --project checkout of {', '.join(missing)}"] if missing else []
        found.append(f"initiative branches unchecked: {'; '.join(why + unread)}")
        return None
    return tuple(sorted({name for names in supplied.values() for name in names.names}))
