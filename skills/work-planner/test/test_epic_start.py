"""epic_start: an initiative declaring it starts each epic from its reviewed prerequisites, or each task from the
merged tasks it names, on a base carrying theirs, and any other initiative waits for the merge, as every script
reads the one rule.

The plan is a chain, E02 on E01 on E00, in a checkout whose remote heads hold E00's reviewed base,
one commit past main. Each reading runs the script a mode runs.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

from fixtures import SCRIPTS, declared, epic_body, git, initiative_body, issue, item, pr, run, url

sys.path.insert(0, str(SCRIPTS))
import epic_start  # noqa: E402
import review_records  # noqa: E402
from board import Board  # noqa: E402
from issue_records import issue_key  # noqa: E402
from review_records import carried as carried_bases  # noqa: E402

FIELDS = [{'id': 7, 'name': 'Status', 'options': [
    {'name': name, 'id': n} for n, name in enumerate(('Backlog', 'Ready', 'In Progress', 'In Review', 'Done'), 1)]}]
EARLY = 'Epic start: `reviewed`'
MERGED = 'Epic start: `merged`'
NUMBERS = {'e00': 10, 'e01': 11, 'e02': 12}


class Chain(unittest.TestCase):
    """The board, pull requests, reviews and checkout of the chain, and the scripts run over them."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.checkout = Path(declared(self.root, 'main')[1])
        self.main = git(self.checkout, 'rev-parse', 'HEAD')
        self.point('main', self.main)
        self.e00 = self.commit(self.main, 'produced')
        self.point('i07/e00/main', self.e00)
        self.point('i07/e01/main', self.e00)
        self.declaration = EARLY
        self.others = []
        self.epics = {'e00': self.epic(2, 'E00', ticked=True), 'e01': self.epic(3, 'E01'),
                      'e02': self.epic(4, 'E02')}
        self.status = {'e00': 'In Review', 'e01': 'Ready', 'e02': 'Ready'}
        self.pulls = {'e00': self.review('e00', self.e00)}
        self.records = {'e00': self.record('e00')}
        self.checks = {'e00': 'SUCCESS'}

    def epic(self, number: int, which: str, ticked: bool = False, depends: str = '') -> dict:
        body = epic_body(('W01', 'Work', depends))
        found = issue(number, f'[I07:{which}] Epic {number}: Work', labels=('priority: 1',),
                      body=body.replace('- [ ] **AC', '- [x] **AC') if ticked else body)
        found['assignees'] = [{'login': 'me'}]
        return found

    def point(self, branch: str, commit: str) -> None:
        git(self.checkout, 'update-ref', f'refs/remotes/origin/{branch}', commit)

    def commit(self, parent: str, name: str) -> str:
        """A commit adding one file on parent."""
        git(self.checkout, 'checkout', '--detach', parent)
        (self.checkout / name).write_text(name)
        git(self.checkout, 'add', name)
        git(self.checkout, 'commit', '-m', name)
        return git(self.checkout, 'rev-parse', 'HEAD')

    def review(self, which: str, head: str) -> dict:
        """The epic's open review pull request at head."""
        pull = pr(NUMBERS[which], f'[I07:{which.upper()}] Integration', base='main', head=f'i07/{which}/main',
                  body=f'## References\n\n[Agent review](https://github.com/o/r/blob/engineering/{which}.json)\n')
        pull['head']['sha'], pull['base']['sha'] = head, self.main
        return pull

    def record(self, which: str, **prerequisites: str) -> dict:
        """The agent review record current for the epic's review, naming each prerequisite epic's base head."""
        pull = self.pulls[which]
        found = {'pull_request': pull['html_url'], 'head': pull['head']['sha'], 'base': pull['base']['sha'],
                 'url': f'https://github.com/o/r/blob/engineering/{which}.json', 'reviewer': 'agent',
                 'reviewed_at': '2026-12-28T10:00:00Z', 'scope': 'Complete diff.', 'criteria': 'AC1 verified.',
                 'validation': 'Suite passed.', 'findings': []}
        if prerequisites:
            found['prerequisites'] = {f'i07/{name}/main': sha for name, sha in prerequisites.items()}
        return found

    def deliver_e00(self) -> None:
        """E00's review merged and its issue closed as completed."""
        self.epics['e00'].update(state='closed', state_reason='completed')
        self.pulls['e00'].update(state='closed', merged_at='2026-12-28T12:00:00Z')

    def hand_off_e01(self) -> None:
        """E01 delivered on a base carrying E00's, and reviewed."""
        self.e01 = self.commit(self.e00, 'second')
        self.point('i07/e01/main', self.e01)
        self.epics['e01'] = self.epic(3, 'E01', ticked=True)
        self.status['e01'] = 'In Review'
        self.pulls['e01'] = self.review('e01', self.e01)
        self.records['e01'] = self.record('e01', e00=self.e00)
        self.checks['e01'] = 'SUCCESS'
        self.point('i07/e02/main', self.e01)

    def initiative(self) -> dict:
        rows = initiative_body((f"[E00]({url('issues', 2)})", ''), (f"[E01]({url('issues', 3)})", 'E00'),
                               (f"[E02]({url('issues', 4)})", 'E01'))
        return self.planned(rows)

    def planned(self, rows: str) -> dict:
        return issue(1, '[I07] Queue Plan: Initiative', labels=('priority: 3',),
                     body=f'## Overview\n\nGoal.\n\n{self.declaration}\n\n{rows}')

    def write(self) -> dict[str, str]:
        """Every input file the scripts take, by name."""
        items = []
        for n, (content, status) in enumerate([(self.initiative(), 'In Progress')]
                                              + [(self.epics[e], self.status[e]) for e in self.epics]
                                              + [(other, 'In Progress') for other in self.others]):
            content['id'] = 1000 + n
            items.append({**item(content, status), 'id': 100 + n})
        held = {'items': items, 'fields': FIELDS, 'reviews': list(self.records.values()),
                'links': [{'repo': 'o/r', 'number': NUMBERS[e], 'closingIssuesReferences': [],
                           **({'checks': {'head': p['head']['sha'], 'state': self.checks[e]}}
                              if e in self.checks else {})} for e, p in self.pulls.items()]}
        paths = {}
        for name, value in held.items():
            paths[name] = str(self.root / f'{name}.json')
            Path(paths[name]).write_text(json.dumps(value))
        paths['prs'] = str(self.root / 'prs.json')
        Path(paths['prs']).write_text(''.join(json.dumps(p) + '\n' for p in self.pulls.values()))
        for n, content in enumerate([self.initiative(), *self.epics.values(), *self.others]):
            Path(self.root, f'issue-{n + 1}.json').write_text(json.dumps(content))
        return paths

    def survey(self) -> str:
        """The delivery survey."""
        paths = self.write()
        done = run('deliver.py', '--items', paths['items'], '--prs', paths['prs'], '--links', paths['links'],
                   '--agent-reviews', paths['reviews'], '--project', str(self.checkout),
                   '--bases', 'i07/e00/main,i07/e01/main,i07/e02/main', '--date', '2026-12-28')
        self.assertEqual(done.stderr, '')
        return done.stdout

    def queue(self) -> str:
        """The board queue."""
        paths = self.write()
        done = run('board-queue.py', '--items', paths['items'], '--prs', paths['prs'], '--links', paths['links'],
                   '--agent-reviews', paths['reviews'], '--board', 'users/o/projectsV2/9', '--fields',
                   paths['fields'], '--out', str(self.root / 'out'), '--assignee', 'me')
        self.assertEqual(done.stderr, '')
        return done.stdout

    def place(self, *args: str):
        """The Status calls a dispatch settles."""
        paths = self.write()
        return run('deliver.py', '--items', paths['items'], '--prs', paths['prs'], '--agent-reviews',
                   paths['reviews'], '--board', 'users/o/projectsV2/9', '--fields', paths['fields'], '--out',
                   str(self.root / 'out'), '--assignee', 'me', *args)

    def sync_board(self):
        """The sync board, given every epic."""
        paths = self.write()
        return run('board.py', str(self.root / 'issue-1.json'), '--epics',
                   *(str(self.root / f'issue-{n}.json') for n in (2, 3, 4)), '--prs', paths['prs'], '--links',
                   paths['links'], '--agent-reviews', paths['reviews'], '--board', 'users/o/projectsV2/9',
                   '--fields', paths['fields'], '--items', paths['items'], '--out', str(self.root / 'out'),
                   '--assignee', 'me')

    def assert_start(self, starts: bool) -> None:
        """Both the survey and the queue let E01 start, or neither does."""
        survey, queue = self.survey(), self.queue()
        self.assertEqual('  unit I07:E01:W01' in survey, starts, survey)
        self.assertEqual('blocked I07:E01:W01: prerequisite epic' in survey, not starts, survey)
        self.assertEqual('Ready → Backlog' in '\n'.join(l for l in queue.splitlines() if '#3 ' in l), not starts, queue)


