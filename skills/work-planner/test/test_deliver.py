"""The work deliver.py finds available on a theme board, and the rows it reserves and releases;
deliver.py reaches each kind of work through the script registry and each shared rule through its
single home.
"""
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from fixtures import (SCRIPTS, WORK_ITEM, commit_branches, declared, git, hotfix, initiative_body, issue, item,
                      links, pr, run, tooling, url, write_inventory)
from published_reviews import Reviews, reviewed, saved
from test_agent_review import reviewed_pr

sys.path.insert(0, str(SCRIPTS))
import board  # noqa: E402
import title_tags  # noqa: E402
import deliver  # noqa: E402
import kinds  # noqa: E402
import priority  # noqa: E402
import issue_records  # noqa: E402

RECORDS = 'https://github.com/o/r/tree/engineering/artifacts/planning'
TODAY = '2026-10-06'
EVIDENCE = f'{RECORDS}/2026-10-06-943-checks/results.md#t1'
PLAN = ('## Test Plan\n\n'
        '| Test | Description | Coverage | Pass |\n| --- | --- | --- | --- |\n'
        f'| T1 | The check holds. | AC1 | [✓]({EVIDENCE}) |\n')


def epic_body(*rows: tuple[str, str, str, str]) -> str:
    """An epic body whose rows are (task id, description, depends on, joins)."""
    lines = ['## Work Breakdown', '', '| Task | Description | Coverage | Depends on | Joins | Lane | Done |',
             '| --- | --- | --- | --- | --- | --- | --- |']
    lines += [f'| {task} | {description} | AC1 | {depends} | {joins} | | |'
              for task, description, depends, joins in rows]
    return '\n'.join(lines + ['', '## Acceptance Criteria', '', '- [ ] **AC1.** Holds.', ''])


def epic(number: int, *rows: tuple[str, str, str, str], which: str = '07:E00') -> dict:
    return issue(number, f'[I{which}] Queue Plan: Work', body=epic_body(*rows))


def task(number: int, *criteria: bool, which: str = '07:E00:W01') -> dict:
    """A task issue whose acceptance criteria are ticked as given, AC1 ticked by default."""
    marks = criteria or (True,)
    lines = [f"- [{'x' if held else ' '}] **AC{n}.** Holds." for n, held in enumerate(marks, 1)]
    return issue(number, f'[I{which}] Queue Plan: Work',
                 body='\n'.join(['## Acceptance Criteria', '', *lines, '']))


def staged(*entries: tuple[dict, str]) -> list[dict]:
    items = []
    for n, (content, status) in enumerate(entries):
        content['id'] = 1000 + content['number']
        row = item(content, status)
        row['id'] = 100 + n
        items.append(row)
    return items


def survey(items: list[dict], prs: list[dict] | None = None, *args: str,
           held: tuple[dict, ...] = (), code: int = 0) -> str:
    """One survey of the board items and pull requests, whose heads have each passed their review unless args
    give the review records."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if '--agent-reviews' not in args:
            passed = [reviewed(p) for p in prs or [] if p.get('base')]
            (root / 'reviews.json').write_text(json.dumps(saved(passed)))
            args = (*args, '--agent-reviews', str(root / 'reviews.json'))
        items_path, prs_path = root / 'items.json', root / 'prs.json'
        links_path = root / 'links.json'
        items_path.write_text(json.dumps(items))
        prs_path.write_text('\n'.join(json.dumps(p) for p in prs or []))
        links_path.write_text(json.dumps(list(held)))
        done = run('deliver.py', '--items', str(items_path), '--prs', str(prs_path),
                   '--links', str(links_path), '--date', TODAY, *args)
        assert done.returncode == code, done.stdout + done.stderr
        return done.stdout


def planned(root: Path, *inventories: tuple[str, ...]) -> tuple[list[str], dict[str, str]]:
    """The --engineering arguments for each work item and its files, and row ids linking the items."""
    checkout = root / 'engineering'
    folder = checkout / 'artifacts' / 'planning' / 'record'
    folder.mkdir(parents=True)
    ids = {}
    for task, *files in inventories:
        item = folder / f'{task.lower()}.md'
        item.write_text(WORK_ITEM, encoding='utf-8')
        write_inventory(item, tuple(files))
        ids[task] = f'[{task}](https://github.com/o/r/blob/engineering/artifacts/planning/record/{item.name})'
    return ['--engineering', str(checkout)], ids


THREE_BASES = ('--bases', 'i07/e00/main,i07/e00/workflows,i07/e00/workspace')


def edit(body_issue: dict, *args: str, records: dict[str, dict[str, str | bytes]] | None = None,
         status: str | None = 'Ready', initial_output: str = '') -> tuple[str, str, int]:
    """Run an edit; records gives each planning folder's files, written to an engineering checkout
    passed as --engineering. A reservation reads the board items, where the epic stands at status,
    or is absent when status is None."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        path, fixed = root / 'issue.json', root / 'fixed.md'
        path.write_text(json.dumps(body_issue))
        if initial_output:
            fixed.write_text(initial_output)
        extra = []
        if '--reserve' in args:
            items_path = root / 'items.json'
            items_path.write_text(json.dumps(staged((dict(body_issue), status)) if status else []))
            extra = ['--items', str(items_path)]
        if records is not None:
            checkout = root / 'engineering'
            for folder, files in records.items():
                (checkout / 'artifacts' / 'planning' / folder).mkdir(parents=True)
                for name, text in files.items():
                    (checkout / 'artifacts' / 'planning' / folder / name).write_bytes(
                        text if isinstance(text, bytes) else text.encode('utf-8'))
            extra += ['--engineering', str(checkout)]
        done = run('deliver.py', '--epic', str(path), '--fix', str(fixed), '--date', TODAY, *args, *extra)
        return done.stdout + done.stderr, fixed.read_text() if fixed.exists() else '', done.returncode


def record(*tasks: str) -> dict[str, str]:
    """A planning folder's work items and inventories, with its README linking each file."""
    files = {}
    links = ['## Artifacts', '', '| Artifact | Description |', '| --- | --- |']
    for task in tasks:
        stem = task.lower()
        files[f'{stem}.md'] = WORK_ITEM
        files[f'{stem}.files.json'] = '["workspace:a.py"]'
        links.extend((f'| [{task} work item]({stem}.md) | Plan |',
                      f'| [{task} file inventory]({stem}.files.json) | Declared files |'))
    files['README.md'] = '\n'.join(links)
    return files


