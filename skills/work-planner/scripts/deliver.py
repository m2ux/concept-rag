"""Find the work available to dispatch on a theme board, set what a dispatch settles, and reserve
or release a task row.

Usage:
  python3 deliver.py --items items.json --prs prs.json --links links.json
      [--others issue-750.json ...]
      [--project .] [--bases i07/e00/main,i07/e00/workflows]
      [--engineering .engineering] [--agent-reviews reviews.json] [--lane 2] [--date 2026-10-06]
      [--dispatch-plan available.json]
  python3 deliver.py --items items.json --board users/{owner}/projectsV2/9 --fields fields.json
      --out board/ --assignee m2ux [--progress 637,943] [--review 944]
  python3 deliver.py --epic issue-943.json --reserve W01 --items items.json [--records URL]
      [--date 2026-10-06] --fix fixed-943.md
  python3 deliver.py --epic issue-943.json --release W01 --engineering .engineering
      --fix fixed-943.md

items.json is the board's items with the Status field, as board.py reads them, and prs.json the pull
requests as sync.py reads them. links.json holds the closing issue references GitHub holds for those
pull requests, as Fetch Pull Request Issue Links writes them, and is where the task issues a pull
request links are read. An issue a row depends on that is not on the board is given with --others.

A task row's id says where its work stands: a link to a pull request or a commit is work in flight
or delivered, a link to a planning folder is work a session holds, and anything else is free. A row
is available when its epic admits units, as Work Units in artifacts/delivery-plan.md states, its Done
cell carries no tick, its id is free, it can start, as Task Start in artifacts/epic.md states and
board.Board.met reads it, and each base it changes holds its Prerequisite Heads. A row waits for what it names and for
nothing a sibling row names, so the rows of one epic start in the order that epic's own graph sets,
whatever its siblings wait on. An output another epic's row delivered is read on its declared branch in the
repository --project locates, as board.Outputs reads it. Direct commits must reach the remote planning-records branch. Product
outputs must reach this epic's base on their long-lived branch or, while this epic has no base there,
the initiative branch its initiative, given on the board or with --others, declares for it, else that
branch itself. The producer epic's other rows and its closure gate nothing. Tasks that name each
other in Joins are one unit, and a unit is one session's work.

A unit's lane comes from the raw Lane cells of its epic task table, read by lanes.read_lanes.
--lane supplies the optional index described in artifacts/lane.md#admission. The filter preserves
the admitted units' order. A unit of a delivery-unit kind is unlaned. Malformed cells and joined units
with different lanes produce invalid lines and exit 1. Holds, blocked work and delivery evidence
remain visible for every lane.

Printed: a unit line for each admitted available unit, naming its lane or unlaned, the record folder
its ids and Description give it, a branch and worktree for each epic base it changes, suffixed with
the base's long-lived name when there are several, and the initiative branch a base is cut from where
its initiative, given on the board or with --others, declares one for the base's long-lived branch
in a Branch: line of its Overview, as initiative_branch.declarations reads it, and push engineering when
its rows change the planning-records branch; an unresolvable line for a row gated on a dependency entry nothing can
resolve, naming the entry, or for a unit whose epic's initiative is unread, as
initiative_branch.declared_for reads it, which is offered as no unit; an undeclared line for a row
with a missing or unreadable work item or an invalid inventory, or, in an epic of several bases,
a file naming no long-lived branch with an epic base,
naming why; a hold line for each reserved row; a blocked line for a free row whose dependencies are
not delivered, whose joined task is unavailable, whose epic a prerequisite holds or whose base lacks one
of its Prerequisite Heads; an output line for each producer output a row naming another epic's row was read for, naming the output, the consumer commit and whether it is
available there, or that an open finding on its epic's agent review holds it; a merge line for each open pull request whose test plan has passed that may merge, and a review line
naming what each other lacks, among those that target the epic base and those titled with the tag of an
open issue of a delivery-unit kind that deliver that issue, as the kind's delivering_pulls reads it, into
a target a unit line could name. A pull request may merge once its head has passed its review cycle, as
review_records.cycle reads it with --agent-reviews and --project, it is no draft and such an issue stands
In Review; and an unresolved line for an
issue not given. A run that met an unresolvable entry, an undeclared row or kind issue, or an
invalid lane unit exits 1.

The epic bases a unit changes are those whose long-lived branches its rows' file inventories name.
A free row links its work item in the --engineering checkout. The work item's adjacent .files.json
inventory names each branch and exact file path, as work_item_files.py reads them.
The planning-records branch, engineering, takes direct pushes, as Planning-Records Branch in
artifacts/delivery-branches.md states: it has no epic base, a base named for it is ignored, a pull request into one is no
merge, and a unit whose rows declare a file on it pushes it. A unit declaring files on that branch
alone has no branch. A unit of an epic with one base works on that base for every other file. A free
row linking no work item is unplanned: its session writes the work item after dispatch, so its unit
works on every epic base.

Each open issue of a kind the script registry, kinds.py, holds is printed as that kind's
unit_state reads its delivery unit, as the kind's artifact states it: a unit line, with every
criterion it carries as coverage and the record folder and branch its tag and title name give it;
a hold line; or an unrecorded line naming its merged delivering pull requests. Its base is its
target, the branch the kind's target reads from its body. An issue naming no target, or an issue of
--project's repository, as its origin remote names it, whose target the long-lived branches that
repository's tooling branch declares, as tooling.read_branches reads them, do not include, is printed as an undeclared line naming why, whatever its state,
and is offered as no unit, merge or review. An issue of another repository has a target --project cannot
check: it is printed as an unresolved line, offered once a run whose --project is a checkout of its
repository finds its target declared, and does not fail the run.

--progress and --review name the issues a dispatch settles: the In Progress a held row and its epic
take, and the In Review a completed epic with current published agent review evidence takes, with a
draft line naming the Awaited Reviews of its own. An epic whose initiative is unread, as
initiative_branch.declared_for reads it from the board items, --others and --prs, or one built on an epic
the run was not given, blocks the handoff naming its initiative. --prs
and --agent-reviews supply the current integration revisions and their review records. The calls are
rendered by statuses.py within the DISPATCH jurisdiction, which refuses any other Status and a
removal; every jurisdiction refuses a task set In Review.

--reserve and --release act on whole units: a call naming some rows of a unit and not the others is
refused. --reserve reads the epic's Status from --items and refuses a unit Work Units does not
admit. --reserve sets one record folder as the single link of every row in a unit, the folder the
unit's first task id and Description give it, which is the folder the unit line names. --release
frees each row by replacing that folder link with its work-item file link, the task id in lower case
inside the folder. Release requires the work item and valid file inventory, both linked in the
record's README. Both write the body to --fix and refuse a row linking a pull request or commit.
The planning URL comes from --records or an existing planning link in the epic.
"""
from review_records import carried, cycle, linked_record, load_records, rendered_markdown_lines