class Declaration(unittest.TestCase):
    """The Epic start: line of the Overview."""

    def body(self, *lines: str) -> dict:
        return issue(1, '[I07] Queue Plan: Initiative', body='## Overview\n\nGoal.\n\n' + '\n\n'.join(lines))

    def test_the_line_declares_it_and_its_absence_does_not(self):
        for lines, start in (((EARLY,), 'reviewed'), ((MERGED,), 'merged'), ((), '')):
            with self.subTest(lines=lines):
                self.assertEqual(epic_start.start(self.body(*lines)), start)
                self.assertEqual(epic_start.faults(self.body(*lines)), [])

    def test_a_line_of_another_form_is_a_fault_format_reports(self):
        for line in ('Epic start: reviewed', '- Epic start: `merged`', '**Epic start:** `reviewed`',
                     'Epic start: `delivered`', 'Epic start: `Merged`', f'{EARLY}\n\n{EARLY}',
                     f'{MERGED}\n\n{EARLY}'):
            with self.subTest(line=line), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp, 'issue.json')
                path.write_text(json.dumps(self.body(line)))
                found = epic_start.faults(self.body(line))
                self.assertEqual(len(found), 1)
                self.assertIn(found[0], run('format.py', str(path)).stdout)

    def test_only_a_line_of_the_declared_form_starts_epics_early(self):
        for line in ('Epic start: reviewed', '- Epic start: `merged`', 'Epic start: `delivered`'):
            with self.subTest(line=line):
                self.assertEqual(epic_start.start(self.body(line)), '')

    def test_of_two_values_the_later_start_holds(self):
        self.assertEqual(epic_start.start(self.body(MERGED, EARLY)), 'reviewed')


