"""Bring an initiative's theme board up to date with its issues.

Usage:
  python3 board.py issue-936.json --epics issue-943.json ... --tasks issue-637.json ... --prs prs.json
      --links links.json --board users/{owner}/projectsV2/9 --fields fields.json --items items.json
      --out board/ --assignee m2ux
      [--others issue-750.json ...]

Issue files are as `gh api repos/{owner}/{repo}/issues/943` returns them, and prs.json as sync.py
reads it. links.json holds the closing issue references GitHub holds for those pull requests, as
Fetch Pull Request Issue Links writes them, and is where the issue a pull request links is read.
A board's fields and items are as the REST API returns them concatenated:
  gh api --paginate "users/{owner}/projectsV2/9/fields?per_page=100" > fields.json
  gh api --paginate "users/{owner}/projectsV2/9/items?per_page=100&fields=<Status field id>" > items.json
An organization's board is under orgs/{owner} in place of users/{owner}.

The board covers the initiative, every epic its Work Breakdown links, and each task issue whose
title names a task of those epics or whose issue an epic row links, in whichever repository each
lives. An issue is known by its repository and number, so an epic another repository holds is tracked like one of the initiative's own, and two
repositories' issues of one number stay apart. Every item on the board whose issue is closed
other than as completed is removed, whether or not those bodies cite it. Each issue's Status, first
match wins:
  Done         closed as completed
  (removed)    closed any other way
  In Review    an open initiative whose criteria are all ticked; an epic with ticked criteria and
               current agent review
  In Progress  a task issue an open pull request, draft or ready, delivers: its title names the
               epic by the initiative's row id, and its Development field links the issue; a task
               whose row links the planning record a session holds it with; an active epic with a
               criterion unticked; an initiative an epic its table lists holds In Review or In
               Progress
  Ready        a task whose epic is Ready or In Progress, whose every dependency is delivered,
               and that has no Open Questions
  (unchanged)  a task gated on a dependency entry that cannot resolve
  Backlog      a task otherwise
An open epic is active when a task row links the planning record a session holds it with, or an
open pull request whose title names the epic is not the epic's integration pull request. A
delivered row is not activity. An inactive epic keeps Ready or Backlog, and In Progress or In
Review becomes Backlog; one not yet on the board is added at Backlog. An initiative no listed
epic holds In Progress or In Review keeps the Status it holds, In Review becoming In Progress,
and one not yet on the board is added at Backlog: Advance mode places and lowers initiatives.
An epic that has left the initiative's table is not read.

Only an initiative, an epic or an issue of a delivery-unit kind stands In Review. A task issue is In
Progress while its pull request is open, and Done once that pull request merges into the epic base
and the issue closes as completed. An open initiative is In Review when every acceptance criterion is ticked. An epic also
requires current published agent review evidence from --agent-reviews, its own and that of each unmerged
epic it is built on; a missing or failing review holds it In Progress.

The board's Status field offers Backlog, Ready, In Progress and Done, and In Review optionally;
statuses.py holds the field, the option body files and the fallback for an option the board lacks.

A dependency within an epic is delivered when its task row is, or its issue is closed as completed. A dependency on another epic's task is met when that row is delivered and each output it delivered is available on its declared branch, as Outputs verifies; the producer epic's other rows and its closure gate nothing. It gates the row naming it and leaves its siblings free. board.py reads no checkout, so an output in the consumer's own repository is unverified here, and a task naming its row stays in Backlog until its session holds it; a pull-request output another repository holds is available once it has reached its long-lived branch, directly or through the initiative branch its initiative declares and that branch's later initiative review, or, for a consumer of the producer's initiative, once it has reached that initiative branch. An epic starts once
every prerequisite epic its initiative row names is completed or admitted early by the initiative's Epic start: line,
as Epic Start in artifacts/epic.md states, and Task Start there states when a task of it can. A task row is
delivered when a linked pull request has merged, or its id links a commit and no pull request. A row that links a task
issue and no pull request is delivered when that issue is closed as completed. An open pull request
does not deliver the task. A linked entry names the issue its link names, in whichever repository,
whatever its text. An unlinked #750 names an issue in the repository of the issue whose row cites
it. An entry naming no row and linking no issue, naming an issue not given (another initiative's
epic, #750) or naming a row an epic does not carry cannot resolve. So does a #750 entry whose link
names no issue, or names another issue of the repository holding the row. The entry is named, the
task it gates keeps the Status it holds, and the run exits 1. Give the missing issue with --others
to resolve it. An issue outside the initiative's repository prints as owner/repo#number.

Each open epic's review pull request that does not link the epic's issue, and each of its bases holding
merged work with no review pull request, is unresolved, and the run exits 1. A base is read from its form,
i07/e00/<branch>, since the run is given no checkout to read the declared long-lived branches in.

An issue from Ready on is assigned to the --assignee user, and one in Backlog has no assignee.

Printed: the gh call for each issue to add, item to remove, Status to set and assignee to add or
remove, which statuses.py renders within the DELIVERY jurisdiction. Run the calls, fetch the issues
and items again and re-run: the board is current when nothing is left to do.
"""
import argparse
import json
import re
import sys
from collections.abc import Iterable
from enum import Enum
from pathlib import Path
from typing import NamedTuple

from body_text import (LINK, TICK, Unreadable, cell, criteria_met, done_mark, hrefs, id_cell, open_questions,
                       reservation, row_id, split_sections, table)
from epic_reviews import epic_check, integrations, unlinked_reviews, unreviewed_bases
from epic_start import MERGED, start
from initiative_branch import branches, declarations, declared_for, epic_base, landing, merge_target, ref_initiative, repositories
from review_cycle import Reviews
from statuses import DELIVERY, STATUSES, Changes, Jurisdiction, StatusField, board_items, label
from title_tags import PR_REF, is_epic, is_initiative, tags
from tooling import RECORDS_BRANCH, git
from issue_records import Key, attach_links, checks_problem, issue_done, issue_key, links_issue, pr_repo, records