import argparse
import json
import re
import sys
from collections import Counter
from datetime import date as day
from pathlib import Path
from stat import S_ISREG

from board import REMOTE, Board, Outputs, epic_state, in_flight, linked_issue, units
from title_tags import PR_REF, is_epic, tags, title_name
from initiative_branch import declarations, declared_for, epic_base, landing, merge_target
from work_item_files import inventory_path, read_inventories, read_inventory
from lanes import admits, check_unit, is_index, label as lane_label, read_lanes
from kinds import interface, kind_of
from priority import execution_key
import testplan
from statuses import DISPATCH, STATUSES, Changes, StatusField, board_items, label, status_of
from body_text import AC, cell, cells, hrefs, id_cell, join_sections, reservation, row, row_id, split_sections, table, Unreadable
from tooling import RECORDS_BRANCH, git, long_lived_names, origin_repository, undeclared
from issue_records import ISSUE_URL, attach_links, issue_key, Key, pr_repo, records

RECORD = re.compile(r'^(.*/artifacts/planning/)[^/]+/?$')
CRITERION = re.compile(r'AC\d+')
FOLDER = re.compile(r'/(?:tree|blob)/[^/]+/(.+?)/?$')
STARTED = ('Ready', 'In Progress')
WORKTREES = '.worktrees'


def slug(text: str, words: int = 4) -> str:
    """A short name of the work, from its Description: lowercase words separated by hyphens."""
    parts = re.sub(r'[^a-z0-9]+', ' ', text.lower()).split()
    return '-'.join(parts[:words])


def ident_tag(initiative: str, epic: str, task: str) -> str:
    return f'I{initiative}:E{epic}:{task}'


def epic_bases(refs: list[str], initiative: str, epic: str, names: tuple[str, ...]) -> list[str]:
    """The epic bases among refs whose long-lived segment is one of names, or any when names is empty,
    other than the planning-records branch, which takes no base."""
    return sorted({ref for ref in refs if (lived := epic_base(ref, initiative, epic))
                   and lived != RECORDS_BRANCH and (not names or lived in names)})


def names(tag: str, text: str, ref: int, when: str) -> dict[str, str]:
    """The record folder and branch one unit's first task id and Description give it."""
    stem = tag.lower().replace(':', '-')
    short = slug(text)
    return {'folder': f'{when}-{ref}-{stem}' + (f'-{short}' if short else ''),
            'branch': tag.lower().replace(':', '/') + (f'-{short}' if short else '')}