class Gate(Chain):
    """When E01, whose initiative row names E00, can start."""

    def test_a_handed_off_prerequisite_starts_its_dependent(self):
        self.assert_start(True)

    def test_a_delivered_prerequisite_starts_its_dependent_either_way(self):
        self.deliver_e00()
        for self.declaration in (EARLY, ''):
            with self.subTest(declaration=self.declaration):
                self.assert_start(True)

    def test_without_the_declaration_a_handed_off_prerequisite_holds_it(self):
        self.declaration = ''
        self.assert_start(False)
        self.assertIn('prerequisite epic not completed', self.survey())

    def test_an_unticked_prerequisite_holds_it(self):
        self.epics['e00'] = self.epic(2, 'E00')
        self.assert_start(False)

    def test_a_missing_stale_or_failing_review_holds_it(self):
        current = self.records['e00']
        for case, records in {
                'missing': {}, 'stale': {'e00': {**current, 'head': 'c' * 40}},
                'open finding': {'e00': {**current, 'findings': [
                    {'description': 'Gap', 'severity': 'blocking', 'disposition': 'open'}]}}}.items():
            with self.subTest(case=case):
                self.records = records
                self.assert_start(False)

    def test_failing_pending_or_unread_head_checks_hold_it(self):
        for state in ('FAILURE', 'PENDING', 'ERROR', 'EXPECTED'):
            with self.subTest(state=state):
                self.checks = {'e00': state}
                self.assert_start(False)
        self.checks = {}
        self.assert_start(False)

    def test_a_head_with_no_check_starts_it(self):
        self.checks = {'e00': None}
        self.assert_start(True)

    def test_the_wait_names_the_epic_it_is_for(self):
        self.checks = {}
        self.assertIn('blocked I07:E01:W01: prerequisite epic #2 neither completed nor handed off with its agent '
                      'review and head checks passing', self.survey())

    def test_a_chain_starts_through_each_handed_off_epic(self):
        self.assertIn('blocked I07:E02:W01: prerequisite epic #3', self.survey())
        self.hand_off_e01()
        self.assertIn('  unit I07:E02:W01', self.survey())

    def test_an_epic_further_down_losing_its_handoff_holds_the_whole_chain(self):
        self.hand_off_e01()
        self.epics['e00'] = self.epic(2, 'E00')
        self.assertIn('blocked I07:E02:W01: prerequisite epic #2 neither', self.survey())

    def test_the_wait_leaves_out_an_epic_whose_own_evidence_passes(self):
        self.hand_off_e01()
        self.records['e00']['findings'] = [{'description': 'Gap', 'severity': 'blocking', 'disposition': 'open'}]
        self.assertIn('blocked I07:E02:W01: prerequisite epic #2 neither', self.survey())