TASK = re.compile(r'W\d\d')
ISSUE_URL = re.compile(r'/issues/(\d+)/?(?:[#?].*)?$')
WORK_ITEM = re.compile(r'/blob/[^/]+/(.+\.md)$')
ISSUE_REF = re.compile(r'github\.com/([^/]+/[^/]+)/issues/(\d+)/?(?:[#?].*)?$')
RANGE = re.compile(r'^W(\d\d)[–-]W(\d\d)$')
TASK_REF = re.compile(r'(?:^|:)(W\d\d)$')
OWN_TASK = re.compile(r'W\d\d')  # a row of the table holding the cell
REPO_OF = re.compile(r'github\.com/([^/]+/[^/]+)/(?:pull|commit)/')
REMOTE = 'origin'
UNPLACED, RETAINED = 'unplaced', 'retained'
READY_UNDER = ('Ready', 'In Progress')  # a parent Status under which a child can be Ready


def load(paths: list[str]) -> dict[Key, dict]:
    return {issue_key(i): i for i in (json.loads(Path(p).read_text()) for p in paths)}


def rows(issue: dict) -> tuple[list[str], list[list[str]]]:
    _, sections = split_sections((issue.get('body') or '').replace('\r\n', '\n'))
    _, _, _, grid = table(sections)
    return (grid[0], grid[2:]) if grid else ([], [])


def repo_of(url: str) -> str:
    """The owner/repo a pull request or commit URL names, or empty."""
    found = REPO_OF.search(url)
    return found[1] if found else ''


def issue_url(url: str) -> Key | None:
    found = ISSUE_REF.search(url)
    return (found[1], int(found[2])) if found else None


def linked_issue(cell: str) -> Key | None:
    link = LINK.fullmatch(cell)
    return issue_url(link[2]) if link else None


def delivers(pr: dict, tag: str, epic: str) -> bool:
    """Whether an open pull request carries task work to epic Ixx:Eyy: its title names the epic, and its
    head is none of the epic's bases, whatever its base, as epic.md's In flight finding reads it."""
    ref = PR_REF.match(pr.get('title') or '')
    return (pr.get('state') == 'open' and bool(ref) and ref.groups() == (tag, epic)
            and not epic_base((pr.get('head') or {}).get('ref') or '', tag, epic))


class Resolution(Enum):
    """How far a Depends on entry resolves. MET is delivered and UNMET is waiting on delivery that
    can still arrive. UNRESOLVABLE is a permanent condition: nothing the plan does next makes the
    entry readable, so a caller gating a row on it reports the entry rather than holding the row."""
    MET = 'met'
    UNMET = 'unmet'
    UNRESOLVABLE = 'unresolvable'


RESOLUTIONS = (Resolution.MET, Resolution.UNMET, Resolution.UNRESOLVABLE)
UNRESOLVABLE = 'cannot resolve'


def weakest(answers: Iterable[Resolution]) -> Resolution:
    """The least resolved of the answers, every one of them read, so each unresolvable entry of a
    cell is reported rather than only the first."""
    found = Resolution.MET
    for answer in answers:
        if RESOLUTIONS.index(answer) > RESOLUTIONS.index(found):
            found = answer
    return found


class Output(NamedTuple):
    """One output a delivered producer row carries: the delivery naming it, the repository holding
    it, its commit, the long-lived branch it lands on, and the pull request delivering it. The branch
    is the planning-records branch for a linked commit, and empty for a pull request merged into a
    ref that is neither an epic base, an initiative branch nor a long-lived branch, such as a task branch."""
    delivery: str
    repo: str
    identity: str
    branch: str
    pull: dict | None = None


def off_route(pull: dict) -> str:
    base = (pull.get('base') or {}).get('ref') or ''
    return f'it merged into {base}, which is neither an epic base, an initiative branch nor a long-lived branch'


def merge_commit(pull: dict) -> str:
    """The commit a merged pull request made on its base, whatever its merge method, and empty for any other."""
    return (pull.get('merge_commit_sha') or '') if pull.get('merged_at') else ''


def holds(project: str, revision: str, commits: Iterable[str | None]) -> str:
    """The first of commits that revision holds, as Held Work in artifacts/delivery-branches.md states,
    or empty when it holds none. An empty or unknown commit is not held."""
    return next((commit for commit in commits if commit
                 and git(project, 'merge-base', '--is-ancestor', commit, revision).returncode == 0), '')