def changed_bases(unit: list[str], detail: dict, bases: list[str],
                  checkout: str) -> tuple[list[str], bool, bool, list[str]]:
    """The epic bases a unit changes, as its rows' inventories name the long-lived branch of each
    declared file; whether it pushes the planning-records branch, which takes no base; whether that
    push is all it changes, with no row unplanned and no file on another branch; and each row
    whose inventory is unreadable or invalid, or, in an epic of several bases, names a file on
    none of them, with why. A unit of an epic with one base, or none, changes those for any other file.
    A row linking no work item is unplanned: its session writes the work item, so it changes every base."""
    items, missing = {}, []
    named = {landing(base) for base in bases}
    changed, pushed, elsewhere = set(), False, False
    for task in unit:
        path = detail[task]['item']
        if not path:
            changed |= named
            elsewhere = True
        elif not checkout:
            missing.append(f'{task}: {path} needs --engineering to be read')
        else:
            items[task] = Path(checkout) / path
    inventories, problems = read_inventories(items)
    missing += problems
    for task, declared in sorted(inventories.items()):
        for entry in declared:
            branch = entry.split(':', 1)[0]
            if branch == RECORDS_BRANCH:
                pushed = True
                continue
            elsewhere = True
            if len(bases) <= 1:
                changed |= named
            elif branch not in named:
                missing.append(f'{task}: file {entry} names {branch}, which has no epic base')
            else:
                changed.add(branch)
    if missing:
        return [], False, False, missing
    return [base for base in bases if landing(base) in changed], pushed, pushed and not elsewhere, []


def task_branches(branch: str, bases: list[str]) -> list[tuple[str, str, str]]:
    """The (branch, base, worktree) a unit works in for each epic base it changes: one base, or none,
    keeps the unit's branch; several give each base its own branch, suffixed with that base's long-lived name."""
    if len(bases) <= 1:
        return [(branch, bases[0] if bases else '', f'{WORKTREES}/{branch}')]
    found = []
    for base in bases:
        named = f'{branch}-{landing(base)}'
        found.append((named, base, f'{WORKTREES}/{named}'))
    return found


def branch_lines(branch: str, bases: list[str], pushed: bool = False, alone: bool = False,
                 sources: dict[str, str] | None = None) -> str:
    """The branch, base and worktree text of a unit line, one entry for each base, naming the initiative
    branch a base is cut from, its merge target as initiative_branch.merge_target gives it from sources, its
    initiative's declared branches by long-lived branch, where that is an initiative branch, then the
    planning-records push when the unit makes one; a unit changing that branch alone has no branch."""
    sources = sources or {}
    entries = [] if alone else [
        f'branch {name}' + (f', base {base}' if base else '')
        + (f' from {merge_target(base, sources)}' if base and merge_target(base, sources) != landing(base) else '')
        + f', worktree {worktree}'
        for name, base, worktree in task_branches(branch, bases)]
    return '; '.join(entries + ([f'push {RECORDS_BRANCH}'] if pushed else []))


def target_fault(key: Key, base: str, lived: tuple[str, ...], repository: str) -> tuple[str, str]:
    """Why the target base its kind reads for the issue at key cannot be delivered to, as the line kind and
    its text, or ('', '') when it can: undeclared when it names no target, or when --project, a
    checkout of its repository, declares no such long-lived branch; unresolved when --project is a
    checkout of another repository. With no --project the target goes unchecked."""
    if not base:
        return 'undeclared', 'its Overview names no target in one Target: line'
    if not lived:
        return '', ''
    if key[0].lower() != repository.lower():
        return 'unresolved', (f'its target {base} is unchecked: config/branches is read in '
                              f'{repository or "a checkout whose origin names no GitHub repository"}')
    if why := undeclared(base, lived):
        return 'undeclared', f'its target {why}'
    return '', ''


