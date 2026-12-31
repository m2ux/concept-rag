"""Decide which initiatives and epics on a theme board are Ready or In Progress, and where each
issue of a delivery-unit kind stands.

Usage:
  python3 board-queue.py --items items.json --prs prs.json --links links.json --agent-reviews reviews.json
      --project . --board users/{owner}/projectsV2/9 --fields fields.json --out board/ --assignee m2ux [--others issue-750.json ...]
      [--unplanned 12 ...]

items.json is the board's items with the Status field, as board.py reads them. prs.json is as
sync.py reads it, and links.json the closing issue references those pull requests hold, as Fetch
Pull Request Issue Links writes them. fields.json is the board's fields. An issue the rows depend on that is not on
the board is given with --others. reviews.json is the published agent review records a kind's board_status
and a prerequisite epic's handoff read, as review_records.py loads them. --project is the checkout a kind's
board_status reads a head that only took its base in from.

--unplanned names an initiative the user left with no priority.

The moves and printed lines are the Fields of artifacts/board-queue.md, and each line is one row of
its Report Lines. Activity is read through board.py. The calls are rendered by statuses.py within
the QUEUE jurisdiction. Printed: the gh call for each Status and assignee change, each report line,
and each unresolved issue reference. Ready units carry their task-table lane, read from the supplied
issue bodies through lanes.read_lanes. Lane reports leave placement and assignee calls independent.
It exits 1 for invalid lane assignments or where an unresolvable dependency stopped it placing a row.

An issue of a kind kinds.py registers, selected by the tag its title opens with, stands where its
kind's board_status places it, outside every priority set; nothing waits on it and it waits on
nothing.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from review_records import load_records
from board import READY_UNDER, Board, Resolution, delivers, epic_state, linked_issue, rows, units
from title_tags import is_initiative, tags
from lanes import check_unit, label as lane_label, read_lanes
from priority import rank
from body_text import Unreadable, cell, criteria_met, id_cell, row_id
from kinds import OFF_BOARD, interface, kind_of
from statuses import PLACED, QUEUE, Changes, Jurisdiction, StatusField, board_items, label
from issue_records import PULL_REF, attach_links, issue_key, records


def pending(prs: list[dict], tag: str, epics: set[str], repos: set[str]) -> list[str]:
    """Open delivery pull requests naming an epic the initiative lists, by its Eyy number, in its
    repository or an epic's."""
    found = []
    for pr in prs:
        if not any(delivers(pr, tag, epic) for epic in epics):
            continue
        home = PULL_REF.search(pr.get('html_url') or '')
        if home and home[1].lower() not in repos:
            continue
        found.append(pr.get('html_url') or pr['title'])
    return found


def epic_rows(board: Board, key: tuple[str, int], why: str) -> list[tuple[str, tuple[str, int] | None, str]]:
    """An initiative's epic rows: row id, issue key, Depends on cell."""
    try:
        header, body = rows(board.issues[key])
    except Unreadable as exc:
        board.unresolved.append(f'{why}: {exc}')
        return []
    return [(row_id(ident), linked_issue(ident), cell(header, row, 'Depends on'))
            for row in body if (ident := id_cell(header, row))]


def handed_off(issue: dict, held: str | None) -> bool:
    """Whether an epic is past the queue: In Review, Done, closed, or open with every criterion
    ticked, which board.py places In Review or holds In Progress until its agent review passes."""
    return held in ('In Review', 'Done') or issue['state'] != 'open' or criteria_met(issue)


def active(board: Board, key: tuple[str, int], why: str) -> bool:
    """Whether an open epic has work under way, as Board.active reads it."""
    try:
        return board.active(key)
    except Unreadable as exc:
        board.unresolved.append(f'{why}: {exc}')
        return False