class Survey(unittest.TestCase):
    def test_free_row_of_a_started_epic_is_a_unit(self):
        output = survey(staged((epic(943, ('W01', 'Queue plan', '', '')), 'In Progress')))
        self.assertIn('unit I07:E00:W01: unlaned, coverage AC1, '
                      f'record {TODAY}-943-i07-e00-w01-queue-plan, '
                      'branch i07/e00/w01-queue-plan, worktree .worktrees/i07/e00/w01-queue-plan', output)
        self.assertIn('available: 1, held: 0, blocked: 0', output)

    def test_a_unit_names_its_epic_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = survey(staged((epic(943, ('W01', 'Queue plan', '', '')), 'In Progress')),
                            None, *declared(root, 'main'), '--bases', 'i07/e00/main,i07/e00/workspace')
        self.assertIn('branch i07/e00/w01-queue-plan, base i07/e00/main, '
                      'worktree .worktrees/i07/e00/w01-queue-plan', output)
        self.assertNotIn('workspace', output)

    def test_a_base_of_an_initiative_declaring_a_branch_is_cut_from_it(self):
        rows = initiative_body((f"[E00]({url('issues', 943)})", ''))
        for declaration, source in (('Branch: `i07/main`', ' from i07/main'), ('', '')):
            with self.subTest(declaration=declaration), tempfile.TemporaryDirectory() as tmp:
                parent = issue(936, '[I07] Queue Plan: Initiative',
                               body=f'## Overview\n\nOne merge.\n\n{declaration}\n\n{rows}')
                output = survey(staged((epic(943, ('W01', 'Queue plan', '', '')), 'In Progress'),
                                       (parent, 'In Progress')),
                                None, *declared(Path(tmp), 'main'), '--bases', 'i07/e00/main')
                self.assertIn(f'branch i07/e00/w01-queue-plan, base i07/e00/main{source}, '
                              'worktree .worktrees/i07/e00/w01-queue-plan', output)

    def test_a_unit_takes_a_branch_and_worktree_per_epic_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W01', 'main:src/plan.ts'), ('W02', 'workflows:corpus/plan.md'))
            body = epic(943, (ids['W01'], 'Queue plan', '', 'W02'), (ids['W02'], 'Queue corpus', '', 'W01'))
            output = survey(staged((body, 'In Progress')), None, *declared(root, 'main', 'workflows'),
                            *engineering, '--bases', 'i07/e00/workflows,i07/e00/main')
        self.assertIn(f'record {TODAY}-943-i07-e00-w01-queue-plan, '
                      'branch i07/e00/w01-queue-plan-main, base i07/e00/main, '
                      'worktree .worktrees/i07/e00/w01-queue-plan-main; '
                      'branch i07/e00/w01-queue-plan-workflows, base i07/e00/workflows, '
                      'worktree .worktrees/i07/e00/w01-queue-plan-workflows\n', output)

    def test_a_unit_takes_only_the_epic_bases_its_rows_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W01', 'workspace:skills/plan.py'))
            output = survey(staged((epic(943, (ids['W01'], 'Queue plan', '', '')), 'In Progress')),
                            None, *declared(root, 'main', 'workflows', 'workspace'), *engineering, *THREE_BASES)
        self.assertIn(f'record {TODAY}-943-i07-e00-w01-queue-plan, '
                      'branch i07/e00/w01-queue-plan, base i07/e00/workspace, '
                      'worktree .worktrees/i07/e00/w01-queue-plan\n', output)
        self.assertNotIn('i07/e00/main', output)
        self.assertNotIn('i07/e00/workflows', output)
        self.assertIn('available: 1', output)

    def test_a_row_declaring_several_files_on_one_base_takes_that_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W01', 'workspace:skills/plan.py', 'workspace:skills/test/test_plan.py'))
            output = survey(staged((epic(943, (ids['W01'], 'Queue plan', '', '')), 'In Progress')),
                            None, *declared(root, 'main', 'workflows', 'workspace'), *engineering, *THREE_BASES)
        self.assertIn('branch i07/e00/w01-queue-plan, base i07/e00/workspace, '
                      'worktree .worktrees/i07/e00/w01-queue-plan\n', output)
        self.assertNotIn('i07/e00/main', output)
        self.assertIn('available: 1, held: 0, blocked: 0, unresolvable: 0, undeclared: 0', output)

    def test_a_row_declaring_files_on_two_bases_routes_its_unit_to_both(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W01', 'main:src/plan.ts', 'workspace:skills/plan.py'))
            output = survey(staged((epic(943, (ids['W01'], 'Queue plan', '', '')), 'In Progress')),
                            None, *declared(root, 'main', 'workflows', 'workspace'), *engineering, *THREE_BASES)
        self.assertIn(f'record {TODAY}-943-i07-e00-w01-queue-plan, '
                      'branch i07/e00/w01-queue-plan-main, base i07/e00/main, '
                      'worktree .worktrees/i07/e00/w01-queue-plan-main; '
                      'branch i07/e00/w01-queue-plan-workspace, base i07/e00/workspace, '
                      'worktree .worktrees/i07/e00/w01-queue-plan-workspace\n', output)
        self.assertNotIn('i07/e00/workflows', output)

    def test_a_row_with_one_file_off_the_epic_bases_is_undeclared(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W01', 'workspace:skills/plan.py', 'docker:Dockerfile'))
            output = survey(staged((epic(943, (ids['W01'], 'Queue plan', '', '')), 'In Progress')),
                            None, *declared(root, 'main', 'workflows', 'workspace'), *engineering, *THREE_BASES,
                            code=1)
        self.assertIn('undeclared I07:E00:W01: file docker:Dockerfile names docker, which has no epic base',
                      output)
        self.assertNotIn('  unit ', output)

    def test_a_unit_of_several_bases_declaring_none_is_undeclared(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W02', 'skills/plan.py'), ('W03', 'docker:Dockerfile'))
            body = epic(943, (ids['W02'], 'Queue more', '', ''), (ids['W03'], 'Queue image', '', ''))
            output = survey(staged((body, 'In Progress')), None,
                            *declared(root, 'main', 'workflows', 'workspace'), *engineering, *THREE_BASES, code=1)
        self.assertIn('undeclared I07:E00:W02: file inventory', output)
        self.assertIn("w02.files.json: file 'skills/plan.py' is no branch:path entry", output)
        self.assertIn('undeclared I07:E00:W03: file docker:Dockerfile names docker, which has no epic base',
                      output)
        self.assertNotIn('  unit ', output)
        self.assertIn('available: 0, held: 0, blocked: 0, unresolvable: 0, undeclared: 2', output)

    def test_a_unit_of_one_base_declaring_none_is_undeclared(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W01', 'skills/plan.py'))
            output = survey(staged((epic(943, (ids['W01'], 'Queue plan', '', '')), 'In Progress')), None,
                            *declared(root, 'main'), *engineering, '--bases', 'i07/e00/main', code=1)
        self.assertIn('undeclared I07:E00:W01: file inventory', output)
        self.assertIn("w01.files.json: file 'skills/plan.py' is no branch:path entry", output)
        self.assertNotIn('  unit ', output)

    def test_a_work_item_with_no_inventory_blocks_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W01', 'workspace:skills/plan.py'))
            (Path(engineering[1]) / 'artifacts/planning/record/w01.files.json').unlink()
            output = survey(staged((epic(943, (ids['W01'], 'Queue plan', '', '')), 'In Progress')), None,
                            *engineering, *THREE_BASES, code=1)
        self.assertIn('undeclared I07:E00:W01: file inventory', output)
        self.assertIn('w01.files.json is missing', output)
        self.assertNotIn('  unit ', output)

    def test_an_unplanned_row_of_several_bases_takes_every_epic_base(self):
        rows_given = {'plain': ('W01', 'Queue plan', '', ''),
                      'task issue': ('[W01](https://github.com/o/r/issues/950)', 'Queue plan', '', '')}
        for case, row in rows_given.items():
            with self.subTest(case), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                engineering, _ = planned(root)
                output = survey(staged((epic(943, row), 'In Progress')), None,
                                *declared(root, 'main', 'workflows', 'workspace'), *engineering, *THREE_BASES)
                self.assertNotIn('undeclared I07', output)
                for name in ('main', 'workflows', 'workspace'):
                    self.assertIn(f'branch i07/e00/w01-queue-plan-{name}, base i07/e00/{name}, '
                                  f'worktree .worktrees/i07/e00/w01-queue-plan-{name}', output)
                self.assertIn('available: 1, held: 0, blocked: 0, unresolvable: 0, undeclared: 0', output)

    def test_an_unplanned_row_joined_to_a_declared_row_takes_every_epic_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W02', 'workspace:skills/plan.py'))
            body = epic(943, ('W01', 'Queue plan', '', 'W02'), (ids['W02'], 'Queue more', '', 'W01'))
            output = survey(staged((body, 'In Progress')), None,
                            *declared(root, 'main', 'workflows', 'workspace'), *engineering, *THREE_BASES)
        self.assertIn('unit I07:E00:W01+W02', output)
        for name in ('main', 'workflows', 'workspace'):
            self.assertIn(f'base i07/e00/{name}', output)

    def test_a_work_item_is_read_only_from_the_engineering_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, ids = planned(root, ('W01', 'workspace:skills/plan.py'))
            output = survey(staged((epic(943, (ids['W01'], 'Queue plan', '', '')), 'In Progress')),
                            None, *THREE_BASES, code=1)
        self.assertIn('undeclared I07:E00:W01: artifacts/planning/record/w01.md needs --engineering to be read',
                      output)

    def test_epic_in_backlog_offers_nothing(self):
        output = survey(staged((epic(943, ('W01', 'Queue plan', '', '')), 'Backlog')))
        self.assertNotIn('unit', output)
        self.assertIn('available: 0', output)

    def test_sibling_epics_offer_their_units_in_one_survey(self):
        first = epic(943, ('W01', 'Shape', '', 'W02'), ('W02', 'Fit', '', 'W01'))
        second = epic(944, ('W01', 'Draft', '', ''), ('W02', 'Extend', 'W01', ''), which='07:E01')
        output = survey(staged((first, 'Ready'), (second, 'Ready')))
        self.assertIn('unit I07:E00:W01+W02', output)
        self.assertIn('unit I07:E01:W01', output)
        self.assertIn('available: 2, held: 0, blocked: 1', output)

    def test_only_the_row_naming_another_epic_waits_for_it(self):
        prerequisite = epic(943, (f"[W01]({url('pull', 9)})", 'Produce', '', ''))
        dependent = epic(944, ('W01', 'Independent work', '', ''),
                         ('W02', 'Consume', f"[E00:W01]({url('issues', 943)})", ''), which='07:E01')
        pulls = [pr(9, '[I07:E00] Produce', merged='2026-01-01T00:00:00Z', base='i07/e00/main')]
        output = survey(staged((prerequisite, 'In Review'), (dependent, 'Ready')), pulls)
        self.assertIn('unit I07:E01:W01', output)
        self.assertIn('blocked I07:E01:W02', output)
        self.assertIn('available: 1, held: 0, blocked: 1', output)

    def test_the_producer_epics_closure_alone_starts_no_row(self):
        prerequisite = issue(943, '[I07:E00] Queue Plan: Work', 'closed',
                             body=epic_body((f"[W01]({url('pull', 9)})", 'Produce', '', '')))
        dependent = epic(944, ('W01', 'Consume', f"[E00:W01]({url('issues', 943)})", ''), which='07:E01')
        pulls = [pr(9, '[I07:E00] Produce', merged='2026-01-01T00:00:00Z', base='i07/e00/main')]
        output = survey(staged((prerequisite, 'Done'), (dependent, 'Ready')), pulls)
        self.assertIn('blocked I07:E01:W01', output)
        self.assertIn('output #944 W01: E00:W01 #9 unverified', output)

    def test_initiative_prerequisite_blocks_dispatch_despite_ready_status(self):
        from fixtures import initiative_body
        parent = issue(1, '[I07] Delivery: Work', body=initiative_body(
            (f"[E00]({url('issues', 943)})", ''),
            (f"[E01]({url('issues', 944)})", f"[E00]({url('issues', 943)})")))
        prerequisite = epic(943, ('W01', 'Produce', '', ''))
        dependent = epic(944, ('W01', 'Consume', '', ''), which='07:E01')
        output = survey(staged((parent, 'In Progress'), (prerequisite, 'In Review'), (dependent, 'Ready')))
        self.assertNotIn('  unit ', output)
        self.assertIn('prerequisite epic not completed', output)

    def test_row_linking_a_planning_folder_is_held(self):
        held = f'[W01]({RECORDS}/{TODAY}-943-i07-e00-w01-queue-plan/)'
        output = survey(staged((epic(943, (held, 'Queue plan', '', '')), 'In Progress')))
        self.assertIn(f'hold I07:E00:W01: {RECORDS}/{TODAY}-943-i07-e00-w01-queue-plan/', output)
        self.assertIn('available: 0, held: 1', output)

    def test_row_linking_a_work_item_file_is_free(self):
        planned = f'[W01]({RECORDS}/2026-09-01-936-queue/w01.md)'
        output = survey(staged((epic(943, (planned, 'Queue plan', '', '')), 'In Progress')))
        self.assertIn('unit I07:E00:W01', output)

    def test_row_linking_a_pull_request_is_neither(self):
        linked = f"[W01]({url('pull', 950)})"
        output = survey(staged((epic(943, (linked, 'Queue plan', '', '')), 'In Progress')),
                        [pr(950, '[I07:E00] Queue plan')])
        self.assertIn('available: 0, held: 0, blocked: 0', output)

    def test_undelivered_dependency_blocks_the_row(self):
        output = survey(staged((epic(943, ('W01', 'Queue plan', '', ''),
                                     ('W02', 'Dispatch', 'W01', '')), 'In Progress')))
        self.assertIn('unit I07:E00:W01', output)
        self.assertIn('blocked I07:E00:W02: depends on W01', output)
        self.assertIn('available: 1, held: 0, blocked: 1', output)

    def test_an_initiative_not_given_declares_none_without_branch_evidence(self):
        """No pull request of I07 uses an initiative branch, so its absent initiative declares none: the unit is
        offered as on a board whose initiatives declare no branch."""
        pulls = [pr(950, '[I07:E00] Queue plan', base='i07/e00/main', head='i07/e00/w01-queue-plan')]
        output = survey(staged((epic(943, ('W01', 'Queue plan', '', '')), 'In Progress')), pulls)
        self.assertIn('unit I07:E00:W01', output)
        self.assertNotIn('unresolvable', output.replace('unresolvable: 0', ''))

    def test_a_unit_whose_initiative_uses_a_branch_it_is_not_given_is_withheld(self):
        """A pull request of I07 targets i07/main, so I07 uses an initiative branch its record would name: with
        that record given neither way, the unit is withheld and the run exits nonzero."""
        for pull in (pr(980, '[I07:E00] Queue Plan', base='i07/main', head='i07/e00/main'),
                     pr(990, '[I07] Queue Plan', base='main', head='i07/main')):
            with self.subTest(pull=pull['number']):
                output = survey(staged((epic(943, ('W01', 'Queue plan', '', '')), 'In Progress')), [pull], code=1)
                self.assertIn('unresolvable I07:E00:W01: its initiative I07 is given neither on the board nor with '
                              '--others while its pull requests use an initiative branch, so its initiative branches '
                              'are unread', output)
                self.assertNotIn('unit I07:E00:W01', output)

    def test_an_entry_that_cannot_resolve_is_told_from_a_blocked_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            items_path, prs_path = root / 'items.json', root / 'prs.json'
            items_path.write_text(json.dumps(staged(
                (epic(943, ('W01', 'Queue plan', '', ''),
                      ('W02', 'Dispatch', 'E05 (W04)', '')), 'In Progress'))))
            prs_path.write_text('')
            links_path = root / 'links.json'
            links_path.write_text('[]')
            done = run('deliver.py', '--items', str(items_path), '--prs', str(prs_path),
                       '--links', str(links_path), '--date', TODAY)
        self.assertIn('unit I07:E00:W01', done.stdout)
        self.assertIn('unresolvable I07:E00:W02: E05 (W04) cannot resolve', done.stdout)
        self.assertIn('available: 1, held: 0, blocked: 0, unresolvable: 1', done.stdout)
        self.assertEqual(done.returncode, 1)

    def test_an_unresolvable_epic_prerequisite_names_itself(self):
        initiative = issue(900, '[I07] Theme: Work', body=initiative_body(
            (f"[E00]({url('issues', 943)})", 'E09 (W04)')))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            items_path, prs_path = root / 'items.json', root / 'prs.json'
            items_path.write_text(json.dumps(staged(
                (initiative, 'In Progress'),
                (epic(943, ('W01', 'Queue plan', '', '')), 'In Progress'))))
            prs_path.write_text('')
            links_path = root / 'links.json'
            links_path.write_text('[]')
            done = run('deliver.py', '--items', str(items_path), '--prs', str(prs_path),
                       '--links', str(links_path), '--date', TODAY)
        self.assertIn("unresolvable I07:E00:W01: its epic's prerequisite cannot resolve", done.stdout)
        self.assertEqual(done.returncode, 1)

    def test_a_held_sibling_does_not_hide_an_unresolvable_row(self):
        folder = f'{RECORDS}/2026-10-06-943-i07-e00-w01-queue-plan/'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            items_path, prs_path = root / 'items.json', root / 'prs.json'
            items_path.write_text(json.dumps(staged(
                (epic(943, (f'[W01]({folder})', 'Queue plan', '', 'W02'),
                      ('W02', 'Dispatch', 'E05 (W04)', 'W01')), 'In Progress'))))
            prs_path.write_text('')
            links_path = root / 'links.json'
            links_path.write_text('[]')
            done = run('deliver.py', '--items', str(items_path), '--prs', str(prs_path),
                       '--links', str(links_path), '--date', TODAY)
        self.assertIn('unresolvable I07:E00:W02: E05 (W04) cannot resolve', done.stdout)
        self.assertNotIn('hold I07:E00:W01', done.stdout)
        self.assertEqual(done.returncode, 1)

    def test_joined_tasks_are_one_unit(self):
        output = survey(staged((epic(943, ('W01', 'Queue plan', '', 'W02'),
                                     ('W02', 'Dispatch', '', 'W01')), 'In Progress')))
        self.assertIn('unit I07:E00:W01+W02: unlaned, coverage AC1, '
                      f'record {TODAY}-943-i07-e00-w01-queue-plan', output)
        self.assertIn('available: 1,', output)

    def test_a_unit_changing_only_engineering_pushes_it_with_no_branch(self):
        for case, given in {'one base': ('--bases', 'i07/e00/main'), 'several bases': THREE_BASES}.items():
            with self.subTest(case), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                engineering, ids = planned(root, ('W01', 'engineering:artifacts/design.md'))
                output = survey(staged((epic(943, (ids['W01'], 'Queue plan', '', '')), 'In Progress')),
                                None, *declared(root, 'engineering', 'main', 'workflows', 'workspace'),
                                *engineering, *given)
                self.assertIn(f'unit I07:E00:W01: unlaned, coverage AC1, '
                              f'record {TODAY}-943-i07-e00-w01-queue-plan, push engineering\n', output)
                self.assertNotIn('branch ', output)
                self.assertIn('available: 1, held: 0, blocked: 0, unresolvable: 0, undeclared: 0', output)

    def test_an_engineering_epic_base_is_neither_required_nor_taken(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W01', 'main:src/plan.ts', 'engineering:artifacts/design.md'))
            output = survey(staged((epic(943, (ids['W01'], 'Queue plan', '', '')), 'In Progress')),
                            None, *declared(root, 'engineering', 'main', 'workflows'), *engineering,
                            '--bases', 'i07/e00/engineering,i07/e00/main,i07/e00/workflows')
        self.assertIn(f'record {TODAY}-943-i07-e00-w01-queue-plan, '
                      'branch i07/e00/w01-queue-plan, base i07/e00/main, '
                      'worktree .worktrees/i07/e00/w01-queue-plan; push engineering\n', output)
        self.assertNotIn('i07/e00/engineering', output)
        self.assertIn('undeclared: 0', output)

    def test_a_unit_of_an_epic_with_no_base_keeps_its_branch_beside_the_push(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W01', 'main:src/plan.ts', 'engineering:artifacts/design.md'),
                                       ('W02', 'engineering:artifacts/notes.md'),
                                       ('W04', 'engineering:artifacts/tail.md'))
            body = epic(943, (ids['W01'], 'Queue plan', '', ''), (ids['W02'], 'Queue notes', '', ''),
                        ('W03', 'Queue more', '', 'W04'), (ids['W04'], 'Queue tail', '', 'W03'))
            output = survey(staged((body, 'In Progress')), None,
                            *declared(root, 'engineering', 'main'), *engineering)
        self.assertIn(f'record {TODAY}-943-i07-e00-w01-queue-plan, branch i07/e00/w01-queue-plan, '
                      'worktree .worktrees/i07/e00/w01-queue-plan; push engineering\n', output)
        self.assertIn(f'record {TODAY}-943-i07-e00-w02-queue-notes, push engineering\n', output)
        self.assertIn(f'record {TODAY}-943-i07-e00-w03-queue-more, branch i07/e00/w03-queue-more, '
                      'worktree .worktrees/i07/e00/w03-queue-more; push engineering\n', output)

    def test_an_epic_changing_engineering_and_main_merges_into_main_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W02', 'engineering:artifacts/design.md'))
            body = epic(943, (f"[W01]({url('pull', 950)})", 'Queue plan', '', ''),
                        (f"[W03]({url('pull', 951)})", 'Queue design', '', ''),
                        (ids['W02'], 'Queue notes', '', ''))
            output = survey(staged((body, 'In Progress')),
                            [pr(950, '[I07:E00] Queue plan', body=PLAN, base='i07/e00/main'),
                             pr(951, '[I07:E00] Queue design', body=PLAN, base='i07/e00/engineering')],
                            *declared(root, 'engineering', 'main'), *engineering)
        self.assertIn('  merge #950 I07:E00: base i07/e00/main', output)
        self.assertNotIn('merge #951', output)
        self.assertIn(f'record {TODAY}-943-i07-e00-w02-queue-notes, push engineering\n', output)
        self.assertNotIn('i07/e00/engineering', output)
        self.assertIn('merge: 1', output)

    def test_a_finished_pull_request_is_merged(self):
        linked = f"[W01]({url('pull', 950)})"
        record = epic(943, (linked, 'Queue plan', '', ''))
        record['body'] = record['body'].replace('- [ ] **AC1.**', '- [x] **AC1.**')
        output = survey(staged((record, 'In Progress'), (task(637), 'In Progress')),
                        [pr(950, '[I07:E00] Queue plan', body=PLAN, base='i07/e00/main',
                            head='i07/e00/w01-queue-plan')],
                        held=(links(950, 637),))
        self.assertIn('  merge #950 I07:E00: base i07/e00/main', output)
        self.assertIn('merge: 1', output)

    def test_an_unticked_task_criterion_allows_a_passed_plan_to_merge(self):
        output = survey(staged((epic(943, ('W01', 'Queue plan', '', '')), 'In Progress'),
                               (task(637, True, False), 'In Progress')),
                        [pr(950, '[I07:E00] Queue plan', body=PLAN, base='i07/e00/main')],
                        held=(links(950, 637),))
        self.assertIn('  merge #950 I07:E00: base i07/e00/main', output)
        self.assertIn('merge: 1', output)
        self.assertNotIn('blocked merge', output)

    def test_a_passed_plan_without_a_task_issue_can_merge(self):
        output = survey(staged((epic(943, ('W01', 'Queue plan', '', '')), 'In Progress')),
                        [pr(950, '[I07:E00] Queue plan', body=PLAN, base='i07/e00/main')])
        self.assertIn('  merge #950 I07:E00: base i07/e00/main', output)
        self.assertIn('merge: 1', output)
        self.assertNotIn('blocked merge', output)

    def test_a_task_issue_without_criteria_allows_a_passed_plan_to_merge(self):
        bare = issue(637, '[I07:E00:W01] Queue Plan: Work', body='## Overview\n\nWork.\n')
        output = survey(staged((epic(943, ('W01', 'Queue plan', '', '')), 'In Progress'),
                               (bare, 'In Progress')),
                        [pr(950, '[I07:E00] Queue plan', body=PLAN, base='i07/e00/main')],
                        held=(links(950, 637),))
        self.assertIn('  merge #950 I07:E00: base i07/e00/main', output)
        self.assertIn('merge: 1', output)
        self.assertNotIn('blocked merge', output)

    def test_an_open_pass_cell_is_not_merged(self):
        record = epic(943, ('W01', 'Queue plan', '', ''))
        record['body'] = record['body'].replace('- [ ] **AC1.**', '- [x] **AC1.**')
        output = survey(staged((record, 'In Progress')),
                        [pr(950, '[I07:E00] Queue plan', body=PLAN.replace(f'[✓]({EVIDENCE})', ''),
                            base='i07/e00/main')])
        self.assertNotIn('merge #', output)
        self.assertIn('merge: 0', output)

    def test_a_linked_pass_result_allows_the_merge(self):
        output = survey(staged((epic(943, ('W01', 'Queue plan', '', '')), 'In Progress'),
                               (task(637), 'In Progress')),
                        [pr(950, '[I07:E00] Queue plan', body=PLAN, base='i07/e00/main')],
                        held=(links(950, 637),))
        self.assertIn('  merge #950 I07:E00: base i07/e00/main', output)
        self.assertIn('merge: 1', output)

    def test_a_bare_tick_has_not_passed_and_yields_no_merge(self):
        output = survey(staged((epic(943, ('W01', 'Queue plan', '', '')), 'In Progress'),
                               (task(637), 'In Progress')),
                        [pr(950, '[I07:E00] Queue plan', body=PLAN.replace(f'[✓]({EVIDENCE})', '✓'),
                            base='i07/e00/main')],
                        held=(links(950, 637),))
        self.assertNotIn('merge #', output)
        self.assertIn('merge: 0', output)

    def test_an_incomplete_linked_result_withholds_the_merge(self):
        evidence = f'{RECORDS}/2026-10-06-943-checks/results.md#t2'
        for result in ('Partial', 'Fail', 'Not run', '✓ Partial'):
            with self.subTest(result=result):
                body = PLAN + f'| T2 | Another check. | AC1 | [{result}]({evidence}) |\n'
                output = survey(staged((epic(943, ('W01', 'Queue plan', '', '')), 'In Progress')),
                                [pr(950, '[I07:E00] Queue plan', body=body, base='i07/e00/main')])
                self.assertNotIn('merge #', output)
                self.assertIn('merge: 0', output)

    def test_an_unticked_epic_criterion_does_not_withhold_the_merge(self):
        linked = f"[W01]({url('pull', 950)})"
        record = epic(943, (linked, 'Queue plan', '', ''))
        record['body'] = record['body'].replace('| AC1 |', '| AC1, AC2 |', 1)
        record['body'] = record['body'].replace('- [ ] **AC1.**', '- [x] **AC1.** Holds.\n- [ ] **AC2.** Holds.')
        output = survey(staged((record, 'In Progress'), (task(637), 'In Progress')),
                        [pr(950, '[I07:E00] Queue plan', body=PLAN, base='i07/e00/main')],
                        held=(links(950, 637),))
        self.assertIn('  merge #950 I07:E00: base i07/e00/main', output)

    def test_a_merged_pull_request_is_not_merged_again(self):
        record = epic(943, ('W01', 'Queue plan', '', ''))
        record['body'] = record['body'].replace('- [ ] **AC1.**', '- [x] **AC1.**')
        output = survey(staged((record, 'In Progress')),
                        [pr(950, '[I07:E00] Queue plan', merged='2026-09-01T00:00:00Z', body=PLAN,
                            base='i07/e00/main')])
        self.assertNotIn('merge #', output)

    def test_a_pull_request_on_another_base_is_not_merged(self):
        record = epic(943, ('W01', 'Queue plan', '', ''))
        record['body'] = record['body'].replace('- [ ] **AC1.**', '- [x] **AC1.**')
        output = survey(staged((record, 'In Progress')),
                        [pr(950, '[I07:E00] Queue plan', body=PLAN, base='main')])
        self.assertNotIn('merge #', output)

    def test_a_held_task_holds_the_unit_it_joins(self):
        held = f'[W02]({RECORDS}/{TODAY}-943-i07-e00-w02-dispatch/)'
        output = survey(staged((epic(943, ('W01', 'Queue plan', '', 'W02'),
                                     (held, 'Dispatch', '', 'W01')), 'In Progress')))
        self.assertIn('hold I07:E00:W02', output)
        self.assertNotIn('unit', output)


class Reserve(unittest.TestCase):
    def test_reserve_sets_the_record_link(self):
        report, body, code = edit(epic(943, ('W01', 'Queue plan', '', '')),
                                  '--reserve', 'W01', '--records', RECORDS)
        self.assertEqual(code, 0, report)
        self.assertIn(f'| [W01]({RECORDS}/{TODAY}-943-i07-e00-w01-queue-plan/) |', body)
        self.assertIn('reserved: W01 →', report)

    def test_reserve_replaces_the_work_item_link(self):
        planned = f'[W01]({RECORDS}/2026-09-01-936-queue/w01.md)'
        report, body, code = edit(epic(943, (planned, 'Queue plan', '', '')), '--reserve', 'W01')
        self.assertEqual(code, 0, report)
        self.assertIn(f'| [W01]({RECORDS}/{TODAY}-943-i07-e00-w01-queue-plan/) |', body)

    def test_reserve_refuses_a_row_already_held(self):
        held = f'[W01]({RECORDS}/{TODAY}-943-i07-e00-w01-queue-plan/)'
        report, _, code = edit(epic(943, (held, 'Queue plan', '', '')), '--reserve', 'W01')
        self.assertEqual(code, 1)
        self.assertIn('already held', report)

    def test_reserve_refuses_a_row_linking_a_pull_request(self):
        linked = f"[W01]({url('pull', 950)})"
        report, _, code = edit(epic(943, (linked, 'Queue plan', '', '')),
                               '--reserve', 'W01', '--records', RECORDS)
        self.assertEqual(code, 1)
        self.assertIn('links a pull request', report)

    def test_reserve_refuses_a_unit_whose_epic_is_not_ready_or_in_progress(self):
        for status in ('Backlog', 'In Review', 'Done', None):
            with self.subTest(status=status):
                report, body, code = edit(epic(943, ('W01', 'Queue plan', '', '')),
                                          '--reserve', 'W01', '--records', RECORDS, status=status)
                self.assertEqual(code, 1, report)
                self.assertIn('#943 [I07:E00] is ' + (status or 'not on the board'), report)
                self.assertEqual(body, '')

    def test_reserve_holds_a_unit_whose_epic_is_ready_or_in_progress(self):
        for status in ('Ready', 'In Progress'):
            with self.subTest(status=status):
                report, body, code = edit(epic(943, ('W01', 'Queue plan', '', '')),
                                          '--reserve', 'W01', '--records', RECORDS, status=status)
                self.assertEqual(code, 0, report)
                self.assertIn('reserved: W01 →', report)

    def test_reserve_needs_the_board_items(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, 'issue.json')
            path.write_text(json.dumps(epic(943, ('W01', 'Queue plan', '', ''))))
            done = run('deliver.py', '--epic', str(path), '--reserve', 'W01', '--records', RECORDS,
                       '--fix', str(Path(tmp, 'fixed.md')))
        self.assertEqual(done.returncode, 1)
        self.assertIn('--reserve needs --items', done.stderr)

    def test_a_reserved_row_is_held_with_one_link(self):
        record = f'{RECORDS}/{TODAY}-943-i07-e00-w01-queue-plan/'
        output = survey(staged((epic(943, (f'[W01]({record})', 'Queue plan', '', '')), 'In Progress')))
        self.assertIn('hold I07:E00:W01', output)
        self.assertIn('available: 0, held: 1', output)

    def test_release_points_to_the_work_item(self):
        folder = f'{TODAY}-943-i07-e00-w01-queue-plan'
        held = f'{RECORDS}/{folder}/'
        report, body, code = edit(epic(943, (f'[W01]({held})', 'Queue plan', '', '')), '--release', 'W01',
                                  records={folder: record('W01')})
        self.assertEqual(code, 0, report)
        self.assertIn(f'| [W01]({held}w01.md) |', body)
        self.assertNotIn(f']({held})', body)

    def test_release_refuses_a_free_row(self):
        report, _, code = edit(epic(943, ('W01', 'Queue plan', '', '')), '--release', 'W01', records={})
        self.assertEqual(code, 1)
        self.assertIn('links no planning folder', report)

    def test_release_needs_the_records_checkout(self):
        held = f'{RECORDS}/{TODAY}-943-i07-e00-w01-queue-plan/'
        report, _, code = edit(epic(943, (f'[W01]({held})', 'Queue plan', '', '')), '--release', 'W01')
        self.assertEqual(code, 1)
        self.assertIn('--release needs --engineering', report)

    def test_release_refuses_a_work_item_the_record_does_not_hold(self):
        folder = f'{TODAY}-943-i07-e00-w01-queue-plan'
        files = {'work-item.md': 'plan', 'README.md': '| [Work item](work-item.md) | Plan |'}
        report, body, code = edit(epic(943, (f'[W01]({RECORDS}/{folder}/)', 'Queue plan', '', '')),
                                  '--release', 'W01', records={folder: files})
        self.assertEqual(code, 1)
        self.assertIn(f'artifacts/planning/{folder}/w01.md is missing', report)
        self.assertEqual(body, '')

    def test_release_refuses_a_record_whose_readme_names_another_file(self):
        folder = f'{TODAY}-943-i07-e00-w01-queue-plan'
        files = record('W01')
        files['README.md'] = files['README.md'].replace('(w01.md)', '(work-item.md)')
        report, _, code = edit(epic(943, (f'[W01]({RECORDS}/{folder}/)', 'Queue plan', '', '')),
                               '--release', 'W01', records={folder: files})
        self.assertEqual(code, 1)
        self.assertIn(f'the README of artifacts/planning/{folder} does not link w01.md', report)

    def test_release_requires_valid_registered_inventory(self):
        folder = f'{TODAY}-943-i07-e00-w01-queue-plan'
        held = epic(943, (f'[W01]({RECORDS}/{folder}/)', 'Queue plan', '', ''))
        missing_link = record('W01')
        missing_link['README.md'] = missing_link['README.md'].rsplit('\n', maxsplit=1)[0]
        missing_file = record('W01')
        del missing_file['w01.files.json']
        invalid_file = record('W01')
        invalid_file['w01.files.json'] = '[]'
        for files, finding in ((missing_link, 'does not link w01.files.json'),
                               (missing_file, 'w01.files.json is missing'),
                               (invalid_file, 'w01.files.json declares no file')):
            with self.subTest(finding=finding):
                report, body, code = edit(held, '--release', 'W01', records={folder: files})
                self.assertEqual(code, 1)
                self.assertIn(finding, report)
                self.assertEqual(body, '')

    def test_release_requires_the_inventory_link_in_an_artifact_cell(self):
        folder = f'{TODAY}-943-i07-e00-w01-queue-plan'
        held = epic(943, (f'[W01]({RECORDS}/{folder}/)', 'Queue plan', '', ''))
        files = record('W01')
        table, row = files['README.md'].rsplit('\n', maxsplit=1)
        link = '[W01 file inventory](w01.files.json)'
        for apparent in (f'{table}\n\n## Other\n{row}', f'{table}\n<!-- {row} -->',
                         f'{table}\n```md\n{row}\n```', f'{table}\n| `{link}` | Example |',
                         f'{table}\n| Example | {link} |', f'{table}\n\n{row}'):
            with self.subTest(apparent=apparent):
                files['README.md'] = apparent
                report, body, code = edit(held, '--release', 'W01', records={folder: files})
                self.assertEqual(code, 1)
                self.assertIn('does not link w01.files.json', report)
                self.assertEqual(body, '')

        for apparent in (f'```md\n{table}\n{row}\n```',
                         f'````md\n```\n{table}\n{row}\n````',
                         table.replace('| --- | --- |', '| --- |') + f'\n{row}'):
            with self.subTest(apparent=apparent):
                files['README.md'] = apparent
                report, body, code = edit(held, '--release', 'W01', records={folder: files})
                self.assertEqual(code, 1)
                self.assertIn('does not link w01.md', report)
                self.assertEqual(body, '')

    def test_release_refuses_an_unreadable_readme(self):
        folder = f'{TODAY}-943-i07-e00-w01-queue-plan'
        held = epic(943, (f'[W01]({RECORDS}/{folder}/)', 'Queue plan', '', ''))
        files = {**record('W01'), 'README.md': b'\xff'}
        report, body, code = edit(held, '--release', 'W01', records={folder: files})
        self.assertEqual(code, 1)
        self.assertIn(f'the README of artifacts/planning/{folder} is unreadable', report)
        self.assertEqual(body, '')


class JoinedReservation(unittest.TestCase):
    FOLDER = f'{TODAY}-943-i07-e00-w01-queue-plan'

    def pair(self, first: str = 'W01', second: str = 'W02') -> dict:
        return epic(943, (first, 'Queue plan', '', 'W02'), (second, 'Dispatch', '', 'W01'),
                    ('W03', 'Survey', '', ''))

    def test_joined_rows_are_held_with_the_folder_the_survey_names(self):
        output = survey(staged((self.pair(), 'In Progress')))
        self.assertIn(f'unit I07:E00:W01+W02: unlaned, coverage AC1, record {self.FOLDER},', output)
        report, body, code = edit(self.pair(), '--reserve', 'W01,W02', '--records', RECORDS)
        self.assertEqual(code, 0, report)
        self.assertIn(f'| [W01]({RECORDS}/{self.FOLDER}/) |', body)
        self.assertIn(f'| [W02]({RECORDS}/{self.FOLDER}/) |', body)
        self.assertNotIn('w02-dispatch', body)

    def test_each_unit_of_one_call_takes_its_own_folder(self):
        report, body, code = edit(self.pair(), '--reserve', 'W02,W01,W03', '--records', RECORDS)
        self.assertEqual(code, 0, report)
        self.assertIn(f'| [W02]({RECORDS}/{self.FOLDER}/) |', body)
        self.assertIn(f'| [W03]({RECORDS}/{TODAY}-943-i07-e00-w03-survey/) |', body)

    def test_reserving_one_row_of_a_joined_pair_is_refused(self):
        report, body, code = edit(self.pair(), '--reserve', 'W02', '--records', RECORDS)
        self.assertEqual(code, 1)
        self.assertIn('W02: joined with W01, which the call leaves out', report)
        self.assertEqual(body, '')

    def test_a_joined_row_whose_partner_is_held_is_refused(self):
        held = f'[W01]({RECORDS}/{TODAY}-943-i07-e00-w01-elsewhere/)'
        report, _, code = edit(self.pair(first=held), '--reserve', 'W01,W02', '--records', RECORDS)
        self.assertEqual(code, 1)
        self.assertIn('W01: already held by', report)

    def test_release_links_each_work_item_inside_the_shared_record(self):
        held = f'{RECORDS}/{self.FOLDER}/'
        report, body, code = edit(self.pair(f'[W01]({held})', f'[W02]({held})'), '--release', 'W01,W02',
                                  records={self.FOLDER: record('W01', 'W02')})
        self.assertEqual(code, 0, report)
        self.assertIn(f'| [W01]({held}w01.md) |', body)
        self.assertIn(f'| [W02]({held}w02.md) |', body)

    def test_one_invalid_joined_inventory_preserves_the_output(self):
        held = f'{RECORDS}/{self.FOLDER}/'
        files = record('W01', 'W02')
        files['w02.files.json'] = '[]'
        report, body, code = edit(self.pair(f'[W01]({held})', f'[W02]({held})'), '--release', 'W01,W02',
                                  records={self.FOLDER: files}, initial_output='existing body\n')
        self.assertEqual(code, 1)
        self.assertIn('w02.files.json declares no file', report)
        self.assertEqual(body, 'existing body\n')

    def test_releasing_one_row_of_a_joined_pair_is_refused(self):
        held = f'{RECORDS}/{self.FOLDER}/'
        report, _, code = edit(self.pair(f'[W01]({held})', f'[W02]({held})'), '--release', 'W02',
                               records={self.FOLDER: record('W01', 'W02')})
        self.assertEqual(code, 1)
        self.assertIn('W02: joined with W01, which the call leaves out', report)


class DispatchStatus(unittest.TestCase):
    """The Status a dispatch settles, within the DISPATCH jurisdiction."""

    def fields(self, *names: str) -> list[dict]:
        return [{'id': 7, 'name': 'Status',
                 'options': [{'name': name, 'id': n} for n, name in enumerate(names, start=1)]}]

    def place(self, entries: list[dict], *args: str,
              statuses: tuple[str, ...] = ('Backlog', 'Ready', 'In Progress', 'In Review', 'Done'),
              review=True, declaring: str | None = None, base: str = 'workspace'):
        """A dispatch's Status calls, the epics' initiative given with --others declaring the branch declaring
        names, or no initiative given when declaring is None, as on a board whose initiatives declare none."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            items_path, fields_path = root / 'items.json', root / 'fields.json'
            items_path.write_text(json.dumps(entries))
            fields_path.write_text(json.dumps(self.fields(*statuses)))
            pull, record = reviewed_pr()
            pull['base']['ref'] = base
            prs_path, records_path = root / 'prs.json', root / 'reviews.json'
            prs_path.write_text(json.dumps(pull))
            records_path.write_text(json.dumps(saved([record] if review else [])))
            others = []
            if declaring is not None:
                parent = root / 'initiative.json'
                lines = f'Branch: `{declaring}`\n\n' if declaring else ''
                parent.write_text(json.dumps(issue(900, '[I07] Queue Plan: Initiative',
                                                   body=f'## Overview\n\nGoal.\n\n{lines}')))
                others = ['--others', str(parent)]
            return run('deliver.py', '--items', str(items_path), '--board', 'users/o/projectsV2/9',
                       '--fields', str(fields_path), '--out', str(root / 'out'),
                       '--assignee', 'me', '--prs', str(prs_path),
                       '--agent-reviews', str(records_path), *others, *args)

    def test_an_epic_review_into_the_initiative_branch_of_an_off_board_initiative_hands_off(self):
        """The initiative, given with --others, declares i07/workspace, so the review into it is the epic's
        integration and the epic goes In Review."""
        done = self.place(self.board((epic(943), 'In Progress')), '--review', '943',
                          declaring='i07/workspace', base='i07/workspace')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('In Review', done.stdout)

    def test_an_epic_whose_initiative_uses_a_branch_it_is_not_given_blocks_handoff(self):
        """The review into i07/workspace shows I07 uses an initiative branch, and its record is given neither
        way, so its merge target is unread."""
        done = self.place(self.board((epic(943), 'In Progress')), '--review', '943', base='i07/workspace')
        self.assertEqual(done.returncode, 1)
        self.assertIn('#943: its initiative I07 is given neither on the board nor with --others while its pull '
                      'requests use an initiative branch, so its merge target is unread; handoff blocked', done.stderr)

    def test_an_epic_whose_initiative_is_not_given_hands_off_without_branch_evidence(self):
        done = self.place(self.board((epic(943), 'In Progress')), '--review', '943')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('In Review', done.stdout)

    def board(self, *entries: tuple[dict, str]) -> list[dict]:
        rows = []
        for n, (content, status) in enumerate(entries):
            content['id'] = 1000 + content['number']
            content['assignees'] = [{'login': 'me'}]
            rows.append({**item(content, status), 'id': 100 + n})
        return rows

    def test_a_held_row_and_its_epic_go_to_in_progress(self):
        done = self.place(self.board((task(637), 'Ready'), (epic(943), 'Ready')),
                          '--progress', '637,943')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('set #637 [I07:E00:W01] Queue Plan: Work: Ready → In Progress', done.stdout)
        self.assertIn('set #943 [I07:E00] Queue Plan: Work: Ready → In Progress', done.stdout)

    def test_missing_review_prevents_dispatch_handoff(self):
        done = self.place(self.board((epic(943), 'In Progress')), '--review', '943', review=False)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('missing agent review', done.stderr)
        self.assertNotIn('gh api', done.stdout)

    def test_a_complete_epic_goes_to_in_review(self):
        done = self.place(self.board((epic(943), 'In Progress')), '--review', '943')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('set #943 [I07:E00] Queue Plan: Work: In Progress → In Review', done.stdout)

    def test_a_board_without_in_review_falls_back_to_in_progress(self):
        done = self.place(self.board((epic(943), 'Ready')), '--review', '943',
                          statuses=('Backlog', 'Ready', 'In Progress', 'Done'))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('Ready → In Progress', done.stdout)

    def test_a_task_is_not_set_in_review(self):
        done = self.place(self.board((task(637), 'In Progress')), '--review', '637')
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('a task does not stand In Review', done.stderr)

    def test_an_issue_off_the_board_is_refused(self):
        done = self.place(self.board((epic(943), 'Ready')), '--progress', '944')
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('not on the board: #944', done.stderr)

    def test_the_board_arguments_go_together(self):
        with tempfile.TemporaryDirectory() as tmp:
            items_path = Path(tmp, 'items.json')
            items_path.write_text(json.dumps(self.board((epic(943), 'Ready'))))
            done = run('deliver.py', '--items', str(items_path), '--progress', '943')
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('--board is required with --progress or --review', done.stderr)


class CrossRepositoryAgreement(unittest.TestCase):
    """A declared initiative branch applies in every repository the initiative changes, so board.py and
    deliver.py read one answer for a cross-repository output, whichever repository holds the initiative issue:
    the producer in o/other merged its base into i02/main, and the consumer in o/r depends on its row."""

    def test_board_and_survey_agree_wherever_the_initiative_issue_lives(self):
        producer = issue(2, '[I02:E00] Producer: Work', repo='o/other',
                         body=epic_body((f"[W01]({url('pull', 9, 'o/other')})", 'Produce', '', '')))
        dependency = f"[E00:W01]({url('issues', 2, 'o/other')})"
        consumer = issue(3, '[I02:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency, '')))
        pulls = [pr(9, '[I02:E00] Produce', merged='2026-01-01T00:00:00Z', repo='o/other',
                    base='i02/e00/main', head='i02/e00/w01-produce'),
                 pr(12, '[I02:E00] Producer', merged='2026-01-02T00:00:00Z', repo='o/other',
                    base='i02/main', head='i02/e00/main')]
        pulls[0]['merge_commit_sha'] = 'a' * 40
        for home in ('o/r', 'o/other'):
            with self.subTest(initiative=home), tempfile.TemporaryDirectory() as tmp:
                rows = initiative_body((f"[E00]({url('issues', 2, 'o/other')})", ''),
                                       (f"[E01]({url('issues', 3)})", ''))
                parent = issue(1, '[I02] Shared: Initiative', repo=home,
                               body=f'## Overview\n\nOne merge.\n\nBranch: `i02/main`\n\n{rows}')
                issues = {('o/other', 2): producer, ('o/r', 3): consumer, (home, 1): parent}
                answer = board.Board(issues, [], 'o/r', pulls).met(dependency, ('o/r', 3), {
                    'E00': ('o/other', 2), 'E01': ('o/r', 3)}, 'consumer')
                self.assertIs(answer, board.Resolution.MET)
                project = declared(Path(tmp), 'main')
                git(Path(project[1]), 'remote', 'add', 'origin', 'https://github.com/o/r.git')
                output = survey(staged((dict(consumer), 'In Progress'), (dict(producer), 'In Progress'),
                                       (dict(parent), 'In Progress')), pulls, *project)
                self.assertIn('unit I02:E01:W01', output)
                self.assertIn('available on o/other i02/main by', output)


class ProducerOutputs(unittest.TestCase):
    """A row naming another epic's row starts once that row is delivered and each output it
    delivered is available on its declared branch, whatever the producer's other rows and its
    closure.

    The checkout holds the producer's merge commit on its own base, origin/i07/e00/main, and the
    consumer's base, origin/i07/e01/main, starts without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.names = declared(root, 'main', 'workspace')
        self.checkout = Path(self.names[1])
        self.start = git(self.checkout, 'rev-parse', 'HEAD')
        (self.checkout / 'produced.txt').write_text('output\n')
        git(self.checkout, 'add', 'produced.txt')
        git(self.checkout, 'commit', '-m', 'produce')
        self.produced = git(self.checkout, 'rev-parse', 'HEAD')
        self.point('i07/e00/main', self.produced)
        self.point('i07/e01/main', self.start)

    def tearDown(self):
        self.tmp.cleanup()

    def point(self, branch: str, commit: str) -> None:
        git(self.checkout, 'update-ref', f'refs/remotes/origin/{branch}', commit)

    def drop(self, branch: str) -> None:
        git(self.checkout, 'update-ref', '-d', f'refs/remotes/origin/{branch}')

    def survey(self, merge: str | None = 'produced', *args: str, base: str = 'i07/e00/main',
               links: tuple[str, ...] = (), declaring: str = '', onward: tuple[dict, ...] = ()) -> str:
        """The survey, with the epics' initiative on the board declaring the initiative branch declaring
        names, or no initiative given when it names none. onward holds the pull requests that may have
        carried the producer's base on."""
        ident = ', '.join(f'[W01]({link})' for link in links or (url('pull', 9),))
        producer = epic(943, (ident, 'Produce', '', ''),
                        ('W02', 'Unrelated', '', ''))
        consumer = epic(944, ('W01', 'Independent work', '', ''),
                        ('W02', 'Consume', f"[E00:W01]({url('issues', 943)})", ''), which='07:E01')
        delivery = pr(9, '[I07:E00] Produce', merged='2026-01-01T00:00:00Z', base=base)
        if merge:
            delivery['merge_commit_sha'] = self.produced if merge == 'produced' else merge
        entries = [(producer, 'In Progress'), (consumer, 'Ready')]
        if declaring:
            rows = initiative_body((f"[E00]({url('issues', 943)})", ''), (f"[E01]({url('issues', 944)})", ''))
            entries.append((issue(936, '[I07] Queue Plan: Initiative',
                                  body=f'## Overview\n\nOne merge.\n\nBranch: `{declaring}`\n\n{rows}'),
                            'In Progress'))
        return survey(staged(*entries), [delivery, *onward], *(args or self.names))

    def squash(self, number: int, head: str, into: str, merged: str | None = '2026-01-02T00:00:00Z') -> dict:
        """A review of head whose squash merge left one new commit on into, which holds neither head nor the
        output's own commit."""
        git(self.checkout, 'checkout', '-q', '--detach', self.start)
        git(self.checkout, 'commit', '--allow-empty', '-m', f'squash {number}')
        commit = git(self.checkout, 'rev-parse', 'HEAD')
        review = pr(number, '[I07:E00] Producer', merged=merged, base=into, head=head)
        return {**review, 'merge_commit_sha': commit}

    def test_an_output_merged_only_into_the_producer_base_is_rejected(self):
        output = self.survey()
        self.assertIn('blocked I07:E01:W02', output)
        self.assertIn(f'output #944 W02: E00:W01 #9 {self.produced[:12]} absent at '
                      f'origin/i07/e01/main {self.start[:12]}', output)
        self.assertIn('available: 2, held: 0, blocked: 1', output)

    def test_an_available_output_starts_the_row_while_unrelated_producer_rows_stay_open(self):
        self.point('i07/e01/main', self.produced)
        output = self.survey()
        self.assertIn('unit I07:E01:W02', output)
        self.assertIn(f'output #944 W02: E00:W01 #9 {self.produced[:12]} available at '
                      f'origin/i07/e01/main {self.produced[:12]}', output)
        self.assertIn('unit I07:E00:W02', output)

    def test_a_consumer_base_change_that_drops_the_output_blocks_the_row_again(self):
        self.point('i07/e01/main', self.produced)
        self.assertIn('unit I07:E01:W02', self.survey())
        self.point('i07/e01/main', self.start)
        self.assertIn('blocked I07:E01:W02', self.survey())

    def test_a_consumer_without_a_base_reads_the_long_lived_branch_it_is_cut_from(self):
        self.drop('i07/e01/main')
        self.point('main', self.produced)
        output = self.survey()
        self.assertIn('unit I07:E01:W02', output)
        self.assertIn('available at origin/main', output)

    def test_a_consumer_without_a_base_reads_its_initiative_branch(self):
        self.drop('i07/e01/main')
        self.point('i07/main', self.produced)
        output = self.survey(declaring='i07/main')
        self.assertIn('unit I07:E01:W02', output)
        self.assertIn(f'available at origin/i07/main {self.produced[:12]}', output)

    def test_an_undeclared_initiative_branch_on_the_remote_is_not_read(self):
        self.drop('i07/e01/main')
        self.point('i07/main', self.start)
        self.point('main', self.produced)
        output = self.survey()
        self.assertIn('unit I07:E01:W02', output)
        self.assertIn(f'available at origin/main {self.produced[:12]}', output)

    def test_a_merge_into_a_task_branch_names_no_long_lived_branch(self):
        for base in ('i07/e00/w01-produce', 'i07/e01/w02-consume'):
            with self.subTest(base=base):
                self.point(base, self.produced)
                output = self.survey(base=base)
                self.assertIn('blocked I07:E01:W02', output)
                self.assertIn(f'output #944 W02: E00:W01 #9 {self.produced[:12]} unverified: it merged into '
                              f'{base}, which is neither an epic base, an initiative branch nor a long-lived branch', output)

    def test_a_pushed_engineering_output_is_available_without_product_ancestry(self):
        self.point('engineering', self.produced)
        output = self.survey(links=(url('commit', self.produced),))
        self.assertIn('unit I07:E01:W02', output)
        self.assertIn(f'{self.produced[:12]} available at origin/engineering {self.produced[:12]}', output)
        self.assertEqual(git(self.checkout, 'rev-parse', 'origin/i07/e01/main'), self.start)

    def test_an_engineering_epic_ref_does_not_shadow_published_evidence(self):
        self.point('engineering', self.produced)
        self.point('i07/e01/engineering', self.start)
        output = self.survey(links=(url('commit', self.produced),))
        self.assertIn('unit I07:E01:W02', output)
        self.assertIn('available at origin/engineering', output)

    def test_engineering_without_a_remote_ref_stays_unavailable(self):
        git(self.checkout, 'branch', 'engineering', self.produced)
        self.point('i07/e01/engineering', self.produced)
        self.point('i07/e01/main', self.produced)
        output = self.survey(links=(url('commit', self.produced),))
        self.assertIn('blocked I07:E01:W02', output)
        self.assertIn('unverified: origin/engineering resolves to no commit', output)

    def test_a_local_engineering_commit_absent_from_the_remote_stays_unavailable(self):
        git(self.checkout, 'branch', 'engineering', self.produced)
        self.point('engineering', self.start)
        self.point('i07/e01/engineering', self.produced)
        self.point('i07/e01/main', self.produced)
        output = self.survey(links=(url('commit', self.produced),))
        self.assertIn('blocked I07:E01:W02', output)
        self.assertIn(f'{self.produced[:12]} absent at origin/engineering {self.start[:12]}', output)

    def test_a_missing_engineering_commit_stays_unavailable(self):
        self.point('engineering', self.produced)
        output = self.survey(links=(url('commit', '0123456789abcdef0123456789abcdef01234567'),))
        self.assertIn('blocked I07:E01:W02', output)
        self.assertIn('unverified: 0123456789ab is not in the checkout', output)

    def test_mixed_outputs_require_engineering_and_product_availability(self):
        links = (url('commit', self.produced), url('pull', 9))
        self.point('engineering', self.produced)
        output = self.survey(links=links)
        self.assertIn('blocked I07:E01:W02', output)
        self.assertIn('available at origin/engineering', output)
        self.assertIn(f'#9 {self.produced[:12]} absent at origin/i07/e01/main', output)
        self.point('i07/e01/main', self.produced)
        self.assertIn('unit I07:E01:W02', self.survey(links=links))
        self.point('engineering', self.start)
        output = self.survey(links=links)
        self.assertIn('blocked I07:E01:W02', output)
        self.assertIn('absent at origin/engineering', output)
        self.assertIn(f'#9 {self.produced[:12]} available at origin/i07/e01/main', output)

    def test_a_squash_merged_epic_review_makes_its_output_available(self):
        review = self.squash(12, 'i07/e00/main', 'main')
        squashed = review['merge_commit_sha']
        self.point('i07/e01/main', squashed)
        output = self.survey(onward=(review,))
        self.assertIn('unit I07:E01:W02', output)
        self.assertIn(f'#9 {self.produced[:12]} available at origin/i07/e01/main {squashed[:12]} by #12', output)

    def test_a_base_lacking_the_squash_commit_holds_the_row(self):
        review = self.squash(12, 'i07/e00/main', 'main')
        self.point('main', review['merge_commit_sha'])
        output = self.survey(onward=(review,))
        self.assertIn('blocked I07:E01:W02', output)
        self.assertIn(f'#9 {self.produced[:12]} absent at origin/i07/e01/main {self.start[:12]}', output)

    def test_a_review_carries_only_what_merged_before_it_from_its_own_base(self):
        """A review merged before the output, one of another epic's base, one into another branch and one still
        open, whose merge_commit_sha is a trial merge, leave the row waiting."""
        for case, head, into, merged in (('earlier', 'i07/e00/main', 'main', '2025-12-31T00:00:00Z'),
                                         ('other epic', 'i07/e02/main', 'main', '2026-01-02T00:00:00Z'),
                                         ('other branch', 'i07/e00/main', 'workspace', '2026-01-02T00:00:00Z'),
                                         ('open', 'i07/e00/main', 'main', None)):
            with self.subTest(case=case):
                review = self.squash(12, head, into, merged)
                self.point('i07/e01/main', review['merge_commit_sha'])
                self.assertIn('blocked I07:E01:W02', self.survey(onward=(review,)))

    def test_an_output_is_carried_through_a_declared_initiative_branch(self):
        epic_review = self.squash(12, 'i07/e00/main', 'i07/main')
        initiative_review = self.squash(13, 'i07/main', 'main', '2026-01-03T00:00:00Z')
        for review in (epic_review, initiative_review):
            with self.subTest(held=review['number']):
                self.point('i07/e01/main', review['merge_commit_sha'])
                output = self.survey(declaring='i07/main', onward=(epic_review, initiative_review))
                self.assertIn('unit I07:E01:W02', output)
                self.assertIn(f"by #{review['number']}", output)
        self.assertIn('blocked I07:E01:W02', self.survey(declaring='i07/main', onward=(initiative_review,)))

    def test_an_initiative_branch_is_read_from_the_merge_where_its_initiative_is_not_given(self):
        epic_review = self.squash(12, 'i07/e00/main', 'i07/main')
        initiative_review = self.squash(13, 'i07/main', 'main', '2026-01-03T00:00:00Z')
        self.point('i08/e01/main', initiative_review['merge_commit_sha'])
        delivery = {**pr(9, '[I07:E00] Produce', merged='2026-01-01T00:00:00Z', base='i07/e00/main'),
                    'merge_commit_sha': self.produced}
        for onward, expected in (((epic_review, initiative_review), '  unit I08:E01:W01'),
                                 ((initiative_review,), 'blocked I08:E01:W01')):
            with self.subTest(onward=len(onward)):
                producer = epic(943, (f"[W01]({url('pull', 9)})", 'Produce', '', ''))
                consumer = epic(944, ('W01', 'Consume', f"[I07:E00:W01]({url('issues', 943)})", ''), which='08:E01')
                output = survey(staged((producer, 'In Progress'), (consumer, 'Ready')), [delivery, *onward],
                                *self.names)
                self.assertIn(expected, output)

    def test_a_carried_output_needs_no_commit_of_its_own_in_the_checkout(self):
        """A checkout made after the producer's base was deleted never fetched the output's own commit."""
        review = self.squash(12, 'i07/e00/main', 'main')
        self.point('i07/e01/main', review['merge_commit_sha'])
        output = self.survey('0123456789abcdef0123456789abcdef01234567', onward=(review,))
        self.assertIn('unit I07:E01:W02', output)
        self.assertIn('0123456789ab available at origin/i07/e01/main', output)

    def test_missing_evidence_is_rejected(self):
        output = self.survey(None)
        self.assertIn('blocked I07:E01:W02', output)
        self.assertIn('output #944 W02: E00:W01 #9 unverified: it records no merge commit', output)

    def test_stale_evidence_is_rejected(self):
        output = self.survey('0123456789abcdef0123456789abcdef01234567')
        self.assertIn('blocked I07:E01:W02', output)
        self.assertIn('unverified: 0123456789ab is not in the checkout', output)

    def test_no_checkout_leaves_the_output_unverified(self):
        output = self.survey('produced', '--date', TODAY)
        self.assertIn('blocked I07:E01:W02', output)
        self.assertIn('unverified: no checkout to read it in', output)

    def test_an_undelivered_producer_row_blocks_without_reading_outputs(self):
        producer = epic(943, ('W01', 'Produce', '', ''))
        consumer = epic(944, ('W01', 'Consume', f"[E00:W01]({url('issues', 943)})", ''), which='07:E01')
        output = survey(staged((producer, 'In Progress'), (consumer, 'Ready')), [], *self.names)
        self.assertIn('blocked I07:E01:W01', output)
        self.assertNotIn('output ', output)


class HotFixUnits(unittest.TestCase):
    def test_a_ready_hot_fix_is_one_unit_cut_from_its_target(self):
        out = survey(staged((hotfix(4, target='workspace'), 'Ready'), (epic(9, ('W01', 'Go', '', '')), 'Backlog')))
        self.assertIn('  unit F04 #4: unlaned, coverage AC1, AC2, record 2026-10-06-4-f04-key-validation, '
                      'branch f04-key-validation, base workspace, worktree .worktrees/f04-key-validation', out)
        self.assertNotIn('unresolved', out)
        self.assertIn('available: 1', out)

    def test_target_fault_reads_the_target_alone(self):
        key, lived = ('o/r', 4), ('main', 'workspace')
        self.assertEqual(deliver.target_fault(key, '', lived, 'o/r'),
                         ('undeclared', 'its Overview names no target in one Target: line'))
        self.assertEqual(deliver.target_fault(key, 'workspace', lived, 'o/r'), ('', ''))
        self.assertEqual(deliver.target_fault(key, 'docker', lived, 'o/r')[0], 'undeclared')
        self.assertEqual(deliver.target_fault(key, 'workspace', lived, 'o/other')[0], 'unresolved')
        self.assertEqual(deliver.target_fault(key, 'docker', (), 'o/r'), ('', ''))

    def test_a_ready_hot_fix_naming_no_target_is_undeclared(self):
        out = survey(staged((hotfix(4, target=None), 'Ready')), code=1)
        self.assertIn('  undeclared F04 #4: its Overview names no target in one Target: line\n', out)
        self.assertNotIn('  unit F04', out)
        self.assertIn('undeclared: 1', out)

    def test_a_ready_hot_fix_whose_target_is_no_declared_long_lived_branch_is_undeclared(self):
        with tempfile.TemporaryDirectory() as tmp:
            names = declared(Path(tmp), 'main', 'workspace')
            git(Path(names[1]), 'remote', 'add', 'origin', 'git@github.com:o/r.git')
            out = survey(staged((hotfix(4, target='feature/x'), 'Ready'), (hotfix(5, target='workspace'), 'Ready')),
                         None, *names, code=1)
        self.assertIn('  undeclared F04 #4: its target feature/x is no long-lived branch config/branches declares',
                      out)
        self.assertNotIn('  unit F04', out)
        self.assertIn('  unit F05 #5:', out)
        self.assertIn('base workspace', out)
        self.assertIn('undeclared: 1', out)

    def test_a_target_is_checked_against_the_tooling_branch_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / 'checkout'
            checkout.mkdir()
            git(checkout, 'init')
            git(checkout, 'commit', '--allow-empty', '-m', 'product')
            git(checkout, 'remote', 'add', 'origin', 'git@github.com:o/r.git')
            git(checkout, 'checkout', '-q', '--orphan', 'workspace')
            stated = commit_branches(checkout, 'main', 'workspace')
            tooling(checkout, stated)
            git(checkout, 'checkout', '-q', 'main')
            out = survey(staged((hotfix(4, target='main'), 'Ready'), (hotfix(5, target='feature/x'), 'Ready')),
                         None, '--project', str(checkout), code=1)
        self.assertIn(f'source: config/branches at {stated} in ', out)
        self.assertIn('  unit F04 #4:', out)
        self.assertIn('  undeclared F05 #5: its target feature/x is no long-lived branch config/branches declares',
                      out)

    def test_a_passed_pull_request_into_an_undeclared_target_is_no_merge_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            names = declared(Path(tmp), 'main', 'workspace')
            git(Path(names[1]), 'remote', 'add', 'origin', 'git@github.com:o/r.git')
            pulls = [pr(951, '[F04] Reject Bad Keys', body=PLAN, base='feature/x'),
                     pr(952, '[F05] Reject Bad Keys', body=PLAN, base='workspace')]
            out = survey(staged((hotfix(4, target='feature/x'), 'In Progress'),
                                (hotfix(5, target='workspace'), 'In Review')),
                         pulls, *names, held=(links(951, 4), links(952, 5)), code=1)
        self.assertNotIn('merge #951', out)
        self.assertIn('  undeclared F04 #4: its target feature/x is no long-lived branch config/branches declares', out)
        self.assertIn('  merge #952 F05: base workspace', out)

    def test_a_hot_fix_of_another_repository_is_unresolved_without_failing_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            names = declared(Path(tmp), 'main', 'workspace')
            git(Path(names[1]), 'remote', 'add', 'origin', 'https://github.com/o/r.git')
            out = survey(staged((hotfix(4, target='feature/x', repo='o/s'), 'Ready')), None, *names)
        self.assertIn('  unresolved: F04 #4: its target feature/x is unchecked: config/branches is read in o/r', out)
        self.assertNotIn('  unit F04', out)
        self.assertIn('undeclared: 0', out)

    def test_a_hot_fix_in_progress_is_held_by_its_dispatch(self):
        out = survey(staged((hotfix(4), 'In Progress')), None)
        self.assertIn('  hold F04 #4: In Progress', out)
        self.assertNotIn('  unit ', out)

    def test_a_hot_fix_in_backlog_or_closed_is_not_offered(self):
        closed = hotfix(5)
        closed['state'] = 'closed'
        out = survey(staged((hotfix(4), 'Backlog'), (closed, 'Ready')), None)
        self.assertNotIn('F04', out)
        self.assertNotIn('F05', out)

    def test_an_open_pull_request_that_links_without_delivering_still_makes_it_running(self):
        out = survey(staged((hotfix(4), 'Ready')), [pr(951, 'Unrelated Work', base='workspace')], held=(links(951, 4),))
        self.assertNotIn('unit F04', out)

    def test_a_backlog_or_held_hot_fix_raises_nothing_unresolved(self):
        out = survey(staged((hotfix(4), 'Backlog'), (hotfix(5), 'In Progress')))
        self.assertNotIn('unresolved', out)
        self.assertIn('  hold F05 #5: In Progress', out)

    def test_a_passed_hot_fix_pull_request_into_its_target_is_a_merge_candidate(self):
        pulls = [pr(951, '[F04] Reject Bad Keys', body=PLAN, base='workspace'),
                 pr(952, '[F04] Reject Bad Keys', body=PLAN, base='main'),
                 pr(953, '[F09] Reject Bad Keys', body=PLAN, base='workspace'),
                 pr(954, '[F04] Reject Bad Keys', base='workspace'),
                 pr(955, '[F04] Reject Bad Keys', body=PLAN, base='workspace')]
        out = survey(staged((hotfix(4, target='workspace'), 'In Review')), pulls,
                     held=tuple(links(n, 4) for n in (951, 952, 953, 954)))
        self.assertIn('  merge #951 F04: base workspace', out)
        for number in (952, 953, 954, 955):
            self.assertNotIn(f'merge #{number}', out)

    def test_a_ready_hot_fix_pull_request_is_no_merge_candidate_until_its_hot_fix_stands_in_review(self):
        pulls = [pr(951, '[F04] Reject Bad Keys', body=PLAN, base='workspace')]
        for held in ('In Progress', 'Ready'):
            with self.subTest(held=held):
                out = survey(staged((hotfix(4, target='workspace'), held)), pulls, held=(links(951, 4),))
                self.assertNotIn('merge #951', out)

    def test_a_draft_hot_fix_pull_request_is_never_a_merge_candidate(self):
        pulls = [pr(951, '[F04] Reject Bad Keys', body=PLAN, base='workspace', draft=True)]
        out = survey(staged((hotfix(4, target='workspace'), 'In Progress')), pulls, held=(links(951, 4),))
        self.assertNotIn('merge #951', out)
        self.assertIn('merge: 0', out)

    def test_a_ready_hot_fix_with_an_open_draft_is_running_and_not_offered(self):
        pulls = [pr(951, '[F04] Reject Bad Keys', base='workspace', draft=True)]
        out = survey(staged((hotfix(4, target='workspace'), 'Ready')), pulls, held=(links(951, 4),))
        self.assertNotIn('F04', out.split('  available:')[0])

    def test_a_hot_fix_an_open_pull_request_links_is_running(self):
        out = survey(staged((hotfix(4), 'Ready'), (hotfix(5), 'In Progress')),
                     [pr(951, '[F04] Reject Bad Keys', base='main'), pr(952, '[F05] Reject Bad Keys', base='main')], held=(links(951, 4), links(952, 5)))
        self.assertNotIn('unit F04', out)
        self.assertNotIn('hold F05', out)
        self.assertNotIn('unrecorded', out.split('available:')[0])

    def test_a_merged_pull_request_that_does_not_deliver_the_hot_fix_leaves_it_recorded(self):
        merged = '2026-11-01T00:00:00Z'
        out = survey(staged((hotfix(4), 'Ready')),
                     [pr(951, '[I07:E00] Other Work', merged, base='i07/e00/main'),
                      pr(952, '[F04] Reject Bad Keys', merged, base='workspace'),
                      pr(953, '[F09] Reject Bad Keys', merged, base='main')], held=(links(951, 4), links(952, 4), links(953, 4)))
        self.assertNotIn('  unrecorded', out)
        self.assertIn('unit F04 #4', out)

    def test_an_open_hot_fix_a_merged_pull_request_links_is_unrecorded(self):
        out = survey(staged((hotfix(4), 'In Progress')),
                     [pr(951, '[F04] Reject Bad Keys', '2026-11-01T00:00:00Z', base='main')], held=(links(951, 4),))
        self.assertIn('  unrecorded F04 #4: #951 merged', out)
        self.assertNotIn('hold F04', out)
        self.assertIn('unrecorded: 1', out)

    def test_a_pull_request_closed_unmerged_leaves_the_hot_fix_free(self):
        out = survey(staged((hotfix(4), 'Ready')), [pr(951, '[F04] Reject Bad Keys', base='main', state='closed')], held=(links(951, 4),))
        self.assertIn('unit F04 #4', out)


class LaneAdmission(unittest.TestCase):
    @staticmethod
    def laned(content, **lanes):
        lines = content['body'].splitlines()
        for position, line in enumerate(lines):
            if not line.startswith('|'):
                continue
            values = [value.strip() for value in line.strip('|').split('|')]
            task_id = values[0].split(']')[0].lstrip('[')
            if task_id in lanes:
                values[-2] = lanes[task_id]
                lines[position] = '| ' + ' | '.join(values) + ' |'
        content['body'] = '\n'.join(lines)
        return content

    @staticmethod
    def offered(output):
        return [line.strip() for line in output.splitlines()
                if line.startswith('  unit ')]

    def test_lane_requests_admit_free_units_in_survey_order(self):
        content = self.laned(epic(943, ('W01', 'First', '', ''), ('W02', 'Second', '', ''),
                                  ('W03', 'Third', '', '')), W01='2', W03='1')
        entries = staged((content, 'Ready'))
        cases = [((), ['W01: lane 2', 'W02: unlaned', 'W03: lane 1']),
                 (('--lane', '1'), ['W02: unlaned', 'W03: lane 1']),
                 (('--lane', '2'), ['W01: lane 2', 'W02: unlaned'])]
        for args, expected in cases:
            with self.subTest(args=args):
                output = survey(entries, None, *args)
                found = [line.split('I07:E00:')[1].split(', coverage')[0]
                         for line in self.offered(output)]
                self.assertEqual(found, expected)
                self.assertIn(f'available: {len(expected)}', output)

    def test_lane_is_board_wide_and_preserves_opaque_spelling(self):
        first = self.laned(epic(943, ('W01', 'First', '', ''), which='07:E00'), W01='02')
        second = self.laned(epic(944, ('W01', 'Second', '', ''), which='07:E01'), W01='02')
        entries = staged((first, 'Ready'), (second, 'In Progress'))
        self.assertEqual(len(self.offered(survey(entries, None, '--lane', '02'))), 2)
        self.assertEqual(self.offered(survey(entries, None, '--lane', '2')), [])

    def test_table_lane_applies_to_linked_and_unplanned_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engineering, ids = planned(root, ('W01', 'workspace:skills/plan.py'))
            content = self.laned(epic(943, (ids['W01'], 'Planned', '', ''),
                                      ('W02', 'Unplanned', '', '')), W01='1', W02='2')
            entries = staged((content, 'Ready'))
            first = survey(entries, None, *engineering, '--lane', '1')
            second = survey(entries, None, *engineering, '--lane', '2')
        self.assertIn('unit I07:E00:W01: lane 1,', first)
        self.assertNotIn('unit I07:E00:W02:', first)
        self.assertIn('unit I07:E00:W02: lane 2,', second)
        self.assertNotIn('unit I07:E00:W01:', second)

    def test_joined_units_admit_equal_lanes_and_all_empty_cells(self):
        for lane, requested in [('2', ('--lane', '2')), ('', ())]:
            with self.subTest(lane=lane):
                content = self.laned(epic(943, ('W01', 'One', '', 'W02'),
                                          ('W02', 'Two', '', 'W01')), W01=lane, W02=lane)
                output = survey(staged((content, 'Ready')), None, *requested)
                self.assertIn('unit I07:E00:W01+W02:', output)
                self.assertIn('available: 1', output)

    def test_split_joined_lanes_fail_even_outside_the_requested_lane(self):
        for second in ['2', '']:
            with self.subTest(second=second):
                content = self.laned(epic(943, ('W01', 'One', '', 'W02'),
                                          ('W02', 'Two', '', 'W01')), W01='1', W02=second)
                output = survey(staged((content, 'Ready')), None, '--lane', '3', code=1)
                self.assertIn('invalid I07:E00:W01+W02: joined unit has different Lane cells', output)
                self.assertIn('W01 = 1', output)
                self.assertIn(f'W02 = {second or "empty"}', output)
                self.assertIn('move a lane or unjoin', output)
                self.assertEqual(self.offered(output), [])
                self.assertIn('invalid: 1', output)

    def test_raw_malformed_lanes_fail_without_becoming_unlaned(self):
        for bad in ['[2](https://example.test)', '`2`', 'lane 2', '-2', '2.5']:
            with self.subTest(bad=bad):
                content = self.laned(epic(943, ('W01', 'One', '', ''),
                                          ('W02', 'Two', '', '')), W01=bad)
                output = survey(staged((content, 'Ready')), None, '--lane', '3', code=1)
                self.assertIn('invalid I07:E00:W01: Lane must be a bare decimal index', output)
                self.assertNotIn('unit I07:E00:W01:', output)
                self.assertIn('unit I07:E00:W02: unlaned,', output)
                self.assertIn('invalid: 1', output)

    def test_two_malformed_joined_rows_count_as_one_invalid_unit(self):
        content = self.laned(epic(943, ('W01', 'One', '', 'W02'),
                                  ('W02', 'Two', '', 'W01')), W01='`1`', W02='`2`')
        output = survey(staged((content, 'Ready')), code=1)
        self.assertIn('invalid I07:E00:W01:', output)
        self.assertIn('invalid I07:E00:W02:', output)
        self.assertIn('invalid: 1', output)

    def test_holds_blockers_and_merge_candidates_remain_visible_across_lanes(self):
        content = self.laned(epic(943, (f'[W01]({RECORDS}/held/)', 'Held', '', ''),
                                  ('W02', 'Blocked', 'W01', ''),
                                  ('W03', 'Missing', 'W99', '')), W01='2', W02='2', W03='2')
        pull = pr(951, '[I07:E00] Passing Work', body=PLAN, base='i07/e00/main')
        output = survey(staged((content, 'Ready')), [pull], '--lane', '1', code=1)
        self.assertIn('hold I07:E00:W01:', output)
        self.assertIn('blocked I07:E00:W02: depends on W01', output)
        self.assertIn('unresolvable I07:E00:W03: W99 cannot resolve', output)
        self.assertIn('merge #951', output)
        self.assertEqual(self.offered(output), [])

    def test_unlaned_hot_fixes_are_admitted_with_or_without_a_lane(self):
        for args in [(), ('--lane', '1')]:
            with self.subTest(args=args):
                output = survey(staged((hotfix(4, target='workspace'), 'Ready')), None, *args)
                self.assertIn('unit F04 #4: unlaned, coverage AC1, AC2,', output)

    def test_cli_refuses_non_index_lane_arguments(self):
        for lane in ['', '-1', '1.5', 'lane 1', '`1`', '١']:
            with self.subTest(lane=lane):
                done = run('deliver.py', '--lane', lane)
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
                self.assertIn('--lane must be a bare decimal index', done.stderr)


class LaneCellPreservation(unittest.TestCase):
    def assert_lane_rows(self, body, expected):
        lines = [line for line in body.splitlines() if line.startswith('|')]
        header = [value.strip() for value in lines[0].strip('|').split('|')]
        self.assertEqual(header[-3:], ['Joins', 'Lane', 'Done'])
        actual = {}
        for line in lines[2:]:
            values = [value.strip() for value in line.strip('|').split('|')]
            ident = values[0].split(']')[0].lstrip('[')
            actual[ident] = (values[-2], values[-1])
        self.assertEqual(actual, expected)

    def test_reserve_and_release_keep_lanes_attached_to_each_row(self):
        source = epic(943, ('W01', 'Queue plan', '', ''), ('W02', 'Dispatch', '', ''))
        source['body'] = source['body'].replace(
            '| W01 | Queue plan | AC1 |  |  | | |',
            '| W01 | Queue plan | AC1 | | | 2 | |')
        self.assert_lane_rows(source['body'], {'W01': ('2', ''), 'W02': ('', '')})
        report, reserved, code = edit(source, '--reserve', 'W01,W02', '--records', RECORDS)
        self.assertEqual(code, 0, report)
        self.assert_lane_rows(reserved, {'W01': ('2', ''), 'W02': ('', '')})
        source['body'] = reserved
        folders = {f'{TODAY}-943-i07-e00-w01-queue-plan': record('W01'),
                   f'{TODAY}-943-i07-e00-w02-dispatch': record('W02')}
        report, released, code = edit(source, '--release', 'W01,W02', records=folders)
        self.assertEqual(code, 0, report)
        self.assert_lane_rows(released, {'W01': ('2', ''), 'W02': ('', '')})
        self.assertIn('/w01.md)', released)
        self.assertIn('/w02.md)', released)

    def test_a_joined_reservation_and_release_keep_both_lane_cells(self):
        source = epic(943, ('W01', 'Queue plan', '', 'W02'), ('W02', 'Dispatch', '', 'W01'))
        source['body'] = source['body'].replace('| W02 | | |', '| W02 | 2 | |').replace(
            '| W01 | | |', '| W01 | 2 | |')
        report, reserved, code = edit(source, '--reserve', 'W01,W02', '--records', RECORDS)
        self.assertEqual(code, 0, report)
        self.assert_lane_rows(reserved, {'W01': ('2', ''), 'W02': ('2', '')})
        source['body'] = reserved
        folder = f'{TODAY}-943-i07-e00-w01-queue-plan'
        report, released, code = edit(source, '--release', 'W01,W02',
                                      records={folder: record('W01', 'W02')})
        self.assertEqual(code, 0, report)
        self.assert_lane_rows(released, {'W01': ('2', ''), 'W02': ('2', '')})


def stub_kind(tag: str = 'S01', state: str = 'unit', base: str = 'workspace') -> types.ModuleType:
    """A kind module whose issues are titled [S01] and whose every pull request so titled delivers them."""
    module = types.ModuleType('stubkind')
    module.tag = lambda item: tag if (item.get('title') or '').startswith(f'[{tag}]') else None
    module.target = lambda found: base
    module.linking_pulls = lambda prs, key: [p for p in prs if module.tag(p)]
    module.delivering_pulls = lambda prs, key, found: [p for p in prs if module.tag(p)]
    module.unit_state = lambda found, held, linking, delivering: state
    return module


class KindRegistry(unittest.TestCase):
    def test_a_registered_kind_reaches_the_survey_through_the_registry(self):
        stub = stub_kind()
        found = issue(4, '[S01] Stub Work: Run It', body='- [ ] **AC1.** Holds.\n')
        pulls = [pr(951, '[S01] Stub Work', body=PLAN, base='workspace')]
        with mock.patch.dict(kinds.KINDS, {'stub': 'stubkind'}), mock.patch.dict(sys.modules, {'stubkind': stub}):
            lines, available, *_ = deliver.kind_units({('o/r', 4): found}, {}, [], 'o/r', TODAY, (), '')
            passed = deliver.passed_pulls({('o/r', 4): found}, {('o/r', 4): 'In Review'}, pulls,
                                          ('workspace',), 'o/r')
            merges = deliver.merge_lines(passed, Reviews([reviewed(pull) for pull in pulls]))
        self.assertEqual(available, 1)
        self.assertEqual([line.split(', record')[0] for line in lines],
                         ['  unit S01 #4: unlaned, coverage AC1'])
        self.assertEqual(merges, (['  merge #951 S01: base workspace'], []))

    def test_each_state_a_kind_reads_prints_its_line(self):
        found = issue(4, '[S01] Stub Work: Run It')
        for state, line in (('hold', '  hold S01 #4: In Progress'), ('running', None), (None, None)):
            with self.subTest(state=state), mock.patch.dict(kinds.KINDS, {'stub': 'stubkind'}), \
                    mock.patch.dict(sys.modules, {'stubkind': stub_kind(state=state)}):
                lines, available, *_ = deliver.kind_units({('o/r', 4): found}, {}, [], 'o/r', TODAY, (), '')
                self.assertEqual(lines, [line] if line else [])
                self.assertEqual(available, 0)

    def test_a_kind_naming_no_target_offers_no_unit(self):
        found = issue(4, '[S01] Stub Work: Run It')
        with mock.patch.dict(kinds.KINDS, {'stub': 'stubkind'}), \
                mock.patch.dict(sys.modules, {'stubkind': stub_kind(base='')}):
            lines, available, undeclared, *_ = deliver.kind_units({('o/r', 4): found}, {}, [], 'o/r', TODAY, (), '')
        self.assertEqual((available, undeclared), (0, 1))
        self.assertTrue(lines[0].startswith('  undeclared S01 #4: '), lines)


class SharedRules(unittest.TestCase):
    def test_deliver_reaches_tag_parsing_identity_and_execution_order_through_their_single_homes(self):
        self.assertIs(deliver.tags, title_tags.tags)
        self.assertIs(deliver.issue_key, issue_records.issue_key)
        self.assertIs(deliver.execution_key, priority.execution_key)
        for copy in ('key_of', 'PREFIX'):
            with self.subTest(copy=copy):
                self.assertFalse(hasattr(deliver, copy))


if __name__ == '__main__':
    unittest.main()