def kind_units(issues: dict, status: dict, prs: list[dict], home: str, when: str,
               lived: tuple[str, ...], repository: str,
               offers: list[dict] | None = None) -> tuple[list[str], int, int, int, int]:
    """The unit, hold and unrecorded line of each open issue of a delivery-unit kind, by the state its
    kind's unit_state reads, and the undeclared or unresolved line of each whose target target_fault
    refuses, whatever its state, with the count of each. A refused target offers no unit."""
    lines, available, undeclared, held, unrecorded = [], 0, 0, 0, 0
    for key in sorted(issues):
        issue = issues[key]
        kind = kind_of(issue)
        if not kind or issue['state'] != 'open':
            continue
        operations = interface(kind)
        tag = operations.tag(issue)
        where = f'{tag} {label(key, home)}'
        linking = operations.linking_pulls(prs, key)
        delivering = operations.delivering_pulls(linking, key, issue)
        state = operations.unit_state(issue, status.get(key), linking, delivering)
        base = operations.target(issue)
        fault, why = target_fault(key, base, lived, repository)
        if fault == 'undeclared':
            lines.append(f'  undeclared {where}: {why}')
            undeclared += 1
        elif fault == 'unresolved':
            lines.append(f'  unresolved: {where}: {why}')
        if state == 'unrecorded':
            numbers = ', '.join(f"#{p['number']}" for p in delivering if p.get('merged_at'))
            lines.append(f'  unrecorded {where}: {numbers} merged')
            unrecorded += 1
            continue
        if state == 'hold':
            lines.append(f'  hold {where}: In Progress')
            held += 1
            continue
        if state != 'unit' or fault:
            continue
        name = names(tag, title_name(issue['title']), key[1], when)
        coverage = ', '.join(dict.fromkeys(f'AC{found[1]}' for line in (issue.get('body') or '').splitlines()
                                           if (found := AC.match(line))))
        lines.append(f'  unit {where}: unlaned, coverage {coverage or "none"}, record {name["folder"]}, '
                     f'{branch_lines(name["branch"], [base])}')
        if offers is not None:
            offers.append({'id': f'{key[0]}#{tag}', 'record': name['folder'],
                           'report': lines[-1].strip()})
        available += 1
    return lines, available, undeclared, held, unrecorded


def passed_pulls(issues: dict, status: dict, pulls: list[dict], names: tuple[str, ...],
                 repository: str) -> list[tuple[dict, str, str]]:
    """Each open pull request whose test plan has passed, in number order, with the tag it delivers and the
    Status that keeps it from merging, if any: a task's into its epic base, and one titled with a delivery-unit
    kind's tag into the target of an open issue of that kind it delivers, which merges from In Review, when
    target_fault finds nothing against that target."""
    epics, kinded = {}, {}
    for key, issue in issues.items():
        parsed = tags(issue.get('title') or '')
        if parsed and parsed[1] and not parsed[2]:
            epics[(parsed[0], parsed[1])] = issue
        if (kind := kind_of(issue)) and issue['state'] == 'open':
            kinded.setdefault(kind, {})[key] = issue
    found = []
    for pull in sorted(pulls, key=lambda p: p['number']):
        if (pull.get('merged_at') or (pull.get('state') or 'open') != 'open'
                or not testplan.passed(pull.get('body') or '')):
            continue
        if kind := kind_of(pull):
            operations = interface(kind)
            held = [status.get(key) or 'off the board' for key, issue in kinded.get(kind, {}).items()
                    if operations.delivering_pulls([pull], key, issue)
                    and not target_fault(key, operations.target(issue), names, repository)[0]]
            if held:
                found.append((pull, operations.tag(pull), '' if 'In Review' in held else held[0]))
            continue
        matched = PR_REF.match(pull.get('title') or '')
        if not matched or (matched[1], matched[2]) not in epics:
            continue
        segment = re.fullmatch(rf'i{matched[1]}/e{matched[2]}/([^/]+)', (pull.get('base') or {}).get('ref') or '')
        if segment and segment[1] != RECORDS_BRANCH and (not names or segment[1] in names):
            found.append((pull, f'I{matched[1]}:E{matched[2]}', ''))
    return found


def merge_lines(passed: list[tuple[dict, str, str]], reviews: list[dict], project: str) -> tuple[list[str], list[str]]:
    """A merge line for each pull request of passed_pulls whose head has passed its review cycle, as
    review_records.cycle reads it, and is no draft, and a review line for each other, naming what it lacks."""
    merges, waiting = [], []
    for pull, tag, status in passed:
        read = cycle(pull, reviews, project=project)
        lacks = (read.problem if read.held else f'{read.problem}; review pass {read.due} is due' if read.problem
                 else 'its review has passed and its issue stands ' + status if status
                 else 'its review has passed and it is still a draft' if pull.get('draft') else '')
        named = f"#{pull['number']} {tag}: base {(pull.get('base') or {}).get('ref')}"
        (waiting if lacks else merges).append(f'  review {named}: {lacks}' if lacks else f'  merge {named}')
    return merges, waiting


def ordered_epics(board: Board) -> list[tuple[str, int]]:
    """The board's epics in Execution Order, as artifacts/work-priority.md states it."""
    parents = {}
    for parent, issue in sorted(board.issues.items()):
        parsed = tags(issue.get('title') or '')
        if not parsed or parsed[1:] != ('', ''):
            continue
        try:
            header, listed = board.table(parent)
        except Unreadable as error:
            board.unresolved.append(str(error))
            continue
        for entry in listed.values():
            child = linked_issue(id_cell(header, entry))
            if child in board.issues:
                parents.setdefault(child, parent)

    def order(key):
        parent = parents.get(key)
        initiative = tags(board.issues[key]['title'])[0]
        group = (parent[0], f'issue:{parent[1]:020d}') if parent else (key[0], f'initiative:{initiative}')
        return execution_key(board.issues[parent] if parent else None, board.issues[key], group, key)

    return sorted((key for key, issue in board.issues.items() if is_epic(issue)), key=order)