class CarriedBases(Chain):
    """A dependent epic's base holds each unmerged prerequisite base, and what that base holds."""

    def test_a_base_lacking_its_prerequisite_offers_no_unit(self):
        self.point('i07/e01/main', self.main)
        self.assertIn(f'blocked I07:E01:W01: i07/e01/main lacks its prerequisite base i07/e00/main at '
                      f'{self.e00[:12]}', self.survey())

    def test_a_base_lacking_a_later_change_offers_no_unit_until_it_takes_it(self):
        changed = self.commit(self.e00, 'requested')
        self.point('i07/e00/main', changed)
        self.pulls['e00'] = self.review('e00', changed)
        self.records['e00'] = self.record('e00')
        self.assertIn('lacks its prerequisite base', self.survey())
        self.point('i07/e01/main', changed)
        self.assertIn('  unit I07:E01:W01', self.survey())

    def test_a_base_lacking_what_its_prerequisite_merged_offers_no_unit_until_it_takes_it(self):
        """The prerequisite took a change and merged before the base's next update, or the base never held it."""
        changed = self.commit(self.e00, 'requested')
        self.pulls['e00'] = self.review('e00', changed)
        self.deliver_e00()
        self.point('main', changed)
        for held in (self.e00, self.main):
            with self.subTest(held=held):
                self.point('i07/e01/main', held)
                self.assertIn(f'blocked I07:E01:W01: i07/e01/main lacks its prerequisite base i07/e00/main at '
                              f'{changed[:12]}', self.survey())
        self.point('i07/e01/main', changed)
        self.assertIn('  unit I07:E01:W01', self.survey())

    def test_a_squash_merged_prerequisite_is_held_by_the_commit_its_merge_made(self):
        """A squash leaves the prerequisite's head out of every later base."""
        squashed = self.commit(self.main, 'squashed')
        self.deliver_e00()
        self.pulls['e00']['merge_commit_sha'] = squashed
        self.point('main', squashed)
        self.point('i07/e01/main', self.main)
        self.assertIn('lacks its prerequisite base', self.survey())
        self.point('i07/e01/main', squashed)
        self.assertIn('  unit I07:E01:W01', self.survey())

    def test_an_open_review_is_not_held_by_its_trial_merge(self):
        """GitHub gives an open pull request a merge_commit_sha too, the trial merge of its head."""
        self.pulls['e00']['merge_commit_sha'] = self.main
        self.point('i07/e01/main', self.main)
        self.assertIn('lacks its prerequisite base', self.survey())

    def test_without_the_declaration_no_merged_head_is_asked_for(self):
        self.declaration = ''
        self.deliver_e00()
        self.point('i07/e01/main', self.main)
        self.assertIn('  unit I07:E01:W01', self.survey())

    def test_only_bases_of_the_same_branch_and_repository_are_carried(self):
        review, elsewhere = self.pulls['e00'], json.loads(json.dumps(self.pulls['e00']).replace('/o/r/', '/o/other/'))
        self.assertEqual(review_records.carried('o/r', 'i07/e01/main', [review]), {'i07/e00/main': self.e00})
        self.assertEqual(review_records.carried('o/r', 'i07/e01/workflows', [review]), {})
        self.assertEqual(review_records.carried('o/r', 'i07/e01/main', [elsewhere]), {})

    def test_an_output_on_a_prerequisite_base_is_available_where_the_consumer_base_holds_it(self):
        """E00's row is delivered by a merge into its own base, which E01's row names."""
        self.epics['e00'] = self.epic(2, 'E00', ticked=True)
        self.epics['e00']['body'] = self.epics['e00']['body'].replace(
            '| W01 |', f"| [W01]({url('pull', 9)}) |").replace('| | | |', '| | | ✓ |')
        self.epics['e01'] = self.epic(3, 'E01', depends=f"[E00:W01]({url('issues', 2)})")
        work = pr(9, '[I07:E00] Work', merged='2026-12-27T00:00:00Z', base='i07/e00/main', head='i07/e00/w01-work')
        work['merge_commit_sha'] = self.e00
        work['head']['sha'] = self.e00
        self.pulls['work'], NUMBERS['work'] = work, 9
        self.addCleanup(NUMBERS.pop, 'work')
        held = self.survey()
        self.assertIn(f'available at origin/i07/e01/main {self.e00[:12]}', held)
        self.assertIn('  unit I07:E01:W01', held)
        self.point('i07/e01/main', self.main)
        lacking = self.survey()
        self.assertIn(f'absent at origin/i07/e01/main {self.main[:12]}', lacking)
        self.assertNotIn('  unit I07:E01:W01', lacking)


class OtherInitiative(Chain):
    """E00 belongs to I08, and I07's E01 names it by its issue."""

    def setUp(self):
        super().setUp()
        self.epics['e00']['title'] = '[I08:E00] Other: Work'
        self.pulls['e00']['title'] = '[I08:E00] Integration'
        self.pulls['e00']['head']['ref'] = 'i08/e00/main'
        self.other()

    def other(self, *lines: str) -> None:
        """I08's body, with the given Overview lines."""
        rows = initiative_body((f"[E00]({url('issues', 2)})", ''))
        overview = '\n\n'.join(('## Overview', 'Goal.', *lines))
        self.others = [issue(5, '[I08] Other: Initiative', labels=('priority: 3',), body=f'{overview}\n\n{rows}')]

    def initiative(self) -> dict:
        return self.planned(initiative_body((f"[E01]({url('issues', 3)})", f"[#2]({url('issues', 2)})"),
                                            (f"[E02]({url('issues', 4)})", 'E01')))

    def hand_off_e01(self) -> None:
        super().hand_off_e01()
        self.records['e01']['prerequisites'] = {'i08/e00/main': self.e00}

    def test_the_dependents_initiative_alone_decides(self):
        self.assert_start(True)
        self.declaration = ''
        self.other(EARLY)
        self.assert_start(False)

    def test_an_initiative_branch_on_either_side_holds_it(self):
        self.other('Branch: `i08/main`')
        self.pulls['e00']['base']['ref'] = 'i08/main'
        self.assert_start(False)
        self.other()
        self.pulls['e00']['base']['ref'] = 'main'
        self.declaration = f'{EARLY}\n\nBranch: `i07/main`'
        self.assert_start(False)

    def test_a_prerequisite_merged_into_its_own_initiative_branch_asks_nothing_of_the_base(self):
        """Its work reaches main with its initiative's review, so E01's base cannot hold its head."""
        self.other('Branch: `i08/main`')
        self.pulls['e00']['base']['ref'] = 'i08/main'
        self.deliver_e00()
        self.point('i07/e01/main', self.main)
        self.assertIn('  unit I07:E01:W01', self.survey())

    def test_the_survey_names_a_record_missing_further_down_the_chain(self):
        """E00 is built on an epic the run was not given, as one closed and off the board."""
        rows = initiative_body((f"[E00]({url('issues', 2)})", f"[#9]({url('issues', 9)})"))
        self.others[0]['body'] = f'## Overview\n\n{EARLY}\n\n{rows}'
        survey = self.survey()
        self.assertIn('#2: prerequisite epic #9 is not given', survey)
        self.assertNotIn('neither completed nor handed off', survey)

    def test_the_survey_names_an_initiative_it_was_not_given(self):
        self.others = []
        self.assertIn('#2: the initiative of prerequisite epic #2 is not given', self.survey())

    def sync(self, *others: int):
        """The sync board run over I07, given each named issue with --others."""
        paths = self.write()
        return run('board.py', str(self.root / 'issue-1.json'), '--epics', str(self.root / 'issue-3.json'),
                   str(self.root / 'issue-4.json'), '--others', *(str(self.root / f'issue-{n}.json') for n in others),
                   '--prs', paths['prs'], '--links', paths['links'], '--agent-reviews', paths['reviews'], '--board',
                   'users/o/projectsV2/9', '--fields', paths['fields'], '--items', paths['items'], '--out',
                   str(self.root / 'out'), '--assignee', 'me')

    def test_the_sync_board_names_each_missing_record_and_keeps_the_status(self):
        self.hand_off_e01()
        for others, missing in (((), 'prerequisite epic #2 is not given'),
                                ((2,), 'the initiative of prerequisite epic #2 is not given')):
            with self.subTest(others=others):
                done = self.sync(*others)
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertIn(f'#3: {missing}', done.stdout + done.stderr)
                self.assertNotIn('#3 [I07:E01]', done.stdout)
        done = self.sync(2, 5)
        self.assertNotIn('not given', done.stdout + done.stderr)
        self.assertNotIn('handoff blocked', done.stdout + done.stderr)
        self.pulls.pop('e00')
        self.assertIn('#3: no review pull request of prerequisite epic #2 is given', self.sync(2, 5).stdout)