class Outputs:
    """Whether an output a producer row delivered is available on its declared branch, read in
    the repository project locates.

    It is available when its commit is an ancestor of the consumer epic's base on the output's
    long-lived branch, as the remote holds it, or, while the consumer has no base there, of the
    initiative branch its initiative declares for that long-lived branch, else of that branch.
    It is also available when that branch holds the merge commit of a pull request that carried the
    producer's base on after it, as a squash merge leaves. A linked commit is available on the remote
    planning-records branch, which has no epic base. A merge into the producer's own base alone is not
    availability. Every reading is recorded in lines, naming the producer row, the output, the consumer
    commit and the answer. An output with no commit, one the checkout holds neither itself nor a merge
    carrying it, one merged into a branch that is neither an epic base, an initiative branch nor a
    long-lived branch, such as a task branch, or a reading with no project is unverified, and leaves the
    row unmet."""

    def __init__(self, project: str = '', branches: dict[str, dict[str, str]] | None = None):
        """branches maps each initiative number, such as 07, to the initiative branches it declares, by
        long-lived branch, as initiative_branch.declarations reads them; an initiative it lacks declares none."""
        self.project = project
        self.branches = branches or {}
        self.lines: list[str] = []

    def commit(self, revision: str) -> str:
        done = git(self.project, 'rev-parse', '--verify', '--quiet', revision + '^{commit}')
        return done.stdout.strip() if done.returncode == 0 else ''

    def consumer(self, prefix: str, branch: str) -> list[tuple[str, str]]:
        """The (revision, commit) an output on branch is read against. Planning records use the
        remote branch directly; product outputs use the consumer's base when it exists, then the
        initiative branch its initiative declares for branch."""
        target = merge_target(f'{prefix}/{branch}', self.branches.get(ref_initiative(prefix), {})) if prefix else branch
        names = ([f'{REMOTE}/{prefix}/{branch}'] + ([f'{REMOTE}/{target}'] if target != branch else [])
                 if prefix and branch != RECORDS_BRANCH else [])
        for revision in names + [f'{REMOTE}/{branch}']:
            if found := self.commit(revision):
                return [(revision, found)]
        return []

    def read(self, output: Output, prefix: str, why: str, carriers: dict[str, str] | None = None) -> Resolution:
        """Whether output is available to the consumer whose branch prefix, such as i07/e01, is
        prefix, empty for an initiative. carriers maps the merge commit of each pull request that carried
        it on, as Board.carriers finds them, to that pull request's name."""
        carriers = carriers or {}
        named = f'{why}: {output.delivery}'
        if not self.project:
            self.lines.append(f'{named} unverified: no checkout to read it in')
            return Resolution.UNMET
        if not output.identity:
            self.lines.append(f'{named} unverified: it records no merge commit')
            return Resolution.UNMET
        if not any(self.commit(commit) for commit in (output.identity, *carriers)):
            self.lines.append(f'{named} unverified: {output.identity[:12]} is not in the checkout')
            return Resolution.UNMET
        if output.pull is not None and not output.branch:
            self.lines.append(f'{named} {output.identity[:12]} unverified: {off_route(output.pull)}')
            return Resolution.UNMET
        targets = self.consumer(prefix, output.branch)
        if not targets:
            place = output.branch if output.branch == RECORDS_BRANCH else '/'.join(
                part for part in (prefix, output.branch) if part)
            self.lines.append(f'{named} {output.identity[:12]} unverified: {REMOTE}/{place} resolves to no commit')
            return Resolution.UNMET
        held = [(revision, found, commit) for revision, found in targets
                if (commit := holds(self.project, found, (output.identity, *carriers)))]
        revision, found, commit = (held or [(*targets[0], '')])[0]
        self.lines.append(f"{named} {output.identity[:12]} {'available' if held else 'absent'} "
                          f'at {revision} {found[:12]}' + (f' by {carriers[commit]}' if commit in carriers else ''))
        return Resolution.MET if held else Resolution.UNMET