def given_issues(args: argparse.Namespace) -> tuple[dict, dict]:
    """The issues a run is given, by key, from --others and the board items, and each board issue's Status."""
    issues, status = {}, {}
    for path in args.others:
        given = json.loads(Path(path).read_text())
        issues[issue_key(given)] = given
    for item in records(args.items):
        content = item.get('content') or {}
        if item.get('content_type') != 'Issue' or not content.get('repository_url'):
            continue
        key = issue_key(content)
        issues[key] = content
        status[key] = status_of(item)
    return issues, status


def survey(args: argparse.Namespace) -> int:
    offers = []
    if args.dispatch_plan:
        Path(args.dispatch_plan).unlink(missing_ok=True)
    issues, status = given_issues(args)
    home = Counter(key[0] for key in issues).most_common(1)[0][0] if issues else ''
    prs = records(args.prs) if args.prs else []
    if args.prs:
        attach_links(prs, args.links)
    declared = long_lived_names(args.project) if args.project else None
    lived = declared.names if declared else ()
    repository = origin_repository(args.project) if declared else ''
    if declared:
        print(f'source: {declared.source}')
    given = [ref.strip() for ref in (args.bases or '').split(',') if ref.strip()]
    epics: dict[str, dict[str, tuple[str, int]]] = {}
    for key, issue in issues.items():
        parsed = tags(issue.get('title') or '')
        if parsed and parsed[1] and not parsed[2]:
            epics.setdefault(parsed[0], {})[f'E{parsed[1]}'] = key
    sources = declarations(issues)
    board = Board(issues, [], home, prs, Outputs(args.project, sources), load_records(args.agent_reviews))

    when = args.date or day.today().isoformat()
    available = held = waiting = unreadable = undeclared = invalid = 0
    for key in ordered_epics(board):
        issue = issues[key]
        if not is_epic(issue) or status.get(key) not in STARTED:
            continue
        initiative, epic, _ = tags(issue['title'])
        try:
            header, body, state, detail = epic_state(board, key, epics.get(initiative, {}))
        except Unreadable as exc:
            board.unresolved.append(str(exc))
            continue
        print(f'{label(key, home)} {status[key]}: [I{initiative}:E{epic}]')
        lanes, problems = read_lanes(issue.get('body') or '')
        malformed = {problem.partition(':')[0] for problem in problems}
        for problem in problems:
            print(f'  invalid I{initiative}:E{epic}:{problem}')
        for unit in units(header, body, state):
            states = {state[task] for task in unit}
            first = unit[0]
            tag = ident_tag(initiative, epic, first)
            ids = '+'.join(unit)
            lane, finding = check_unit(unit, lanes)
            invalid_lane = bool(malformed.intersection(unit))
            if not invalid_lane and finding:
                print(f'  invalid I{initiative}:E{epic}:{ids}: {finding}')
                invalid_lane = True
            invalid += invalid_lane
            if states <= {'done', 'running'}:
                continue
            if 'unresolvable' in states:
                for task in unit:
                    if state[task] == 'unresolvable':
                        print(f'  unresolvable I{initiative}:E{epic}:{task}: '
                              f'{detail[task]["cause"]} cannot resolve')
                        unreadable += 1
                continue
            if 'held' in states:
                for task in unit:
                    if state[task] == 'held':
                        print(f'  hold I{initiative}:E{epic}:{task}: {detail[task]["held"]}')
                        held += 1
                continue
            if states != {'free'}:
                reason = (board.prerequisite_wait(key) if 'prerequisite' in states
                          else f'depends on {detail[first]["depends"]}' if state[first] == 'blocked'
                          else 'joined task ' + ', '.join(f'{t} {state[t]}' for t in unit if state[t] != 'free'))
                print(f'  blocked I{initiative}:E{epic}:{ids}: {reason}')
                waiting += 1
                continue
            if invalid_lane:
                continue
            if not admits(lane, args.lane):
                continue
            refs = [((p.get('base') or {}).get('ref') or '') for p in prs] + given
            offered = epic_bases(refs, initiative, epic, lived)
            bases, pushed, alone, missing = changed_bases(unit, detail, offered, args.engineering)
            if missing:
                for why in missing:
                    print(f'  undeclared I{initiative}:E{epic}:{why}')
                undeclared += len(missing)
                continue
            name = names(tag, detail[first]['description'], detail[first]['issue'] or key[1], when)
            coverage = ', '.join(dict.fromkeys(c for task in unit
                                               for c in CRITERION.findall(detail[task]['coverage'])))
            own = declared_for(sources, prs, initiative)
            if own is None:
                print(f'  unresolvable I{initiative}:E{epic}:{ids}: its initiative I{initiative} is given neither on '
                      'the board nor with --others while its pull requests use an initiative branch, so its '
                      'initiative branches are unread')
                unreadable += 1
                continue
            if lacking := uncarried(board, key, bases, args.project):
                print(f'  blocked I{initiative}:E{epic}:{ids}: {lacking}')
                waiting += 1
                continue
            where = branch_lines(name['branch'], bases, pushed, alone, own)
            lane_name = lane_label(lane)
            report = (f'unit I{initiative}:E{epic}:{ids}: {lane_name}, coverage {coverage or "none"}, '
                      f'record {name["folder"]}, {where}')
            print(f'  {report}')
            offers.append({'id': f'{key[0]}#I{initiative}:E{epic}:{ids}',
                           'record': name['folder'], 'report': report})
            available += 1
    lines, found, unnamed, holding, unrecorded = kind_units(
        issues, status, prs, home, when, lived, repository, offers)
    for line in lines:
        print(line)
    available += found
    held += holding
    undeclared += unnamed
    for line in dict.fromkeys(board.outputs.lines):
        print(f'  output {line}')
    merging, unpassed = merge_lines(passed_pulls(issues, status, prs, lived, repository), board.reviews, args.project)
    for line in merging + unpassed:
        print(line)
    for note in dict.fromkeys(board.unresolved):
        print(f'  unresolved: {note}')
    print(f'  available: {available}, held: {held}, blocked: {waiting}, '
          f'unresolvable: {unreadable}, undeclared: {undeclared}, merge: {len(merging)}, review: {len(unpassed)}, '
          f'unrecorded: {unrecorded}, invalid: {invalid}')
    if args.dispatch_plan:
        Path(args.dispatch_plan).write_text(json.dumps(offers, indent=2) + '\n')
    return 1 if unreadable or undeclared or invalid else 0