class ReviewCurrency(Chain):
    """An epic review's agent review holds for the prerequisite heads it names."""

    def setUp(self):
        super().setUp()
        self.hand_off_e01()

    def test_a_change_to_a_prerequisite_makes_each_carrying_review_stale(self):
        done = self.place('--review', '3')
        self.assertEqual(done.returncode, 0, done.stderr)
        changed = self.commit(self.e00, 'requested')
        self.pulls['e00'] = self.review('e00', changed)
        done = self.place('--review', '3')
        self.assertEqual(done.returncode, 1)
        self.assertIn(f'stale agent review: its unmerged prerequisite bases are i07/e00/main {changed}', done.stderr)

    def test_a_change_two_epics_down_makes_the_top_review_stale(self):
        head = self.commit(self.e01, 'third')
        self.epics['e02'] = self.epic(4, 'E02', ticked=True)
        self.pulls['e02'] = self.review('e02', head)
        self.records['e02'] = self.record('e02', e00=self.e00, e01=self.e01)
        self.assertEqual(self.place('--review', '4').returncode, 0)
        self.records['e02'] = self.record('e02', e01=self.e01)
        self.assertIn('stale agent review', self.place('--review', '4').stderr)

    def test_the_review_validation_takes_the_prerequisite_reviews(self):
        self.write()
        paths = {}
        for name in ('e00', 'e01'):
            paths[name] = self.root / f'{name}-pr.json'
            paths[name].write_text(json.dumps(self.pulls[name]))
        given = ('--pr', str(paths['e01']), '--agent-reviews', str(self.root / 'reviews.json'))
        self.assertEqual(run('agent_review.py', *given, '--prerequisites', str(paths['e00'])).returncode, 0)
        self.assertIn('its unmerged prerequisite bases are none', run('agent_review.py', *given).stdout)

    def test_the_sync_board_reads_the_same_currency(self):
        self.assertNotIn('handoff blocked', self.sync_board().stdout)
        self.records['e01'] = self.record('e01', e00='c' * 40)
        self.assertIn('#3: #11: stale agent review', self.sync_board().stdout)


class DraftHold(Chain):
    """The review of an epic built on an unmerged one stays draft."""

    def test_a_handoff_names_what_its_draft_waits_for(self):
        self.hand_off_e01()
        done = self.place('--review', '3')
        self.assertIn('  draft #3: its review waits for #10\n', done.stdout)

    def test_a_review_waits_for_a_prerequisite_on_another_branch(self):
        """E00 changes workflows alone, so E01's base on main carries nothing and its record names nothing."""
        self.hand_off_e01()
        self.pulls['e00']['head']['ref'], self.pulls['e00']['base']['ref'] = 'i07/e00/workflows', 'workflows'
        self.records['e01'] = self.record('e01')
        done = self.place('--review', '3')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('  draft #3: its review waits for #10\n', done.stdout)

    def test_a_merged_prerequisite_whose_issue_is_still_open_is_not_waited_for(self):
        self.hand_off_e01()
        self.pulls['e00'].update(state='closed', merged_at='2026-12-28T12:00:00Z')
        self.records['e01'] = self.record('e01')
        done = self.place('--review', '3')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn('  draft ', done.stdout)

    def test_a_handoff_names_the_prerequisite_review_it_was_not_given(self):
        self.hand_off_e01()
        self.pulls.pop('e00')
        self.assertIn('no review pull request of prerequisite epic o/r#2 is given; handoff blocked',
                      self.place('--review', '3').stderr)

    def test_an_epic_with_every_prerequisite_merged_waits_for_none(self):
        self.assertNotIn('  draft ', self.place('--review', '2').stdout)

    def test_a_merged_prerequisite_leaves_the_review_stale_until_the_base_takes_the_target(self):
        """The merge moves main, so the review's target changes and its record no longer names it."""
        self.hand_off_e01()
        self.deliver_e00()
        self.pulls['e01']['base']['sha'] = self.e00
        self.assertIn('stale agent review: integration head or target changed', self.place('--review', '3').stderr)
        self.records['e01'] = self.record('e01')
        done = self.place('--review', '3')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn('  draft ', done.stdout)