class Board:
    def __init__(self, issues: dict[Key, dict], unresolved: list[str], home: str, prs: list[dict] | None = None,
                 outputs: Outputs | None = None, reviews: Reviews | None = None):
        """reviews is the published reviews an unmerged prerequisite is read against."""
        self.issues = issues
        self.outputs = outputs or Outputs(branches=declarations(issues))
        self.unresolved = unresolved
        self.home = home
        self.pulls = {p['html_url']: p for p in prs or []}
        self.reviews = reviews or Reviews()
        self.tables: dict[Key, tuple[list[str], dict[str, list[str]]]] = {}

    def table(self, key: Key) -> tuple[list[str], dict[str, list[str]]]:
        """An issue's Work Breakdown header, and its rows by id."""
        if key not in self.tables:
            header, body = rows(self.issues[key])
            self.tables[key] = header, {i: r for r in body if (i := row_id(id_cell(header, r)))}
        return self.tables[key]

    def tasks(self, key: Key) -> tuple[list[str], dict[str, list[str]]]:
        """An epic's task table, empty for one not given, or, naming why, for one that cannot be read."""
        try:
            return self.table(key) if key in self.issues else ([], {})
        except Unreadable as exc:
            self.unresolved.append(f'{label(key, self.home)}: {exc}')
            return [], {}

    def active(self, key: Key) -> bool:
        """Whether an epic has work under way: a task row linking the planning record a session
        holds it with, or an open pull request delivering to it. Raises Unreadable for a table
        that cannot be read."""
        header, tasks = self.table(key)
        if any(reservation(id_cell(header, r)) for r in tasks.values()):
            return True
        ref = PR_REF.match(self.issues[key].get('title') or '')
        return bool(ref) and any(delivers(p, *ref.groups()) for p in self.pulls.values())

    def row_delivered(self, key: Key, task: str, why: str) -> Resolution:
        try:
            header, found = self.table(key)
        except Unreadable as exc:
            self.unresolved.append(f'{why}: {UNRESOLVABLE} {task}: {exc}')
            return Resolution.UNRESOLVABLE
        r = found.get(task)
        if r is None:
            self.unresolved.append(f'{why}: {UNRESOLVABLE} {task}: {label(key, self.home)} has no such row')
            return Resolution.UNRESOLVABLE
        ident = id_cell(header, r)
        pulls = commits = merged = False
        for found in LINK.finditer(ident):
            if '/commit/' in found[2]:
                commits = True
            elif '/pull/' in found[2]:
                pulls = True
                pr = self.pulls.get(found[2])
                if pr is None:
                    self.unresolved.append(f'{why}: {found[2]} is not in --prs')
                elif pr.get('merged_at'):
                    merged = True
        if merged or (commits and not pulls):
            return Resolution.MET
        if pulls:
            return Resolution.UNMET
        issue = linked_issue(ident)
        if issue is None:
            return Resolution.UNMET
        return self.issue_delivered(issue, why)

    def delivered_outputs(self, key: Key, task: str) -> list[Output]:
        """The outputs a delivered row carries: the merge commit of each merged pull request it
        links, on the long-lived branch its base names, and each linked commit on the
        planning-records branch."""
        header, found = self.table(key)
        outputs = []
        for link in LINK.finditer(id_cell(header, found[task])):
            href = link[2]
            repo = repo_of(href)
            if '/commit/' in href:
                outputs.append(Output(href, repo, href.rstrip('/').rsplit('/', 1)[-1], RECORDS_BRANCH))
            elif (pr := self.pulls.get(href)) and pr.get('merged_at'):
                base = (pr.get('base') or {}).get('ref') or ''
                outputs.append(Output(label((repo, pr['number']), self.home), repo,
                                      pr.get('merge_commit_sha') or '', landing(base), pr))
        return outputs

    def merges(self, repo: str, head: str, into: str, since: str) -> list[dict]:
        """The pull requests of repo that merged branch head into branch into at or after since, oldest first."""
        return sorted((p for p in self.pulls.values()
                       if repo_of(p['html_url']) == repo
                       and (p.get('head') or {}).get('ref') == head
                       and (p.get('base') or {}).get('ref') == into
                       and (p.get('merged_at') or '') >= since), key=lambda p: p['merged_at'])

    def initiative_branch(self, output: Output) -> str:
        """The initiative branch a pull-request output reaches its long-lived branch through: the one its
        initiative declares, or, for an initiative that declares none or is not given, the
        i<NN>/<long-lived> its base merged into after it. Empty where there is none."""
        base = (output.pull.get('base') or {}).get('ref') or ''
        if not epic_base(base):
            return ''
        target = merge_target(base, self.outputs.branches.get(ref_initiative(base), {}))
        if target != output.branch:
            return target
        formed = f'i{ref_initiative(base)}/{output.branch}'
        return formed if self.merges(output.repo, base, formed, output.pull['merged_at']) else ''

    def carriers(self, output: Output) -> dict[str, str]:
        """The merge commit and name of each pull request that carried a product output on from the branch it
        merged into, after it merged there: into its long-lived branch, or through its initiative_branch."""
        if output.pull is None or not output.branch:
            return {}
        base = (output.pull.get('base') or {}).get('ref') or ''
        since, through = output.pull['merged_at'], self.initiative_branch(output)
        onward = self.merges(output.repo, base, output.branch, since)
        if through and (carried := self.merges(output.repo, base, through, since)):
            onward += carried + self.merges(output.repo, through, output.branch, carried[0]['merged_at'])
        return {merge_commit(p): label((output.repo, p['number']), self.home) for p in onward if merge_commit(p)}

    def integrated(self, output: Output, why: str, initiative: str = '') -> Resolution:
        """Whether a pull-request output another repository holds has reached the branch the consumer
        integrates through: delivered to its long-lived branch, or carried there by a later integration of
        the producer's base; or, where the output has an initiative_branch, carried into it by a later
        integration and then to the long-lived branch by an initiative review merged after that; or, for a
        consumer whose initiative, numbered initiative, is the producer's and declares that branch, carried
        into it alone. A direct commit needs a checkout of its repository to verify its ancestry on the
        planning-records branch."""
        named = f'{why}: {output.delivery}'
        if output.pull is None:
            self.outputs.lines.append(f'{named} unverified: {output.repo} {output.branch} '
                                      'needs a checkout to verify its commit')
            return Resolution.UNMET
        if not output.branch:
            self.outputs.lines.append(f'{named} unverified: {off_route(output.pull)}')
            return Resolution.UNMET
        base = (output.pull.get('base') or {}).get('ref') or ''
        if base == output.branch:
            self.outputs.lines.append(f'{named} available on {output.repo} {output.branch}')
            return Resolution.MET
        producer = ref_initiative(base)
        declared = self.initiative_branch(output)
        own = producer == initiative and declared in self.outputs.branches.get(producer, {}).values()

        def available(pull: dict, into: str, through: str = '') -> Resolution:
            self.outputs.lines.append(f'{named} available on {output.repo} {into} by '
                                      f"{label((output.repo, pull['number']), self.home)}"
                                      + (f' through {through}' if through else ''))
            return Resolution.MET

        since = output.pull['merged_at']
        if direct := self.merges(output.repo, base, output.branch, since):
            return available(direct[0], output.branch)
        carried = self.merges(output.repo, base, declared, since) if declared else []
        if own and carried:
            return available(carried[0], declared)
        if carried and (review := self.merges(output.repo, declared, output.branch, carried[0]['merged_at'])):
            return available(review[0], output.branch, declared)
        waiting = (f'{base} has not merged into {declared}' if own or (declared and not carried)
                   else f'{declared} has not merged into {output.branch}' if declared
                   else f'{base} has not merged into {output.branch}')
        self.outputs.lines.append(f'{named} absent: {output.repo} {waiting} since')
        return Resolution.UNMET

    def outputs_available(self, key: Key, task: str, home: Key, producer: str, why: str) -> Resolution:
        """Whether every output a delivered row of another epic carries is available to the row
        naming it: on the planning-records branch for a linked commit, at the consumer's base for
        a product output, and where integrated finds it for a pull request another repository holds.
        producer is the entry as written."""
        outputs = [output._replace(delivery=f'{producer} {output.delivery}')
                   for output in self.delivered_outputs(key, task)]
        if not outputs:
            self.outputs.lines.append(f'{why}: {producer} unverified: it links no merged delivery or commit')
            return Resolution.UNMET
        found = tags(self.issues.get(home, {}).get('title') or '')
        prefix = f'i{found[0]}/e{found[1]}' if found and found[1] else ''
        return weakest([self.outputs.read(output, prefix, why, self.carriers(output))
                        if output.repo.lower() == home[0].lower()
                        else self.integrated(output, why, found[0] if found else '') for output in outputs])

    def issue_delivered(self, key: Key, why: str) -> Resolution:
        if key not in self.issues:
            self.unresolved.append(f'{why}: {UNRESOLVABLE} {label(key, self.home)}: it is not given')
            return Resolution.UNRESOLVABLE
        return Resolution.MET if issue_done(self.issues[key]) else Resolution.UNMET

    def prerequisites(self, key: Key, whole: bool = False) -> set[Key]:
        """The epics this one can start from before they merge, as Epic Start and Task Start in artifacts/epic.md
        state: each its initiative row names, where the initiative declares an epic start, and, where that is
        MERGED and whole is not asked for, each its task rows name a task of. Each has this epic's merge
        target; one whose issue or initiative is not given is among them, its target unread."""
        found = set()
        for parent, issue in self.issues.items():
            if not is_initiative(issue) or not (declared := start(issue)):
                continue
            header, listed = self.table(parent)
            epics = {name: linked_issue(id_cell(header, r)) for name, r in listed.items()}
            for r in listed.values():
                if linked_issue(id_cell(header, r)) != key:
                    continue
                named = self.named_epics(cell(header, r, 'Depends on'), parent, epics)
                if declared == MERGED and not whole:
                    head, tasks = self.tasks(key)
                    named = named.union(*(self.named_epics(cell(head, task, 'Depends on'), key, epics, tasks=True)
                                          for task in tasks.values()))
                found |= {epic for epic in named if self.shares_target(epic, parent) is not False}
        return found - {key}

    def shares_target(self, epic: Key, initiative: Key) -> bool | None:
        """Whether the epic's bases merge into the branches those of the initiative's epics do, both
        initiatives declaring the same initiative branches, or None while the epic's initiative is not given."""
        given = self.issues.get(epic)
        own = (tags(given['title']) or ('',))[0] if given else ''
        if own not in self.outputs.branches:
            return None
        return self.outputs.branches[own] == branches(self.issues[initiative])

    def early_prerequisites(self, key: Key, whole: bool = False) -> set[Key]:
        """The unmerged epics this one is built on: each open epic of its prerequisites, and each of theirs."""
        found, queue = set(), [key]
        while queue:
            for named in self.prerequisites(queue.pop(), whole) - found - {key}:
                if not (named in self.issues and issue_done(self.issues[named])):
                    found.add(named)
                    queue.append(named)
        return found

    def named_epics(self, depends: str, home: Key, epics: dict[str, Key | None], tasks: bool = False) -> set[Key]:
        """The whole epics a Depends on cell of home's table names, or, for tasks, the epics it names a task
        of. epics maps the initiative's Eyy ids to their issues."""
        found = set()
        for entry in (e.strip() for e in depends.split(',') if e.strip()):
            link = LINK.fullmatch(entry)
            text = link[1] if link else entry
            if bool(TASK_REF.search(text)) is not tasks or OWN_TASK.fullmatch(text):
                continue
            number = re.fullmatch(r'#(\d+)', text)
            key = (issue_url(link[2]) if link else None) or (
                (home[0], int(number[1])) if number else epics.get(text.split(':')[0]))
            if key:
                found.add(key)
        return found

    def prerequisite_reviews(self, key: Key, whole: bool = False) -> list[dict]:
        """The open and merged integration pull requests of the epics this one is built on, and of the
        merged ones each of those names, or, for whole, of those reached through initiative rows alone."""
        early = self.early_prerequisites(key, whole)
        found = []
        for epic in sorted(early.union(*(self.prerequisites(e, whole) for e in {key, *early})) - {key}):
            found += self.reviews_of(epic)
        return found

    def awaited_reviews(self, key: Key) -> list[dict]:
        """The open reviews this epic's own waits for, as Awaited Reviews in artifacts/pull-request.md states."""
        return [p for p in self.prerequisite_reviews(key) if p['state'] == 'open']

    def record_gap(self, epics: set[Key]) -> str | None:
        """The first of epics whose issue or initiative the run was not given, or None."""
        for epic in sorted(epics):
            issue, named = self.issues.get(epic), label(epic, self.home)
            if issue is None:
                return f'prerequisite epic {named} is not given'
            if is_epic(issue) and tags(issue['title'])[0] not in self.outputs.branches:
                return f'the initiative of prerequisite epic {named} is not given'
        return None

    def evidence_gap(self, key: Key) -> str | None:
        """The first record of an unmerged epic this one is built on that the run was not given, or None. The
        review pull request of one whose criteria are all ticked is among them; any other may have none yet."""
        early = self.early_prerequisites(key)
        if gap := self.record_gap(early):
            return gap
        for epic in sorted(early):
            issue = self.issues[epic]
            if is_epic(issue) and criteria_met(issue) and not self.reviews_of(epic):
                return f'no review pull request of prerequisite epic {label(epic, self.home)} is given'
        return None

    def declared(self, epic: dict) -> dict[str, str] | None:
        """The initiative branches the epic's initiative declares, or None while they are unread, as
        initiative_branch.declared_for reads them."""
        return declared_for(self.outputs.branches, list(self.pulls.values()), tags(epic['title'])[0])

    def review_problem(self, key: Key) -> str | None:
        """Why the review evidence does not support the epic's handoff, or None: its own, then that of each
        epic it is built on whose review has not merged."""
        if problem := self.own_review_problem(key):
            return problem
        for epic in sorted(self.early_prerequisites(key)):
            merged = self.reviews_of(epic) and not self.open_reviews(epic)
            if is_epic(self.issues[epic]) and not merged and (problem := self.own_review_problem(epic)):
                return f'{label(epic, self.home)}, which it is built on: {problem}'
        return None

    def reviews_of(self, key: Key) -> list[dict]:
        """The epic's open and merged integration pull requests, none for an issue not given or that is no epic."""
        issue = self.issues.get(key)
        return (integrations(issue, list(self.pulls.values()), self.declared(issue) or {})
                if issue and is_epic(issue) else [])

    def open_reviews(self, key: Key) -> list[dict]:
        """Those of the epic's integration pull requests still open."""
        return [p for p in self.reviews_of(key) if p['state'] == 'open']

    def review_gaps(self, key: Key, changed: set[str]) -> list[str]:
        """Each review pull request of an open epic that does not link the epic's issue, and each of its bases
        holding merged work no review pull request carries, in the repositories its initiative changes, as
        initiative_branch.repositories reads them. A pull request elsewhere belongs to another initiative of
        the same number."""
        issue = self.issues[key]
        if issue['state'] != 'open' or not is_epic(issue):
            return []
        initiative, epic, _ = tags(issue['title'])
        prs = [p for p in self.pulls.values() if pr_repo(p).lower() in changed]
        named = label(key, self.home)
        return [f'{named}: review pull request {label((pr_repo(p), p["number"]), self.home)} does not link it'
                for p in unlinked_reviews(prs, initiative, epic, key)] + [
            f"{named}: {base if repo == self.home else f'{repo}:{base}'} holds merged work and has no review pull request"
            for repo, base in unreviewed_bases(prs, initiative, epic)]

    def finding_holds(self, key: Key) -> str:
        """The first open review of the epic whose agent review holds an open finding, and why, or empty. It holds each
        task needing one of the epic's, as Task Start in artifacts/epic.md states."""
        return next((f"{label((pr_repo(p), p['number']), self.home)} {why}" for p in self.open_reviews(key)
                     if (why := self.reviews.open_finding(p))), '')

    def own_review_problem(self, key: Key) -> str | None:
        """Why the epic's own review evidence does not support its handoff, or None, as epic_reviews.epic_check
        reads it."""
        issue = self.issues[key]
        if not is_epic(issue):
            return epic_check(issue, [], self.reviews, {})
        declared = self.declared(issue)
        if declared is None:
            return 'its initiative branches are unread'
        return self.evidence_gap(key) or epic_check(issue, list(self.pulls.values()), self.reviews, declared,
                                                     self.awaited_reviews(key))

    def handed_off(self, key: Key) -> bool:
        """Whether an open epic is handed off with its evidence passing, as Epic Start in artifacts/epic.md
        reads it: every criterion ticked, its own agent review current, and its head checks passing."""
        issue = self.issues.get(key)
        if not issue or issue['state'] != 'open' or not is_epic(issue) or not criteria_met(issue):
            return False
        return not self.own_review_problem(key) and not any(map(checks_problem, self.open_reviews(key)))

    def prerequisite_met(self, key: Key, home: Key, why: str) -> Resolution:
        """Whether an issue a Depends on cell of home's table names is delivered, or, where home is an
        initiative declaring an epic start, is an epic with the same merge target that start admits: handed off,
        as is every unmerged epic it is built on, or, for MERGED, as whole_epic_merged reads it."""
        answer = self.issue_delivered(key, why)
        table = self.issues.get(home)
        if (answer is not Resolution.UNMET or not table or not is_initiative(table)
                or not (declared := start(table))):
            return answer
        if not is_epic(self.issues[key]) or self.shares_target(key, home) is False:
            return answer
        built_on = {key, *self.early_prerequisites(key)}
        if gap := self.record_gap(built_on):
            self.unresolved.append(f'{why}: {UNRESOLVABLE} {label(key, self.home)}: {gap}')
            return Resolution.UNRESOLVABLE
        if declared == MERGED:
            return self.whole_epic_merged(key, why)
        return Resolution.MET if all(map(self.handed_off, built_on)) else answer

    def whole_epic_merged(self, key: Key, why: str) -> Resolution:
        """Whether every task row of an open epic is delivered, with a review pull request, whose head its
        dependents' bases are asked for, and no open finding on it."""
        _, tasks = self.tasks(key)
        if not tasks or self.issues[key]['state'] != 'open' or not self.reviews_of(key) or self.finding_holds(key):
            return Resolution.UNMET
        return weakest([self.row_delivered(key, task, why) for task in tasks])

    def prerequisite_wait(self, key: Key) -> str:
        """What an epic held by its prerequisites waits for: each that its initiative's epic start does not
        admit, else their completion."""
        if any(is_initiative(issue) and start(issue) == MERGED and self.lists(parent, key)
               for parent, issue in self.issues.items()):
            unmet = ('closed as not planned, or with a task not merged into its base, no review pull request, or an '
                     'agent review that holds an open finding or cannot be read')
            waits = [epic for epic in self.prerequisites(key, whole=True) if not issue_done(self.issues[epic])
                     and self.whole_epic_merged(epic, label(key, self.home)) is not Resolution.MET]
        else:
            unmet = 'neither completed nor handed off with its agent review and head checks passing'
            waits = [epic for epic in self.early_prerequisites(key) if not self.handed_off(epic)]
        named = ', '.join(label(epic, self.home) for epic in sorted(waits))
        return f'prerequisite epic {named} {unmet}' if waits else 'prerequisite epic not completed'

    def lists(self, initiative: Key, epic: Key) -> bool:
        """Whether a row of the initiative's table links the epic."""
        header, listed = self.table(initiative)
        return any(linked_issue(id_cell(header, r)) == epic for r in listed.values())

    def epic_prerequisites_met(self, key: Key, epics: dict[str, Key], why: str) -> Resolution:
        """Whether the whole epics an initiative row names as this one's prerequisites let it start, as
        prerequisite_met reads each. A row naming one task of another epic gates that row alone."""
        answers = []
        for parent, issue in self.issues.items():
            if not is_initiative(issue):
                continue
            header, listed = self.table(parent)
            for item in listed.values():
                if linked_issue(id_cell(header, item)) == key:
                    answers.append(self.met(cell(header, item, 'Depends on'), parent, epics, why))
        return weakest(answers)

    def startable(self, initiative: Key, epic: Key, depends: str, epics: dict[str, Key],
                  why: str) -> Resolution:
        """How far the delivery and planning prerequisites of one unstarted epic resolve: the epic
        is open with no Open Questions, and every entry of its initiative row's Depends on cell is
        met, as prerequisite_met reads each epic. An unresolvable gate is the row's own
        answer, so a caller leaves the epic where it stands."""
        issue = self.issues.get(epic)
        if issue is None or issue['state'] != 'open' or open_questions(issue):
            return Resolution.UNMET
        return weakest([self.met(depends, initiative, epics, why),
                        self.epic_prerequisites_met(epic, epics, why)])

    def referenced_epics(self, key: Key, epics: dict[str, Key]) -> set[Key]:
        """The epics this one's rows name: those its task rows name outside it, and those its
        initiative row names. epics maps the initiative's Eyy ids to their issues."""
        header, tasks = self.table(key)
        cells = [cell(header, task, 'Depends on') for task in tasks.values()]
        for parent, issue in self.issues.items():
            if not is_initiative(issue):
                continue
            head, listed = self.table(parent)
            cells += [cell(head, item, 'Depends on') for item in listed.values()
                      if linked_issue(id_cell(head, item)) == key]
        found = set()
        for entries in cells:
            for entry in (e.strip() for e in entries.split(',') if e.strip()):
                link = LINK.fullmatch(entry)
                text = link[1] if link else entry
                if re.fullmatch(r'W\d\d', text) or RANGE.fullmatch(text):
                    continue
                prerequisite = epics.get(text.split(':')[0]) or (issue_url(link[2]) if link else None)
                if prerequisite and prerequisite != key:
                    found.add(prerequisite)
        return found

    def met(self, cell: str, home: Key, epics: dict[str, Key], why: str) -> Resolution:
        """How far every dependency in a Depends on cell resolves. home is the issue whose table
        holds the row, and the repository an unlinked #750 is read against; a linked entry names the
        issue its link names. epics maps the initiative's Eyy ids to their issues. Every entry is
        read, so a cell carrying two that cannot resolve names both."""
        answers = []
        for entry in (e.strip() for e in cell.split(',') if e.strip()):
            link = LINK.fullmatch(entry)
            text, url = (link[1], link[2]) if link else (entry, '')
            found = issue_url(url)
            span = RANGE.match(text)
            task = TASK_REF.search(text)
            if span:
                answer = weakest([self.row_delivered(home, f'W{n:02d}', why)
                                  for n in range(int(span[1]), int(span[2]) + 1)])
            elif re.fullmatch(r'W\d\d', text):
                answer = self.row_delivered(home, text, why)
            elif re.fullmatch(r'#\d+', text):
                written = (home[0], int(text[1:]))
                if url and not found:
                    self.unresolved.append(f'{why}: {UNRESOLVABLE} {text}: its link names no issue')
                    answer = Resolution.UNRESOLVABLE
                elif found and found[0] == home[0] and found != written:
                    self.unresolved.append(f'{why}: {UNRESOLVABLE} {text}: its link names '
                                           f'{label(found, self.home)}')
                    answer = Resolution.UNRESOLVABLE
                else:
                    answer = self.prerequisite_met(found or written, home, why)
            else:
                key = found or epics.get(text.split(':')[0])
                if key is None:
                    self.unresolved.append(f'{why}: {UNRESOLVABLE} {text}: it names no row and links no issue')
                    answer = Resolution.UNRESOLVABLE
                elif task and key not in self.issues:
                    self.unresolved.append(f'{why}: {UNRESOLVABLE} {text}: {label(key, self.home)} is not given')
                    answer = Resolution.UNRESOLVABLE
                elif task:
                    answer = self.row_delivered(key, task[1], why)
                    if key != home and answer is Resolution.MET:
                        answer = self.outputs_available(key, task[1], home, text, why)
                    if (answer is Resolution.MET and (review := self.finding_holds(key))
                            and key in self.prerequisites(home)):
                        self.outputs.lines.append(f'{why}: {text} held: the agent review of {review}')
                        answer = Resolution.UNMET
                else:
                    answer = self.prerequisite_met(key, home, why)
            answers.append(answer)
        return weakest(answers)