class Queue:
    def __init__(self, issues: dict, status: dict, prs: list[dict], reviews: list[dict], home: str,
                 unplanned: set, project: str):
        self.issues = issues
        self.status = status
        self.prs = prs
        self.reviews = reviews
        self.project = project
        self.home = home
        self.unplanned = unplanned
        self.shelved: set = set()
        self.waiting: set = set()
        self.board = Board(issues, [], home, prs, reviews=reviews)
        self.wanted: dict = {}
        self.unresolvable: list[str] = []
        self.removed: set = set()
        self.notes: list[str] = []
        self.children: dict = {}
        self.parents: dict = {}
        self.invalid_lanes = False

    def line(self, key: tuple[str, int]) -> str:
        return f"{label(key, self.home)} {self.issues[key]['title']}"

    def place(self, key: tuple[str, int], new: str) -> None:
        if self.status.get(key) != new:
            self.wanted[key] = new

    def load(self, key: tuple[str, int]) -> list[tuple[str, tuple[str, int], str]]:
        if key in self.children:
            return self.children[key]
        rows_of = []
        epics: dict[str, tuple[str, int]] = {}
        for row_name, epic_key, depends in epic_rows(self.board, key, self.line(key)):
            if epic_key is None or epic_key not in self.issues:
                self.board.unresolved.append(f'{self.line(key)} {row_name}: its issue is not given')
                continue
            if epic_key not in self.status:
                self.board.unresolved.append(f'{self.line(key)} {row_name}: its issue is not on the board')
                continue
            epics[row_name.split(':')[0]] = epic_key
            rows_of.append((row_name, epic_key, depends))
            self.parents[epic_key] = key
        self.children[key] = (rows_of, epics)
        return self.children[key]

    def repos(self, key: tuple[str, int]) -> set[str]:
        rows_of, _ = self.load(key)
        return {key[0].lower(), *(epic[0].lower() for _, epic, _ in rows_of)}

    def activate(self, key: tuple[str, int]) -> None:
        """Place one Ready or In Progress initiative's epics, as Epic Status in
        artifacts/board-queue.md states, and add its next line."""
        rows_of, epics = self.load(key)
        candidates, running = [], []
        for row_name, epic_key, depends in rows_of:
            if handed_off(self.issues[epic_key], held := self.status.get(epic_key)):
                continue
            why = f'{self.line(key)} {row_name}'
            if active(self.board, epic_key, why):
                self.place(epic_key, 'In Progress')
                running.append(epic_key)
            elif (answer := self.board.startable(key, epic_key, depends, epics, why)) is Resolution.MET:
                candidates.append(epic_key)
            elif answer is Resolution.UNRESOLVABLE:
                self.unresolvable.append(why)
                continue
            elif held in ('Ready', 'In Progress'):
                self.place(epic_key, 'Backlog')
        if key in self.waiting:
            return
        ranked = {epic_key: rank(self.issues[epic_key]) for epic_key in (*candidates, *running)}
        top = max((found for found in ranked.values() if found is not None), default=None)
        for epic_key in candidates:
            self.place(epic_key, 'Ready' if ranked[epic_key] is not None and ranked[epic_key] == top
                       else 'Backlog')
        if names := self.ready_names(key):
            self.notes.append(f"  next {self.line(key)}: {', '.join(names)}")

    def park(self) -> None:
        """A Ready epic whose initiative ends neither Ready nor In Progress goes Backlog. Of an
        initiative waiting on its epics' work, an epic not handed off is In Progress while active and
        Backlog otherwise."""
        for key, (rows_of, _epics) in self.children.items():
            waiting = key in self.waiting
            if not waiting and self.wanted.get(key, self.status.get(key)) in READY_UNDER:
                continue
            for row_name, epic_key, _depends in rows_of:
                held = self.wanted.get(epic_key, self.status.get(epic_key))
                if handed_off(self.issues[epic_key], held):
                    continue
                if waiting:
                    busy = active(self.board, epic_key, f'{self.line(key)} {row_name}')
                    self.place(epic_key, 'In Progress' if busy else 'Backlog')
                elif held == 'Ready':
                    self.place(epic_key, 'Backlog')

    def shelve(self, key: tuple[str, int]) -> None:
        """The initiative and its unstarted epics return to Backlog, and a closed epic keeps the
        Status it holds. An epic with work under way or In Review is named on a reconcile line,
        and the initiative and its epics stay where they stand until the user reconciles it."""
        self.shelved.add(key)
        rows_of, _ = self.load(key)
        unstarted, engaged = [], []
        for row_name, epic_key, _depends in rows_of:
            held = self.status.get(epic_key)
            if self.issues[epic_key]['state'] != 'open' or held == 'Done':
                continue
            if held == 'In Review':
                engaged.append(f'{row_name} (In Review)')
            elif criteria_met(self.issues[epic_key]):
                engaged.append(f'{row_name} (awaiting review)')
            elif active(self.board, epic_key, f'{self.line(key)} {row_name}'):
                engaged.append(f'{row_name} (work under way)')
            else:
                unstarted.append(epic_key)
        if engaged:
            self.notes.append(f"  reconcile {self.line(key)}: {', '.join(engaged)}")
            return
        self.place(key, 'Backlog')
        for epic_key in unstarted:
            self.place(epic_key, 'Backlog')

    def pulls(self, key: tuple[str, int]) -> list[str]:
        listed = {row_name.split(':')[0][1:] for row_name, _epic, _depends
                  in epic_rows(self.board, key, self.line(key))}
        return pending(self.prs, tags(self.issues[key]['title'])[0], listed, self.repos(key))

    def holding(self, key: tuple[str, int]) -> list[str]:
        """What holds an initiative In Progress, as board.py raises it: the open delivery pull requests
        naming an epic it lists, and each open listed epic In Review, awaiting its agent review, or
        holding a session's row with no such pull request."""
        found = []
        if urls := self.pulls(key):
            found.append(f"open pull request {', '.join(urls)}")
        tag = tags(self.issues[key]['title'])[0]
        rows_of, _ = self.load(key)
        for row_name, epic_key, _depends in rows_of:
            if self.issues[epic_key]['state'] != 'open':
                continue
            epic = row_name.split(':')[0][1:]
            if self.status.get(epic_key) == 'In Review':
                found.append(f'{row_name} In Review')
            elif criteria_met(self.issues[epic_key]):
                found.append(f'{row_name} awaiting review')
            elif (not pending(self.prs, tag, {epic}, self.repos(key))
                  and active(self.board, epic_key, f'{self.line(key)} {row_name}')):
                found.append(f'{row_name} held by a session')
        return found

    def wait(self, key: tuple[str, int]) -> bool:
        """Whether an initiative In Progress waits on what holds it, with a wait line naming it."""
        if self.wanted.get(key, self.status.get(key)) != 'In Progress' or not (found := self.holding(key)):
            return False
        self.waiting.add(key)
        self.notes.append(f"  wait {self.line(key)}: {'; '.join(found)}")
        return True

    def ready_names(self, key: tuple[str, int]) -> list[str]:
        rows_of, _epics = self.load(key)
        return [row_name for row_name, epic_key, _depends in rows_of
                if self.wanted.get(epic_key, self.status.get(epic_key)) == 'Ready']

    def unranked(self) -> None:
        """Add the rank lines, as Report Lines in artifacts/board-queue.md states."""
        for key, (rows_of, _epics) in sorted(self.children.items()):
            names = [row_name for row_name, epic_key, _depends in rows_of
                     if not handed_off(self.issues[epic_key], self.status.get(epic_key))
                     and rank(self.issues[epic_key]) is None]
            if names:
                self.notes.append(f"  rank {self.line(key)}: {', '.join(names)}")

    def order(self, keys: list[tuple[str, int]]) -> None:
        """The initiatives the user maps when the board has no priority, less those confirmed unplanned.

        A board whose every open initiative is confirmed unplanned has no order to decide.
        """
        found = [key for key in keys if self.status.get(key) not in ('Done', 'In Review')]
        pending = [key for key in found if key not in self.unplanned]
        if found and not pending:
            return
        body = ', '.join(self.line(key) for key in sorted(pending)) or 'none'
        self.notes.append(f'  order: {body}')

    def ready_units(self) -> None:
        """Report free joined units and their raw task-table lanes after queue placement."""
        for key, parent in sorted(self.parents.items()):
            if self.wanted.get(key, self.status.get(key)) not in ('Ready', 'In Progress'):
                continue
            issue = self.issues[key]
            parsed = tags(issue['title'])
            if issue['state'] != 'open' or not parsed or not parsed[1]:
                continue
            _, epics = self.load(parent)
            try:
                header, body, state, _ = epic_state(self.board, key, epics)
            except Unreadable as exc:
                self.board.unresolved.append(str(exc))
                continue
            lanes, problems = read_lanes(issue.get('body') or '')
            malformed = {problem.partition(':')[0] for problem in problems}
            prefix = f'I{parsed[0]}:E{parsed[1]}'
            for problem in problems:
                self.notes.append(f'  invalid {prefix}:{problem}')
                self.invalid_lanes = True
            for unit in units(header, body, state):
                if not unit or any(state[task] != 'free' for task in unit):
                    continue
                if malformed.intersection(unit):
                    continue
                lane, finding = check_unit(unit, lanes)
                if finding:
                    self.notes.append(f'  invalid {prefix}:{"+".join(unit)}: {finding}')
                    self.invalid_lanes = True
                    continue
                lane_name = lane_label(lane)
                self.notes.append(f'  unit {prefix}:{"+".join(unit)}: {lane_name}')

    def place_sets(self, keys: list[tuple[str, int]]) -> None:
        """The highest number runs together. The next number waits in Ready together."""
        labelled = [key for key in keys if rank(self.issues[key]) is not None
                    and self.status.get(key) not in ('Done', 'In Review') and key not in self.shelved]
        if not labelled:
            return
        levels = sorted({rank(self.issues[key]) for key in labelled}, reverse=True)
        active = [key for key in labelled if rank(self.issues[key]) == levels[0]]
        nxt = [key for key in labelled if len(levels) > 1 and rank(self.issues[key]) == levels[1]]
        rest = [key for key in labelled if key not in active and key not in nxt]

        for key in active:
            self.place(key, 'In Progress')
            self.activate(key)
        for key in nxt:
            if not self.wait(key):
                self.place(key, 'Ready')
            self.activate(key)
        for key in rest:
            if self.wait(key):
                continue
            if self.wanted.get(key, self.status.get(key)) in ('In Progress', 'Ready'):
                self.shelve(key)

    def kinded(self) -> None:
        """Place each issue of a delivery-unit kind on the board where its kind's board_status puts it."""
        for key, issue in self.issues.items():
            if (kind := kind_of(issue)) is None or key not in self.status:
                continue
            operations = interface(kind)
            wanted = operations.board_status(issue, self.status.get(key),
                                             operations.delivering_pulls(self.prs, key, issue), self.reviews,
                                             self.project)
            if wanted == OFF_BOARD:
                self.removed.add(key)
            else:
                self.place(key, wanted)

    def decide(self) -> None:
        self.kinded()
        open_initiatives = [key for key, issue in self.issues.items()
                            if is_initiative(issue) and issue['state'] == 'open' and key in self.status]
        for key in open_initiatives:
            self.load(key)
        for key in open_initiatives:
            if rank(self.issues[key]) is None and self.status.get(key) == 'Ready':
                self.shelve(key)
        in_progress = [key for key in open_initiatives if self.status.get(key) == 'In Progress']
        for key in in_progress:
            if key not in self.unplanned or rank(self.issues[key]) is not None:
                continue
            if not self.wait(key):
                self.shelve(key)
        labelled = [key for key in open_initiatives if rank(self.issues[key]) is not None]
        if not labelled:
            self.order(open_initiatives)
            self.park()
            self.unranked()
            return
        for key in in_progress:
            if rank(self.issues[key]) is not None or key in self.unplanned:
                continue
            self.notes.append(f'  ask {self.line(key)}: priority')
        self.place_sets(open_initiatives)
        self.park()
        self.unranked()


