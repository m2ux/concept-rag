"""epic_start: an initiative declaring it starts each epic from its reviewed prerequisites, on a base carrying
theirs, and any other initiative waits for the merge, as every script reads the one rule.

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

FIELDS = [{'id': 7, 'name': 'Status', 'options': [
    {'name': name, 'id': n} for n, name in enumerate(('Backlog', 'Ready', 'In Progress', 'In Review', 'Done'), 1)]}]
EARLY = 'Epic start: `reviewed`'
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
        self.assertTrue(epic_start.starts_reviewed(self.body(EARLY)))
        self.assertFalse(epic_start.starts_reviewed(self.body()))
        self.assertEqual(epic_start.faults(self.body(EARLY)) + epic_start.faults(self.body()), [])

    def test_a_line_of_another_form_is_a_fault_format_reports(self):
        for line in ('Epic start: reviewed', '- Epic start: `reviewed`', '**Epic start:** `reviewed`',
                     'Epic start: `merged`', f'{EARLY}\n\n{EARLY}'):
            with self.subTest(line=line), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp, 'issue.json')
                path.write_text(json.dumps(self.body(line)))
                found = epic_start.faults(self.body(line))
                self.assertEqual(len(found), 1)
                self.assertIn(found[0], run('format.py', str(path)).stdout)

    def test_only_a_line_of_the_declared_form_starts_epics_early(self):
        for line in ('Epic start: reviewed', '- Epic start: `reviewed`', 'Epic start: `merged`'):
            with self.subTest(line=line):
                self.assertFalse(epic_start.starts_reviewed(self.body(line)))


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
        def status() -> str:
            paths = self.write()
            done = run('board.py', str(self.root / 'issue-1.json'), '--epics',
                       *(str(self.root / f'issue-{n}.json') for n in (2, 3, 4)), '--prs', paths['prs'], '--links',
                       paths['links'], '--agent-reviews', paths['reviews'], '--board', 'users/o/projectsV2/9',
                       '--fields', paths['fields'], '--items', paths['items'], '--out', str(self.root / 'out'),
                       '--assignee', 'me')
            return done.stdout + done.stderr
        self.assertNotIn('handoff blocked', status())
        self.records['e01'] = self.record('e01', e00='c' * 40)
        self.assertIn('#3: #11: stale agent review', status())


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


if __name__ == '__main__':
    unittest.main()