def in_flight(ident: str) -> bool:
    """Whether the id links a pull request or a commit, which is work already under way."""
    return any('/pull/' in href or '/commit/' in href for href in hrefs(ident))

def joined(header: list[str], body: list[list[str]]) -> dict[str, set[str]]:
    """The tasks each row names in Joins, by task id."""
    found = {}
    for r in body:
        ident = id_cell(header, r)
        task = row_id(ident)
        if task:
            found[task] = set(TASK.findall(cell(header, r, 'Joins')))
    return found


def units(header: list[str], body: list[list[str]], state: dict[str, str]) -> list[list[str]]:
    """The rows grouped into units: tasks that name each other in Joins are one unit."""
    links = joined(header, body)
    seen, found = set(), []
    for task in links:
        if task in seen:
            continue
        unit, queue = [], [task]
        while queue:
            current = queue.pop(0)
            if current in seen or current not in state:
                continue
            seen.add(current)
            unit.append(current)
            queue += sorted(other for other in links.get(current, ())
                            if current in links.get(other, set()))
        found.append(sorted(unit))
    return found


def epic_state(board: Board, key: tuple[str, int], epics: dict[str, tuple[str, int]]) -> tuple:
    """Each row's state, its Description, its Coverage, and the issue its id links."""
    header, body = rows(board.issues[key])
    if not header:
        raise Unreadable(f'{label(key, board.home)} has no Work Breakdown table')
    state, detail = {}, {}
    prerequisites = board.epic_prerequisites_met(key, epics, label(key, board.home))
    for r in body:
        ident = id_cell(header, r)
        task = row_id(ident)
        if not task:
            continue
        held = reservation(ident)
        cause = ''
        if done_mark(cell(header, r, 'Done')) == TICK:
            state[task] = 'done'
        elif in_flight(ident):
            state[task] = 'running'
        elif held:
            state[task] = 'held'
        elif prerequisites is Resolution.UNRESOLVABLE:
            state[task] = 'unresolvable'
            cause = "its epic's prerequisite"
        elif (answer := board.met(cell(header, r, 'Depends on'), key, epics,
                                  f'{label(key, board.home)} {task}')) is Resolution.UNRESOLVABLE:
            state[task] = 'unresolvable'
            cause = cell(header, r, 'Depends on')
        elif prerequisites is Resolution.UNMET:
            state[task] = 'prerequisite'
        elif answer is Resolution.UNMET:
            state[task] = 'blocked'
        else:
            state[task] = 'free'
        found = ISSUE_URL.search(next((href for href in hrefs(ident) if ISSUE_URL.search(href)), ''))
        item = WORK_ITEM.search(next((href for href in hrefs(ident) if WORK_ITEM.search(href)), ''))
        detail[task] = {'description': cell(header, r, 'Description').split(' →', 1)[0].strip(),
                        'coverage': cell(header, r, 'Coverage'), 'held': held,
                        'issue': int(found[1]) if found else None,
                        'item': item[1] if item else '',
                        'cause': cause,
                        'depends': cell(header, r, 'Depends on')}
    return header, body, state, detail


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('initiative')
    parser.add_argument('--epics', nargs='*', default=[])
    parser.add_argument('--tasks', nargs='*', default=[])
    parser.add_argument('--others', nargs='*', default=[], help='issues outside the initiative its rows depend on')
    parser.add_argument('--prs', help='pull requests as JSON lines')
    parser.add_argument('--agent-reviews', help='the saved published reviews')
    parser.add_argument('--links', help='the closing issue references those pull requests hold')
    parser.add_argument('--board', help='the board path, e.g. users/m2ux/projectsV2/9')
    parser.add_argument('--fields', help="the board's fields")
    parser.add_argument('--items', help="the board's items, fetched with the Status field")
    parser.add_argument('--out', help='directory for the Status body files')
    parser.add_argument('--assignee', help='the user assigned to every issue from Ready on')
    args = parser.parse_args()
    for name in ('prs', 'links', 'board', 'fields', 'items', 'out', 'assignee'):
        if not getattr(args, name):
            sys.exit(f'--{name} is required')

    initiative = json.loads(Path(args.initiative).read_text())
    if not is_initiative(initiative):
        sys.exit(f"not an initiative: {initiative['title']}")
    tag = tags(initiative['title'])[0]
    root = issue_key(initiative)
    home = root[0]
    epics, tasks = load(args.epics), load(args.tasks)
    issues = {**load(args.others), **tasks, **epics, root: initiative}
    prs = records(args.prs)
    reviews = Reviews.load(args.agent_reviews)
    attach_links(prs, args.links)
    unresolved: list[str] = []
    unplaceable: list[str] = []
    review_blocked = False
    board = Board(issues, unresolved, home, prs, reviews=reviews)

    header, epic_rows = rows(initiative)
    epic_ids = {row_id(id_cell(header, r)): n for r in epic_rows if (n := linked_issue(id_cell(header, r)))}
    status: dict[Key, str | None] = {}
    task_epic: dict[Key, Key] = {}

    def pr_open(epic_key: str, cite: Key) -> bool:
        """Whether an open pull request, draft or ready, delivering to the epic links the issue."""
        return any(delivers(p, tag, epic_key) and links_issue(p, cite) for p in prs)

    for r in epic_rows:
        ident = id_cell(header, r)
        number = linked_issue(ident)
        if number is None or number not in epics:
            unresolved.append(row_id(ident) + ': its issue is not given with --epics')
            continue
        epic = epics[number]
        epic_key = row_id(ident)[1:]
        task_header, task_rows = board.table(number)
        for tid, tr in task_rows.items():
            ident = id_cell(task_header, tr)
            task_issue = linked_issue(ident)
            if task_issue is not None and task_issue not in tasks:
                unresolved.append(f'E{epic_key}:{tid}: task issue {label(task_issue, home)} is not given with --tasks')
                continue
            if task_issue is None:
                prefix = f'[I{tag}:E{epic_key}:{tid}]'
                found = [k for k, issue in tasks.items() if issue['title'].startswith(prefix)]
                if len(found) > 1:
                    unresolved.append(f'E{epic_key}:{tid}: {len(found)} task issues titled {prefix}')
                task_issue = found[0] if len(found) == 1 else None
            if task_issue is None:
                continue
            t = tasks[task_issue]
            if t['state'] == 'closed':
                status[task_issue] = 'Done' if issue_done(t) else None
            elif pr_open(epic_key, task_issue) or reservation(ident):
                status[task_issue] = 'In Progress'
            elif open_questions(t):
                status[task_issue] = 'Backlog'
            else:
                gates = weakest([board.epic_prerequisites_met(number, epic_ids, f'E{epic_key}:{tid}'),
                                 board.met(cell(task_header, tr, 'Depends on'), number, epic_ids,
                                           f'E{epic_key}:{tid}')])
                if gates is Resolution.UNRESOLVABLE:
                    unplaceable.append(f'E{epic_key}:{tid}')
                    continue
                status[task_issue] = 'Ready' if gates is Resolution.MET else 'Backlog'
            task_epic[task_issue] = number
        if epic['state'] == 'closed':
            status[number] = 'Done' if issue_done(epic) else None
        elif criteria_met(epic) and (gap := board.evidence_gap(number)):
            unresolved.append(f'{label(number, home)}: {gap}')
            unplaceable.append(label(number, home))
        elif criteria_met(epic):
            problem = board.review_problem(number)
            status[number] = 'In Progress' if problem else 'In Review'
            if problem:
                review_blocked = True
                unresolved.append(f'{label(number, home)}: {problem}; handoff blocked')
        elif board.active(number):
            status[number] = 'In Progress'
        else:
            status[number] = UNPLACED

    epic_status = [status.get(n) for n in epic_ids.values()]
    if initiative['state'] == 'closed':
        status[root] = 'Done' if issue_done(initiative) else None
    elif criteria_met(initiative):
        status[root] = 'In Review'
    elif any(s in ('In Review', 'In Progress') for s in epic_status):
        status[root] = 'In Progress'
    else:
        status[root] = RETAINED

    field = StatusField(args.fields, args.out, STATUSES)
    status = {k: field.settle(s) for k, s in status.items()}

    on_board = {}
    changed = repositories(initiative)
    gaps = [gap for key in epic_ids.values() if key in epics for gap in board.review_gaps(key, changed)]
    for key, item_id, held, content in board_items(args.items):
        on_board[key] = (item_id, held)
        if key not in status and content['state'] == 'closed' and not issue_done(content):
            issues.setdefault(key, content)
            status[key] = None

    for key, wanted in list(status.items()):
        if wanted not in (UNPLACED, RETAINED):
            continue
        held_status = on_board[key][1] if key in on_board else None
        if held_status in ('Ready', 'Backlog') or (wanted == RETAINED and held_status == 'In Progress'):
            status[key] = held_status
        elif wanted == RETAINED and held_status == 'In Review':
            status[key] = 'In Progress'
        else:
            status[key] = 'Backlog'
    for task_key, epic_key in task_epic.items():
        if status.get(task_key) == 'Ready' and status.get(epic_key) not in READY_UNDER:
            status[task_key] = 'Backlog'

    changes = Changes(DELIVERY, args.board, field, args.assignee, ' (the board is current)')
    for key, wanted in sorted(status.items()):
        item_id, held = on_board.get(key, (None, None))
        changes.place(key, f"{label(key, home)} {issues[key]['title']}", issues[key],
                      held, wanted, item_id, home)
    printed = changes.report(unresolved=unresolved + gaps, asking=bool(unplaceable))
    return 1 if unplaceable or review_blocked or gaps else printed


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (Unreadable, Jurisdiction) as refused:
        sys.exit(str(refused))