def uncarried(board: Board, key: Key, bases: list[str], project: str) -> str:
    """The first of the epic's bases a unit changes that lacks one of its Prerequisite Heads, as
    artifacts/delivery-branches.md states them, read in the project checkout, or '' when each holds them."""
    reviews = board.prerequisite_reviews(key, whole=True)
    for base in bases:
        for review in reviews:
            for ref, sha in carried(key[0], base, [review]).items():
                merge = review.get('merge_commit_sha') if review.get('merged_at') else None
                if all(git(project, 'merge-base', '--is-ancestor', commit or '', f'{REMOTE}/{base}').returncode
                       for commit in (sha, merge)):
                    return f'{base} lacks its prerequisite base {ref} at {(sha or "no commit")[:12]}'
    return ''


def place(args: argparse.Namespace) -> int:
    """Render the Status calls a dispatch settles, within the DISPATCH jurisdiction, and a draft line for
    each epic review that waits for others to merge."""
    field = StatusField(args.fields, args.out, STATUSES)
    wanted: dict[int, str] = {}
    for given, status in ((args.progress, 'In Progress'), (args.review, 'In Review')):
        for number in (n.strip() for n in (given or '').split(',') if n.strip()):
            wanted[int(number)] = status
    on_board = {issue['number']: (key, item_id, held, issue)
                for key, item_id, held, issue in board_items(args.items)}
    absent = sorted(set(wanted) - set(on_board))
    if absent:
        sys.exit('not on the board: ' + ', '.join(f'#{n}' for n in absent))
    reviews = load_records(args.agent_reviews)
    prs = records(args.prs) if args.prs else []
    issues = given_issues(args)[0]
    declared = declarations(issues)
    board = Board(issues, [], '', prs, Outputs(branches=declared), reviews)
    drafts = []
    for number, status in wanted.items():
        if status == 'In Review':
            epic = on_board[number][3]
            initiative = (tags(epic['title']) or ('',))[0]
            own = declared_for(declared, prs, initiative) if is_epic(epic) else {}
            if own is None:
                sys.exit(f'#{number}: its initiative I{initiative} is given neither on the board nor with --others '
                         'while its pull requests use an initiative branch, so its merge target is unread; '
                         'handoff blocked')
            if problem := board.review_problem(on_board[number][0]):
                sys.exit(f'#{number}: {problem}; handoff blocked')
            if waits := board.awaited_reviews(on_board[number][0]):
                drafts.append((number, waits))
    home = Counter(key[0] for key, _, _, _ in on_board.values()).most_common(1)[0][0]
    changes = Changes(DISPATCH, args.board, field, args.assignee, ' (the board matches the dispatch)')
    for number in sorted(wanted):
        key, item_id, held, issue = on_board[number]
        changes.place(key, f"{label(key, home)} {issue['title']}", issue,
                      held, field.settle(wanted[number]), item_id, home)
    return changes.report(notes=[
        f"  draft #{number}: its review waits for {', '.join(label((pr_repo(p), p['number']), home) for p in waits)}"
        for number, waits in drafts])