class TaskStart(Chain):
    """Epics linked by single tasks alone: E01's W01 names E00's, and E02's W01 names E01's. E00 has merged its
    W01 into its own base, its W02 is unstarted, and its draft review has no agent review."""

    def setUp(self):
        super().setUp()
        self.declaration = MERGED
        self.epics = {'e00': self.tasked(2, 'E00', ('W01', 9, ''), ('W02', None, '')),
                      'e01': self.tasked(3, 'E01', ('W01', None, self.named('E00', 2)), ('W02', None, '')),
                      'e02': self.tasked(4, 'E02', ('W01', None, self.named('E01', 3)))}
        self.status = {'e00': 'In Progress', 'e01': 'Ready', 'e02': 'Ready'}
        self.records, self.checks = {}, {}
        self.pulls['work0'] = self.work('work0', 9, 'E00', self.e00)

    def named(self, epic: str, number: int) -> str:
        return f"[{epic}:W01]({url('issues', number)})"

    def tasked(self, number: int, which: str, *rows: tuple[str, int | None, str], ticked: bool = False) -> dict:
        """An epic of (task, the merged pull request delivering it, depends on) rows."""
        found = self.epic(number, which, ticked)
        body = epic_body(*((f"[{task}]({url('pull', pull)})" if pull else task, 'Work', depends)
                           for task, pull, depends in rows))
        found['body'] = body.replace('- [ ] **AC', '- [x] **AC') if ticked else body
        return found

    def work(self, name: str, number: int, epic: str, commit: str) -> dict:
        """A task pull request merged into its epic's base as commit."""
        NUMBERS[name] = number
        self.addCleanup(NUMBERS.pop, name)
        pull = pr(number, f'[I07:{epic}] Work', merged='2026-12-27T00:00:00Z', base=f'i07/{epic.lower()}/main',
                  head=f'i07/{epic.lower()}/w01-work')
        pull['merge_commit_sha'] = pull['head']['sha'] = commit
        return pull

    def initiative(self) -> dict:
        return self.planned(initiative_body(*((f"[E{n:02d}]({url('issues', n + 2)})", '') for n in range(3))))

    def deliver_e01_task(self) -> None:
        """E01's W01 merged into its base, which holds E00's."""
        self.e01 = self.commit(self.e00, 'second')
        self.point('i07/e01/main', self.e01)
        self.pulls['work1'] = self.work('work1', 19, 'E01', self.e01)
        self.epics['e01'] = self.tasked(3, 'E01', ('W01', 19, self.named('E00', 2)))
        self.pulls['e01'] = self.review('e01', self.e01)

    def finding(self, which: str, disposition: str = 'open') -> dict:
        found = {'description': 'Gap', 'severity': 'nonblocking', 'disposition': disposition}
        if disposition == 'fixed':
            found['evidence'] = 'https://github.com/o/r/commit/1'
        return {**self.record(which), 'findings': [found]}

    def assert_offered(self, *offered: str) -> str:
        """Exactly these units of E01 and E02 are offered."""
        survey = self.survey()
        found = [line.split(':', 2)[1] + ':' + line.split(':', 3)[2] for line in survey.splitlines()
                 if line.startswith('  unit I07:') and ':E00:' not in line]
        self.assertEqual(found, list(offered), survey)
        return survey


class MergedTaskStart(TaskStart):
    """When a task naming another epic's task is offered."""

    def test_a_task_starts_once_the_task_it_names_is_merged_and_its_base_holds_it(self):
        self.assertIn(f'available at origin/i07/e01/main {self.e00[:12]}', self.assert_offered('E01:W01', 'E01:W02'))

    def test_a_base_lacking_the_named_task_holds_it_alone(self):
        self.point('i07/e01/main', self.main)
        self.assertIn(f'absent at origin/i07/e01/main {self.main[:12]}', self.assert_offered('E01:W02'))

    def test_an_unmerged_task_holds_the_task_naming_it(self):
        self.epics['e00'] = self.tasked(2, 'E00', ('W01', None, ''), ('W02', None, ''))
        self.assert_offered('E01:W02')

    def test_a_later_commit_of_the_carried_base_holds_no_task_whose_needs_the_base_has(self):
        later = self.commit(self.e00, 'unrelated')
        self.point('i07/e00/main', later)
        self.pulls['e00'] = self.review('e00', later)
        self.assert_offered('E01:W01', 'E01:W02')

    def test_the_other_starts_hold_the_task_until_its_base_takes_the_work_from_the_target(self):
        """With no early start, nothing brings E00's base into E01's, so E01's base stands at main."""
        self.point('i07/e01/main', self.main)
        for self.declaration in (EARLY, ''):
            with self.subTest(declaration=self.declaration):
                self.assert_offered('E01:W02')
                self.point('i07/e01/main', self.e00)
                self.assert_offered('E01:W01', 'E01:W02')
                self.point('i07/e01/main', self.main)

    def test_a_task_merged_elsewhere_than_the_consumers_base_can_hold_waits_for_it_to_land(self):
        """E00's task changed another repository, whose base no base of E01's carries."""
        text = json.dumps(self.epics['e00']).replace('/o/r/pull/9', '/o/other/pull/9')
        self.epics['e00'] = json.loads(text)
        self.pulls['work0'] = json.loads(json.dumps(self.pulls['work0']).replace('/o/r/', '/o/other/'))
        self.assertIn('o/other i07/e00/main has not merged into main since', self.assert_offered('E01:W02'))