def named_keys(specs: list[str], issues: dict, status: dict, flag: str) -> set:
    """Issues named to a repeatable flag, as a number or owner/repo#number."""
    found = set()
    for spec in specs:
        if '#' in spec:
            repo, number = spec.rsplit('#', 1)
            key = (repo, int(number))
            if key not in issues:
                sys.exit(f'--{flag} {spec} is not on the board')
            found.add(key)
            continue
        matches = [key for key in issues if key in status and key[1] == int(spec)]
        if len(matches) != 1:
            sys.exit(f'--{flag} {spec} matches {len(matches)} issues')
        found.add(matches[0])
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--items')
    parser.add_argument('--prs')
    parser.add_argument('--links')
    parser.add_argument('--agent-reviews')
    parser.add_argument('--project')
    parser.add_argument('--board')
    parser.add_argument('--fields')
    parser.add_argument('--out')
    parser.add_argument('--assignee')
    parser.add_argument('--others', nargs='*', default=[])
    parser.add_argument('--unplanned', action='append', default=[])
    args = parser.parse_args()
    for name in ('items', 'prs', 'links', 'agent_reviews', 'project', 'board', 'fields', 'out', 'assignee'):
        if not getattr(args, name):
            sys.exit(f"--{name.replace('_', '-')} is required")

    issues = {}
    for path in args.others:
        given = json.loads(Path(path).read_text())
        issues[issue_key(given)] = given
    status, item_ids = {}, {}
    for key, item_id, held, content in board_items(args.items):
        issues[key] = content
        status[key] = held
        item_ids[key] = item_id
    home = Counter(key[0] for key in issues).most_common(1)[0][0] if issues else ''
    prs = records(args.prs)
    attach_links(prs, args.links)
    queue = Queue(issues, status, prs, load_records(args.agent_reviews), home,
                  named_keys(args.unplanned, issues, status, 'unplanned'), args.project)
    queue.decide()
    queue.ready_units()

    field = StatusField(args.fields, args.out, PLACED)
    changes = Changes(QUEUE, args.board, field, args.assignee, ' (the queue is current)')
    governed = [key for key, issue in issues.items()
                if key in status and (is_initiative(issue) or kind_of(issue) or key in queue.parents)]
    for key in sorted(governed):
        if key in queue.removed:
            changes.place(key, queue.line(key), issues[key], status.get(key), None, item_ids[key], home)
            continue
        new = field.settle(queue.wanted.get(key))
        if new is None:
            changes.current += 1
            continue
        changes.place(key, queue.line(key), issues[key], status.get(key), new, item_ids[key], home)
    asking = any(note.strip().startswith(('order', 'ask')) for note in queue.notes)
    printed = changes.report(notes=queue.notes, unresolved=queue.board.unresolved,
                             asking=asking or bool(queue.unresolvable))
    return 1 if queue.unresolvable or queue.invalid_lanes else printed


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (Unreadable, Jurisdiction) as refused:
        sys.exit(str(refused))