def base_url(header: list[str], body: list[list[str]], given: str | None) -> str:
    """The planning records' URL: --records, or the record a row id already links."""
    for r in body:
        for href in hrefs(id_cell(header, r)):
            found = RECORD.match(href.rsplit('/', 1)[0] + '/') if href.endswith('.md') else RECORD.match(href)
            if found:
                return found[1].rstrip('/')
    if not given:
        sys.exit('--records is required: no row id links a planning record')
    return given.rstrip('/')


def whole_units(header: list[str], data: list[list[str]], wanted: list[str]) -> list[list[str]]:
    """The units the wanted tasks make, refusing a unit the call names only part of."""
    every = {row_id(id_cell(header, r)): '' for r in data if row_id(id_cell(header, r))}
    found = []
    for unit in units(header, data, every):
        named = [task for task in unit if task in wanted]
        if not named:
            continue
        if left := [task for task in unit if task not in wanted]:
            sys.exit(f"{', '.join(named)}: joined with {', '.join(left)}, which the call leaves out; "
                     'a unit is held and released whole')
        found.append(unit)
    return found


def artifact_links(text: str) -> str:
    """The Artifact cells from the planning README's Artifacts table."""
    _, sections = split_sections('\n'.join(rendered_markdown_lines(text)))
    artifacts = next((lines for heading, lines in sections if heading == 'Artifacts'), [])
    for index, line in enumerate(artifacts[:-1]):
        header = cells(line)
        if not line.startswith('|') or header[0] != 'Artifact':
            continue
        separator = artifacts[index + 1]
        columns = cells(separator)
        if (not separator.startswith('|') or len(header) != len(columns)
                or not all(re.fullmatch(r':?-+:?', column) for column in columns)):
            continue
        rows = []
        for row in artifacts[index + 2:]:
            if not row.startswith('|'):
                break
            rows.append(cells(row)[0])
        return '\n'.join(rows)
    return ''


def record_file(checkout: str, folder: str, task: str) -> str:
    """Why the record the folder URL names, in the checkout, cannot be linked for the task, or ''."""
    found = FOLDER.search(folder)
    if not found:
        return f'{folder} names no path in the records checkout'
    record = Path(checkout) / found[1]
    item = record / f'{task.lower()}.md'
    readme = record / 'README.md'
    _, problems = read_inventory(item)
    if problems:
        return '\n'.join(problems)
    try:
        if not S_ISREG(readme.stat().st_mode):
            return f'the README of {found[1]} is unreadable (expected a regular Markdown file)'
        text = readme.read_text(encoding='utf-8')
    except FileNotFoundError:
        text = ''
    except (OSError, UnicodeError) as error:
        return f'the README of {found[1]} is unreadable ({error})'
    rows = artifact_links(text)
    for name in (item.name, inventory_path(item).name):
        if not (linked_record(rows, name) or linked_record(rows, f'./{name}')):
            return f'the README of {found[1]} does not link {name}'
    return ''