class MergedWholeEpic(TaskStart):
    """Under a merged start, a prerequisite epic the initiative row names stands for each of its tasks."""

    def initiative(self) -> dict:
        needed = f"[#2]({url('issues', 2)})"
        return self.planned(initiative_body((f"[E00]({url('issues', 2)})", ''), (f"[E01]({url('issues', 3)})", needed),
                                            (f"[E02]({url('issues', 4)})", '')))

    def deliver_tasks(self) -> None:
        self.epics['e00'] = self.tasked(2, 'E00', ('W01', 9, ''))

    def test_it_holds_the_epic_until_every_task_is_merged(self):
        self.assert_start(False)
        self.assertIn('blocked I07:E01:W01: prerequisite epic #2 closed as not planned, or with a task not merged '
                      'into its base, no review pull request, or an agent review that holds an open '
                      'finding or cannot be read', self.survey())
        self.deliver_tasks()
        self.assert_start(True)

    def test_an_epic_with_no_task_starts_nothing(self):
        self.epics['e00'] = self.tasked(2, 'E00')
        self.epics['e01'] = self.tasked(3, 'E01', ('W01', None, ''))
        self.assert_start(False)

    def test_another_merge_target_holds_it(self):
        self.deliver_tasks()
        self.epics['e00']['title'] = '[I08:E00] Other: Work'
        self.others = [issue(5, '[I08] Other: Initiative', labels=('priority: 3',),
                             body='## Overview\n\nBranch: `i08/main`\n\n' + initiative_body(
                                 (f"[E00]({url('issues', 2)})", '')))]
        self.assert_start(False)

    def test_a_prerequisite_closed_as_not_planned_holds_it(self):
        self.deliver_tasks()
        self.epics['e00'].update(state='closed', state_reason='not_planned')
        self.assert_start(False)

    def test_a_prerequisite_with_no_review_pull_request_holds_it(self):
        self.deliver_tasks()
        del self.pulls['e00']
        self.assert_start(False)

    def test_a_merged_review_starts_it_while_its_issue_is_open(self):
        self.deliver_tasks()
        self.deliver_e00()
        self.epics['e00']['state'] = 'open'
        self.assert_start(True)

    def test_the_wait_leaves_out_an_epic_a_task_alone_names(self):
        self.epics['e02'] = self.tasked(4, 'E02', ('W01', None, ''))
        self.epics['e01'] = self.tasked(3, 'E01', ('W01', None, ''), ('W02', None, self.named('E02', 4)))
        self.assertIn('blocked I07:E01:W01: prerequisite epic #2 closed as not planned, or with', self.survey())

    def test_an_open_finding_holds_it(self):
        self.deliver_tasks()
        self.records = {'e00': self.finding('e00')}
        self.assert_start(False)

    def test_a_base_lacking_its_prerequisite_offers_no_unit(self):
        self.deliver_tasks()
        self.point('i07/e01/main', self.main)
        self.assertIn('blocked I07:E01:W02: i07/e01/main lacks its prerequisite base i07/e00/main', self.survey())


class TaskCarriedBases(TaskStart):
    """The bases an epic carries under a merged start."""

    def carried(self, which: int) -> list[str]:
        """The bases a handoff of the epic asks its agent review to name."""
        self.write()
        issues = {}
        for path in self.root.glob('issue-*.json'):
            found = json.loads(path.read_text())
            issues[issue_key(found)] = found
        held = Board(issues, [], 'o/r', list(self.pulls.values()))
        return sorted(carried_bases('o/r', f'i07/e{which:02d}/main', held.awaited_reviews(('o/r', which + 2))))

    def test_they_are_those_of_the_epics_its_tasks_name_directly_or_through_another(self):
        self.deliver_e01_task()
        self.assertEqual(self.carried(1), ['i07/e00/main'])
        self.assertEqual(self.carried(2), ['i07/e00/main', 'i07/e01/main'])

    def test_a_merged_epic_is_carried_no_more(self):
        self.deliver_e01_task()
        self.deliver_e00()
        self.assertEqual(self.carried(2), ['i07/e01/main'])

    def test_the_other_starts_carry_no_epic_a_task_alone_names(self):
        self.deliver_e01_task()
        for self.declaration in (EARLY, ''):
            with self.subTest(declaration=self.declaration):
                self.assertEqual(self.carried(2), [])


class FindingHold(TaskStart):
    """An open finding in the agent review of a carried epic holds each task naming one of its."""

    def test_it_holds_the_task_and_names_the_review(self):
        self.records = {'e00': self.finding('e00')}
        survey = self.assert_offered('E01:W02')
        self.assertIn('  output #3 W01: E00:W01 held: the agent review of #10 has an open finding or cannot be read', survey)

    def test_a_push_alone_does_not_lift_it(self):
        self.records = {'e00': self.finding('e00')}
        self.pulls['e00'] = self.review('e00', self.commit(self.e00, 'fix'))
        self.assert_offered('E01:W02')

    def test_a_record_fixing_it_lifts_it(self):
        self.records = {'first': self.finding('e00'), 'e00': self.finding('e00', 'fixed')}
        self.assert_offered('E01:W01', 'E01:W02')

    def test_the_last_record_decides_whatever_times_the_records_carry(self):
        early, late = {'reviewed_at': '2026-12-28'}, {'reviewed_at': '2026-12-28T11:00:00Z'}
        for first, last, offered in (('open', 'fixed', ('E01:W01', 'E01:W02')), ('fixed', 'open', ('E01:W02',))):
            with self.subTest(last=last):
                self.records = {'first': {**self.finding('e00', first), **late},
                                'last': {**self.finding('e00', last), **early}}
                self.assert_offered(*offered)

    def test_a_record_of_the_current_head_decides_before_one_of_another(self):
        self.records = {'current': self.finding('e00', 'fixed'), 'other': {**self.finding('e00'), 'head': 'c' * 40}}
        self.assert_offered('E01:W01', 'E01:W02')

    def test_a_record_with_no_list_of_findings_holds_it(self):
        self.records = {'e00': {**self.record('e00'), 'findings': None}}
        self.assert_offered('E01:W02')

    def test_a_last_record_that_cannot_be_read_holds_it(self):
        unread = {'pull_request': self.pulls['e00']['html_url']}
        for records, offered in (({'unread': unread}, ('E01:W02',)),
                                 ({'e00': self.record('e00'), 'unread': unread}, ('E01:W02',)),
                                 ({'unread': unread, 'e00': self.record('e00')}, ('E01:W01', 'E01:W02'))):
            with self.subTest(records=list(records)):
                self.records = records
                self.assert_offered(*offered)
        self.pulls['e00'] = self.review('e00', self.commit(self.e00, 'fix'))
        self.assert_offered('E01:W01', 'E01:W02')

    def test_it_holds_nothing_under_the_other_starts(self):
        self.records = {'e00': self.finding('e00')}
        for declaration in (EARLY, ''):
            with self.subTest(declaration=declaration):
                self.declaration = declaration
                self.assert_offered('E01:W01', 'E01:W02')

    def test_a_missing_or_stale_review_holds_nothing(self):
        for records in ({}, {'e00': {**self.record('e00'), 'head': 'c' * 40}}):
            with self.subTest(records=len(records)):
                self.records = records
                self.assert_offered('E01:W01', 'E01:W02')

    def test_a_merged_epics_finding_holds_nothing(self):
        self.records = {'e00': self.finding('e00')}
        self.deliver_e00()
        self.assert_offered('E01:W01', 'E01:W02')


class MergedHandoff(TaskStart):
    """An epic built on others by its tasks is handed off after their agent reviews pass, and stays draft."""

    def setUp(self):
        super().setUp()
        self.deliver_e01_task()
        self.epics['e01'] = self.tasked(3, 'E01', ('W01', 19, self.named('E00', 2)), ticked=True)
        self.records['e01'] = self.record('e01', e00=self.e00)

    def test_it_is_refused_while_a_carried_epic_lacks_a_passing_review(self):
        for case, records in {'missing': {}, 'open finding': {'e00': self.finding('e00')},
                              'stale': {'e00': {**self.record('e00'), 'head': 'c' * 40}}}.items():
            with self.subTest(case=case):
                self.records = {'e01': self.records['e01'], **records}
                done = self.place('--review', '3')
                self.assertEqual(done.returncode, 1)
                self.assertIn('#3: o/r#2, which it is built on: #10: ', done.stderr)
                self.assertIn('handoff blocked', done.stderr)

    def test_a_carried_epic_still_needing_an_unstarted_one_blocks_it_as_unfinished_work(self):
        """E00's W02 names a task of E02, which has neither started nor opened a review."""
        self.epics['e00'] = self.tasked(2, 'E00', ('W01', 9, ''), ('W02', None, self.named('E02', 4)))
        self.epics['e02'] = self.tasked(4, 'E02', ('W01', None, ''))
        for which in ('missing', 'passing'):
            with self.subTest(e00_review=which):
                done = self.sync_board()
                self.assertNotIn('is given', done.stdout + done.stderr)
                self.assertIn('which it is built on: ', done.stdout + done.stderr)
                self.assertIn('#3: #', done.stdout + done.stderr)
            self.records['e00'] = self.record('e00')

    def test_it_is_made_with_a_draft_that_waits_for_each_carried_epic(self):
        self.records['e00'] = self.record('e00')
        done = self.place('--review', '3')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('  draft #3: its review waits for #10\n', done.stdout)

    def test_the_draft_waits_for_none_once_the_carried_epic_has_merged(self):
        self.deliver_e00()
        self.records['e01'] = self.record('e01')
        done = self.place('--review', '3')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn('  draft ', done.stdout)

    def test_its_own_review_names_the_carried_base(self):
        self.records = {'e00': self.record('e00'), 'e01': self.record('e01')}
        self.assertIn(f'its unmerged prerequisite bases are i07/e00/main {self.e00}',
                      self.place('--review', '3').stderr)


if __name__ == '__main__':
    unittest.main()