def edit(args: argparse.Namespace) -> int:
    issue = json.loads(Path(args.epic).read_text())
    parsed = tags(issue.get('title') or '')
    if not parsed or not parsed[1] or parsed[2]:
        sys.exit(f"title has no [Ixx:Eyy] prefix: {issue.get('title')}")
    initiative, epic, _ = parsed
    body = (issue.get('body') or '').replace('\r\n', '\n')
    preamble, sections = split_sections(body)
    lines, start, end, grid = table(sections)
    if grid is None:
        raise Unreadable('the body has no Work Breakdown section')
    header, data = grid[0], grid[2:]
    when = args.date or day.today().isoformat()
    at = header.index('Task') if 'Task' in header else 0
    wanted = [t.strip() for t in (args.reserve or args.release).split(',') if t.strip()]
    by_task = {row_id(id_cell(header, r)): r for r in data if row_id(id_cell(header, r))}
    for task in wanted:
        if task not in by_task:
            sys.exit(f'[I{initiative}:E{epic}] has no row {task}')
        if in_flight(id_cell(header, by_task[task])):
            sys.exit(f'{task}: its id links a pull request or a commit')
    if args.release and not args.engineering:
        sys.exit('--release needs --engineering, the checkout holding the planning records')
    if args.reserve:
        if not args.items:
            sys.exit('--reserve needs --items, the board items holding the epic Status')
        on_board = {key: status for key, _item, status, _content in board_items(args.items)}
        standing = on_board.get(issue_key(issue), 'not on the board')
        if standing not in STARTED:
            sys.exit(f"#{issue['number']} [I{initiative}:E{epic}] is {standing or 'without a Status'}; "
                     'Work Units in artifacts/delivery-plan.md admits no unit of it')
    folder_url = base_url(header, data, args.records) if args.reserve else ''
    changed = []
    for unit in whole_units(header, data, wanted):
        if args.reserve:
            for task in unit:
                if held := reservation(id_cell(header, by_task[task])):
                    sys.exit(f'{task}: already held by {held}')
            first = by_task[unit[0]]
            ident = id_cell(header, first)
            found = ISSUE_URL.search(next((href for href in hrefs(ident) if ISSUE_URL.search(href)), ''))
            ref = int(found[1]) if found else issue['number']
            name = names(ident_tag(initiative, epic, unit[0]),
                         cell(header, first, 'Description').split(' →', 1)[0].strip(), ref, when)
            url = f'{folder_url}/{name["folder"]}/'
            for task in unit:
                by_task[task][at] = f'[{task}]({url})'
                changed.append(f'{task} → {url}')
        else:
            for task in unit:
                held = reservation(id_cell(header, by_task[task]))
                if not held:
                    sys.exit(f'{task}: its id links no planning folder')
                if problem := record_file(args.engineering, held, task):
                    sys.exit(f'{task}: {problem}')
                by_task[task][at] = f'[{task}]({held.rstrip("/")}/{task.lower()}.md)'
                changed.append(f'{task} released from {held}')
    lines[start + 2:end] = [row(r) for r in data]
    Path(args.fix).write_text(join_sections(preamble, sections))
    action = 'reserved' if args.reserve else 'released'
    print(f"#{issue['number']} [I{initiative}:E{epic}]")
    for note in changed:
        print(f'  {action}: {note}')
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--items', help='the board items with their Status, which a reservation also reads')
    parser.add_argument('--prs', help='pull requests as JSON lines')
    parser.add_argument('--links', help='the closing issue references those pull requests hold')
    parser.add_argument('--others', nargs='*', default=[], help='issues the rows depend on that are off the board')
    parser.add_argument('--epic', help='the epic whose row is reserved or released')
    parser.add_argument('--reserve', help='task ids to hold, e.g. W01,W02')
    parser.add_argument('--release', help='task ids to free, e.g. W01')
    parser.add_argument('--records', help='the URL of the planning records folder')
    parser.add_argument('--lane', help='offer the requested decimal lane and unlaned units, or all free units if omitted')
    parser.add_argument('--date', help='the day the record is opened, today by default')
    parser.add_argument('--project', default='', help='any checkout of the repository whose tooling branch states the long-lived branches in config/branches')
    parser.add_argument('--engineering', default='', help='the checkout holding the planning records each free row or released row links')
    parser.add_argument('--bases', default='', help='epic bases, comma-separated, e.g. i07/e00/main,i07/e00/workflows')
    parser.add_argument('--progress', help='issues to set In Progress, e.g. 637,943')
    parser.add_argument('--review', help='epics to set In Review, e.g. 943')
    parser.add_argument('--agent-reviews', help='published agent review records as a JSON list')
    parser.add_argument('--board', help='the board, e.g. users/{owner}/projectsV2/9')
    parser.add_argument('--fields', help="the board's fields")
    parser.add_argument('--out', help='directory for the Status body files')
    parser.add_argument('--assignee', help='the user assigned to every issue from Ready on')
    parser.add_argument('--fix', help='write the body here')
    parser.add_argument('--dispatch-plan', help='write the admitted units as JSON for dispatch batching')
    args = parser.parse_args()
    if args.lane is not None and not is_index(args.lane):
        parser.error('--lane must be a bare decimal index')
    actions = [name for name in ('reserve', 'release') if getattr(args, name)]
    if len(actions) > 1:
        sys.exit('--reserve and --release are one at a time')
    if args.epic or actions:
        if not (args.epic and actions and args.fix):
            sys.exit('--epic, one of --reserve or --release, and --fix go together')
        return edit(args)
    if not args.items:
        sys.exit('--items is required')
    if args.progress or args.review:
        for name in ('board', 'fields', 'out', 'assignee'):
            if not getattr(args, name):
                sys.exit(f'--{name} is required with --progress or --review')
        return place(args)
    if args.prs and not args.links:
        sys.exit('--prs needs --links, which holds the issue each pull request links')
    return survey(args)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Unreadable as unreadable:
        sys.exit(str(unreadable))
