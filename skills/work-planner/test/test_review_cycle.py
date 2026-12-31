"""One review cycle holds every pull request: review_cycle.py counts the passes its records hold, refuses one past
the limit and any reviewer that wrote what it read, and passes only a head whose last pass found nothing; deliver.py
offers no other pull request for merging, the cycle reads whether a head has only taken its base in, and
Review Cycle alone states the rule each runner links.
"""
import functools
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fixtures import GIT, SCRIPTS, git, hotfix, links, pr, run
from published_reviews import Reviews, cycle, dated, open_finding, reviewed, saved
from test_board_queue import queue_arguments, ticked
from test_deliver import PLAN, epic, staged, survey

sys.path.insert(0, str(SCRIPTS))
from review_cycle import LIMIT, only_took_base  # noqa: E402

ROOT = SCRIPTS.parent
FOUND = {'description': 'Drops the last key', 'severity': 'nonblocking'}


def pull_of(kind: str) -> dict:
    """An open pull request of each kind the skill delivers, with its tips."""
    title, head, base = {
        'task': ('[I07:E00] Queue plan', 'i07/e00/w01-queue-plan', 'i07/e00/main'),
        'hot-fix': ('[F04] Reject Bad Keys', 'f04-reject-bad-keys', 'main'),
        'epic': ('[I07:E00] Queue Plan', 'i07/e00/main', 'main'),
        'initiative': ('[I07] Queue', 'i07/main', 'main')}[kind]
    return pr(10, title, base=base, head=head)


KINDS = ('task', 'hot-fix', 'epic', 'initiative')


def found(record: dict, head: str = 'c' * 40) -> dict:
    """The record of a pass that read an earlier head and found something."""
    return {**record, 'head': head, 'findings': [FOUND]}


def in_turn(*records: dict) -> list[dict]:
    """The records as those of passes made one after another, each its own."""
    return [dated(record, f'2026-12-09T11:{minute:02d}:00Z') for minute, record in enumerate(records)]


def every_kind(test):
    """Run the test on a pull request of each kind, with the record of a pass that found nothing at its head."""
    @functools.wraps(test)
    def each(self):
        for kind in KINDS:
            pull = pull_of(kind)
            with self.subTest(kind=kind):
                test(self, pull, reviewed(pull))
    return each


class OneRule(unittest.TestCase):
    """The same records settle a pull request the same way whatever it delivers."""

    @every_kind
    def test_only_a_last_pass_that_found_nothing_at_the_head_passes(self, pull, clean):
        self.assertIsNone(cycle(pull, [clean]).problem)
        self.assertIsNone(cycle(pull, [found(clean), clean]).problem)
        for records, problem in (([], 'missing'), ([found(clean, clean['head'])], 'unresolved'),
                                 ([clean, found(clean, clean['head'])], 'unresolved'),
                                 ([{**clean, 'head': 'c' * 40}], 'stale'), ([clean, found(clean)], 'stale')):
            read = cycle(pull, records)
            self.assertIn(problem, read.problem)
            self.assertFalse(read.held)

    @every_kind
    def test_a_finding_marked_fixed_by_the_pass_that_found_it_does_not_pass(self, pull, clean):
        fixed = {**FOUND, 'disposition': 'fixed', 'evidence': 'https://github.com/o/r/commit/1'}
        self.assertIn('unresolved', cycle(pull, [{**clean, 'findings': [fixed]}]).problem)

    @every_kind
    def test_a_later_pass_that_finds_nothing_settles_a_finding_at_its_own_head(self, pull, clean):
        """The pass is asked about each earlier finding, so a finding shown to be wrong needs no push."""
        self.assertIsNone(cycle(pull, [found(clean, clean['head']), clean]).problem)

    @every_kind
    def test_only_a_pass_that_found_something_is_used(self, pull, clean):
        self.assertEqual(cycle(pull, []).used, 0)
        self.assertEqual(cycle(pull, in_turn(*[found(clean)] * 2)).used, 2)
        self.assertEqual(cycle(pull, [found(clean), {**clean, 'head': 'd' * 40}]).used, 1)
        between = in_turn(*[record for _ in range(4) for record in (found(clean), clean)])
        self.assertEqual(cycle(pull, [*between, {**clean, 'head': 'd' * 40}]).used, 4)
        self.assertIsNone(cycle(pull, [*between, clean]).problem)
        self.assertTrue(cycle(pull, [*between, found(clean)]).held)

    @every_kind
    def test_a_fifth_pass_that_finds_something_holds_with_its_findings(self, pull, clean):
        self.assertEqual(LIMIT, 5)
        self.assertIsNone(cycle(pull, in_turn(*[found(clean)] * 4, clean)).problem)
        read = cycle(pull, in_turn(*[found(clean)] * 5))
        self.assertTrue(read.held)
        self.assertIn('Drops the last key', read.problem)

    @every_kind
    def test_a_hold_names_the_fifth_finding_whatever_was_recorded_after(self, pull, clean):
        later = {**found(clean), 'findings': [{**FOUND, 'description': 'Reads the wrong file'}]}
        read = cycle(pull, in_turn(*[found(clean)] * 5, later))
        self.assertIn('Drops the last key', read.problem)
        self.assertNotIn('Reads the wrong file', read.problem)

    @every_kind
    def test_a_sixth_pass_is_refused_whatever_it_found(self, pull, clean):
        read = cycle(pull, in_turn(*[found(clean)] * 5, clean))
        self.assertTrue(read.held)
        self.assertIn('Drops the last key', read.problem)

    @every_kind
    def test_a_replacement_of_a_held_pull_request_starts_its_own_cycle(self, pull, clean):
        held = in_turn(*[found(clean)] * 5)
        replacement = {**pull, 'number': 11, 'html_url': pull['html_url'].replace('/10', '/11')}
        self.assertTrue(cycle(pull, held).held)
        self.assertFalse(cycle(replacement, held).held)
        self.assertIsNone(cycle(replacement, [*held, {**clean, 'pull_request': replacement['html_url']}]).problem)

    @every_kind
    def test_a_record_that_cannot_be_read_counts_as_a_pass_that_found_something(self, pull, clean):
        unread = {'pull_request': pull['html_url']}
        self.assertEqual(cycle(pull, [unread, unread]).used, 2)
        self.assertTrue(cycle(pull, [unread] * 5).held)
        self.assertTrue(cycle(pull, in_turn(*[{**clean, 'findings': None}] * 5)).held)

    @every_kind
    def test_another_pull_requests_records_count_for_nothing(self, pull, clean):
        other = {**found(clean), 'pull_request': 'https://github.com/o/r/pull/99'}
        self.assertIsNone(cycle(pull, in_turn(*[other] * 6, clean)).problem)


class IndependentReviewer(unittest.TestCase):
    """A pass names who read and who wrote what was read, and the two differ."""

    def test_a_reviewer_among_the_authors_is_refused(self):
        pull = pull_of('task')
        clean = reviewed(pull)
        for name in ('session 4', ' Session 4 '):
            with self.subTest(name=name):
                refused = cycle(pull, [{**clean, 'reviewer': name, 'authors': ['session 3', 'session 4']}])
                self.assertIn('wrote what it read', refused.problem)

    def test_a_record_naming_no_author_passes_nothing_and_is_no_pass(self):
        pull = pull_of('task')
        clean = reviewed(pull)
        for authors in (None, [], [''], 'session 3'):
            with self.subTest(authors=authors):
                bare = {**clean, 'authors': authors}
                self.assertIn('authors', cycle(pull, [bare]).problem)
                self.assertEqual(cycle(pull, in_turn(*[{**bare, 'findings': [FOUND]}] * 6)).used, 0)


class OpenFinding(unittest.TestCase):
    def test_the_last_record_says_whether_one_is_open(self):
        pull = pull_of('epic')
        clean = reviewed(pull)
        self.assertFalse(open_finding(pull, []))
        self.assertFalse(open_finding(pull, [found(clean), clean]))
        self.assertEqual(open_finding(pull, [clean, found(clean)]), 'has an open finding')
        unread = {'pull_request': pull['html_url']}
        for records in ([unread], [clean, unread]):
            self.assertEqual(open_finding(pull, records), 'cannot be read')
        self.assertFalse(open_finding(pull, [unread, clean]))
        self.assertTrue(open_finding(pull, [{**clean, 'findings': None}]))

    def test_it_is_read_whichever_head_the_record_names(self):
        pull = pull_of('epic')
        clean = reviewed(pull)
        self.assertTrue(open_finding(pull, [clean, found(clean, 'd' * 40)]))
        self.assertFalse(open_finding(pull, [{**clean, 'head': 'd' * 40}]))

    def test_a_record_naming_no_author_holds_one_open_and_uses_no_pass(self):
        pull = pull_of('epic')
        bare = {**found(reviewed(pull)), 'authors': None}
        self.assertEqual(open_finding(pull, [bare]),
                         'has an open finding and names no authors')
        self.assertEqual(cycle(pull, [bare]).used, 0)

    def test_a_record_reviewed_by_an_author_holds_one_open_and_uses_no_pass(self):
        pull = pull_of('epic')
        clean = reviewed(pull)
        own = [{**found(clean), 'authors': [clean['reviewer'].upper()], 'reviewed_at': f'2026-12-31T0{n}:00:00Z'}
               for n in range(5)]
        self.assertTrue(open_finding(pull, own))
        self.assertEqual(cycle(pull, own).used, 0)
        self.assertIsNone(cycle(pull, [*own, clean]).problem)


class CarriedBases(unittest.TestCase):
    """The review of an epic built on unmerged ones holds for the heads of theirs its record names."""

    def setUp(self):
        self.first = pr(10, '[I07:E00] Integration', base='main', head='i07/e00/main')
        self.second = pr(11, '[I07:E01] Integration', base='main', head='i07/e01/main')
        reviewed(self.first, 'e' * 40)
        self.clean = reviewed(self.second)

    def problem(self, named: dict | None, *awaited: dict) -> str | None:
        record = {**self.clean, **({'prerequisites': named} if named is not None else {})}
        return cycle(self.second, [record], awaited=awaited).problem

    def test_a_record_naming_each_at_its_head_passes(self):
        self.assertIsNone(self.problem({'i07/e00/main': 'e' * 40}, self.first))
        self.assertIsNone(self.problem(None))

    def test_a_changed_an_unnamed_and_a_merged_one_each_leave_it_unpassed(self):
        for case, named, awaited in (('changed', {'i07/e00/main': 'f' * 40}, [self.first]), ('unnamed', None, [self.first]),
                                     ('merged', {'i07/e00/main': 'e' * 40}, [])):
            with self.subTest(case=case):
                self.assertIn('stale agent review: its unmerged prerequisite bases are '
                              + (f"i07/e00/main {'e' * 40}" if awaited else 'none'), self.problem(named, *awaited))

    def test_each_further_down_is_named_too(self):
        top = pr(12, '[I07:E02] Integration', base='main', head='i07/e02/main')
        clean = reviewed(top)
        heads = {'i07/e00/main': 'e' * 40, 'i07/e01/main': 'a' * 40}
        given = [self.first, self.second]
        self.assertIsNone(cycle(top, [{**clean, 'prerequisites': heads}], awaited=given).problem)
        self.assertIn('stale', cycle(top, [{**clean, 'prerequisites': {'i07/e01/main': 'a' * 40}}], awaited=given).problem)

    def test_one_on_another_branch_is_carried_by_none(self):
        self.first['head']['ref'], self.first['base']['ref'] = 'i07/e00/workflows', 'workflows'
        self.assertIsNone(self.problem(None, self.first))

    def test_the_command_takes_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second, reviews = (Path(tmp, name) for name in ('first.json', 'second.json', 'reviews.json'))
            first.write_text(json.dumps(self.first))
            second.write_text(json.dumps(self.second))
            reviews.write_text(json.dumps(saved([{**self.clean, 'prerequisites': {'i07/e00/main': 'e' * 40}}])))
            given = ('agent_review.py', '--pr', str(second), '--agent-reviews', str(reviews))
            self.assertEqual(run(*given, '--prerequisites', str(first)).returncode, 0)
            self.assertIn('its unmerged prerequisite bases are none', run(*given).stdout)


class EveryRecordCounts(unittest.TestCase):
    """A record that cannot be read or matched blocks with one line that says which, and is never passed over."""

    def setUp(self):
        self.pull = pull_of('task')
        self.clean = reviewed(self.pull)
        self.found = found(self.clean, self.clean['head'])

    def command(self, content: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            pull, reviews = Path(tmp, 'pr.json'), Path(tmp, 'reviews.json')
            pull.write_text(json.dumps(self.pull))
            reviews.write_text(content)
            return run('agent_review.py', '--pr', str(pull), '--agent-reviews', str(reviews))

    def test_an_entry_that_names_no_pull_request_refuses_the_file_and_is_named(self):
        entries = {'a record file nested whole': [self.found], 'nothing': None, 'text': 'unread', 'a number': 7,
                   'no name': {k: v for k, v in self.found.items() if k != 'pull_request'}}
        for name in ('', None, 10, 'o/r#10', '#10', f"{self.pull['html_url']}/", f"{self.pull['html_url']}/files",
                     f"{self.pull['html_url']}#issuecomment-1", self.pull['html_url'].replace('https', 'http'),
                     self.pull['html_url'].replace('github.com/', 'api.github.com/repos/'),
                     self.pull['html_url'].replace('/pull/', '/issues/'), f" {self.pull['html_url']}"):
            entries[f'named {name!r}'] = {**self.found, 'pull_request': name}
        for case, entry in entries.items():
            for records, number in (([self.clean, entry], 2), ([entry, self.clean], 1), ([entry], 1)):
                with self.subTest(case=case, number=number):
                    done = self.command(json.dumps(saved(records)))
                    self.assertEqual(done.returncode, 1, done.stdout)
                    self.assertEqual(done.stdout, '')
                    self.assertEqual(len(done.stderr.splitlines()), 1, done.stderr)
                    self.assertIn(f'record {number} names no pull request', done.stderr)

    def test_a_file_that_cannot_be_read_is_refused_in_one_line(self):
        whole = json.dumps(saved([self.clean]))
        for content in ('', '{', whole + whole, whole[:-1] + ', "records": []}',
                        whole.replace('"findings": []', '"findings": [{}], "findings": []')):
            with self.subTest(content=content[-40:]):
                done = self.command(content)
                self.assertEqual(done.returncode, 1, done.stdout)
                self.assertEqual(len(done.stderr.splitlines()), 1, done.stderr)
                self.assertIn('published reviews cannot be read', done.stderr)

    def test_an_owner_and_repository_match_in_any_case(self):
        named = {**self.found, 'pull_request': 'https://github.com/O/R/pull/10'}
        self.assertIn('unresolved', cycle(self.pull, [self.clean, named]).problem)
        self.assertEqual(open_finding(self.pull, [named]), 'has an open finding')

    def test_a_field_of_the_wrong_type_or_missing_blocks_in_one_line(self):
        for field in (*self.clean,):
            for value in (None, '', 7, True, [], {}, [[]], ['x'], {'a': 1}, 'absent'):
                changed = {k: v for k, v in self.clean.items() if k != field} if value == 'absent' else {
                    **self.clean, field: value}
                if field == 'pull_request' or changed == self.clean or (field, value) == ('authors', ['x']):
                    continue
                with self.subTest(field=field, value=value):
                    done = self.command(json.dumps(saved([changed])))
                    self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                    self.assertEqual(done.stderr, '')
                    self.assertEqual(len(done.stdout.splitlines()), 1, done.stdout)

    def test_an_unknown_severity_or_a_finding_of_no_known_form_blocks(self):
        for listed in ([{**FOUND, 'severity': 'none'}], [{'description': 'x'}], ['x'], [None], 'none', {}, 0, False):
            with self.subTest(findings=listed):
                record = {**self.clean, 'findings': listed}
                self.assertIsNotNone(cycle(self.pull, [record]).problem)
                self.assertTrue(open_finding(self.pull, [record]))

    def test_a_head_that_is_no_text_is_a_record_that_cannot_be_read(self):
        for head in (None, 7, [], ['a'], {'sha': 'a'}):
            with self.subTest(head=head):
                record = {**self.clean, 'head': head}
                self.assertIn('cannot be read', cycle(self.pull, [record]).problem)
                self.assertEqual(open_finding(self.pull, [record]), 'cannot be read')

    def test_the_order_saved_is_the_order_of_the_passes_whatever_their_dates(self):
        for ahead in ('2027-12-31T23:00:00Z', '2026-12-08', 'yesterday'):
            with self.subTest(ahead=ahead):
                self.assertIsNone(cycle(self.pull, [dated(self.found, ahead), self.clean]).problem)
                self.assertEqual(open_finding(self.pull, [dated(self.found, ahead), self.clean]), '')
                self.assertIsNotNone(cycle(self.pull, [self.clean, dated(self.found, ahead)]).problem)

    def test_a_record_saved_again_counts_once(self):
        passes = in_turn(*[self.found] * 3, self.clean)
        read = cycle(self.pull, passes + passes)
        self.assertIsNone(read.problem)
        self.assertEqual(read.used, 3)

    def test_a_record_saved_again_never_lifts_a_finding(self):
        for records in ([self.clean, self.found, self.found], [self.clean, self.found, self.clean]):
            self.assertIn('unresolved', cycle(self.pull, records).problem)
            self.assertEqual(open_finding(self.pull, records), 'has an open finding')

    def test_a_pull_request_that_names_itself_in_no_known_form_passes_nothing(self):
        for name in (None, '', 'o/r#10', 'https://api.github.com/repos/o/r/pulls/10'):
            with self.subTest(name=name):
                pull = {**self.pull, 'html_url': name}
                self.assertIn('full REST', cycle(pull, [self.clean]).problem)
                self.assertIn('cannot be matched', open_finding(pull, [self.clean]))


class Moved(unittest.TestCase):
    """A real repository whose base moves under a reviewed branch."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.at = Path(self.tmp.name)
        git(self.at, 'init')
        git(self.at, 'commit', '--allow-empty', '-m', 'start')
        self.commit('shared.txt', 'one\n')
        git(self.at, 'branch', 'work')
        git(self.at, 'branch', 'tooling')
        self.reviewed = self.commit('work.txt', 'work\n', 'work')
        self.advance('other.txt', 'other\n')

    def commit(self, name: str, text: str, branch: str = 'main') -> str:
        git(self.at, 'checkout', '-q', branch)
        (self.at / name).write_text(text)
        git(self.at, 'add', name)
        git(self.at, 'commit', '-m', name)
        return git(self.at, 'rev-parse', 'HEAD')

    def advance(self, name: str, text: str) -> str:
        """A commit on the base, published."""
        moved = self.commit(name, text)
        git(self.at, 'update-ref', 'refs/remotes/origin/main', moved)
        return moved

    def merge(self, ref: str = 'main') -> str:
        git(self.at, 'checkout', '-q', 'work')
        git(self.at, 'merge', '--no-ff', '-m', 'Take the base in', ref)
        return git(self.at, 'rev-parse', 'HEAD')

    def held(self, head: str, **changed) -> dict:
        """A task's pull request at head whose last pass found nothing at the reviewed head."""
        pull = pull_of('task')
        pull['base']['ref'] = 'i07/e00/main'
        git(self.at, 'update-ref', 'refs/remotes/origin/i07/e00/main', 'refs/remotes/origin/main')
        record = {**reviewed(pull, self.reviewed), **changed}
        pull['head']['sha'] = head
        return cycle(pull, [record], project=str(self.at))

    def test_a_base_taken_in_without_a_conflict_keeps_the_pass(self):
        head = self.merge()
        self.assertTrue(only_took_base(str(self.at), self.reviewed, head, 'main'))
        self.assertIsNone(self.held(head).problem)
        self.advance('third.txt', 'third\n')
        self.assertIsNone(self.held(self.merge()).problem)

    def test_a_merge_that_leaves_the_reviewed_commit_out_is_read_again(self):
        """The branch is reset to the commit before the reviewed one, and takes the base in from there."""
        git(self.at, 'checkout', '-q', 'work')
        git(self.at, 'reset', '--hard', f'{self.reviewed}~1')
        head = self.merge()
        self.assertFalse(only_took_base(str(self.at), self.reviewed, head, 'main'))
        self.assertIn('stale', self.held(head).problem)

    def test_a_moved_base_alone_keeps_it(self):
        self.assertIsNone(self.held(self.reviewed, base='c' * 40).problem)

    def test_a_finding_stays_open_through_it(self):
        self.assertIn('unresolved', self.held(self.merge(), findings=[FOUND]).problem)

    def test_a_resolved_conflict_is_read_again(self):
        self.commit('shared.txt', 'mine\n', 'work')
        self.reviewed = git(self.at, 'rev-parse', 'HEAD')
        self.advance('shared.txt', 'theirs\n')
        git(self.at, 'checkout', '-q', 'work')
        refused = subprocess.run([*GIT, 'merge', 'main'], cwd=self.at, capture_output=True)
        self.assertNotEqual(refused.returncode, 0)
        (self.at / 'shared.txt').write_text('both\n')
        git(self.at, 'commit', '-am', 'Take the base in')
        self.assertIn('stale', self.held(git(self.at, 'rev-parse', 'HEAD')).problem)

    def test_a_change_slipped_into_the_merge_is_read_again(self):
        self.merge()
        (self.at / 'work.txt').write_text('changed\n')
        git(self.at, 'commit', '-a', '--amend', '-m', 'Take the base in')
        self.assertIn('stale', self.held(git(self.at, 'rev-parse', 'HEAD')).problem)

    def test_a_commit_or_another_branch_taken_in_is_read_again(self):
        git(self.at, 'branch', 'foreign', 'main')
        self.commit('foreign.txt', 'foreign\n', 'foreign')
        for head in (self.commit('more.txt', 'more\n', 'work'), self.merge('foreign')):
            with self.subTest(head=head):
                self.assertIn('stale', self.held(head).problem)

    def test_a_head_that_cannot_be_read_is_read_again(self):
        head = self.merge()
        self.assertIn('stale', self.held('d' * 40).problem)
        self.assertFalse(only_took_base('', self.reviewed, head, 'main'))
        self.assertFalse(only_took_base(str(self.at), self.reviewed, head, 'absent'))

    def test_the_reading_writes_nothing_to_the_repository(self):
        """The merge git would make is held nowhere in the repository: the one committed drops the base's change."""
        head = git(self.at, 'commit-tree', f'{self.reviewed}^{{tree}}', '-p', self.reviewed, '-p', 'main',
                   '-m', 'Take the base in')
        before = git(self.at, 'count-objects', '-v')
        self.assertFalse(only_took_base(str(self.at), self.reviewed, head, 'main'))
        self.assertEqual(git(self.at, 'count-objects', '-v'), before)

    def test_the_command_reads_it_from_the_checkout(self):
        head = self.merge()
        pull = pull_of('hot-fix')
        record = reviewed(pull, self.reviewed)
        pull['head']['sha'] = head
        p, records = self.at / 'pr.json', self.at / 'reviews.json'
        p.write_text(json.dumps(pull))
        args = ('agent_review.py', '--pr', str(p), '--agent-reviews', str(records))
        records.write_text(json.dumps(saved([record], str(self.at))))
        done = run(*args)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        records.write_text(json.dumps(saved([record], str(self.at / 'absent'))))
        bare = run(*args)
        self.assertEqual(bare.returncode, 1)
        self.assertIn('stale', bare.stdout)
        self.assertIn('0 of 5 review passes used', bare.stdout)

    def test_a_file_naming_no_checkout_is_refused(self):
        path = self.at / 'reviews.json'
        for content in ([], {'records': []}, {'project': '', 'records': []}, {'project': str(self.at)}):
            with self.subTest(content=content):
                path.write_text(json.dumps(content))
                with self.assertRaisesRegex(SystemExit, 'project, a checkout'):
                    Reviews.load(str(path))

    def test_the_queue_and_the_delivery_plan_read_it_alike(self):
        """A hot-fix that only took its base in stays In Review and is offered for merging, from one check."""
        pull = pull_of('hot-fix')
        pull.update(body=PLAN, **links(10, 4))
        record = reviewed(pull, self.reviewed)
        board = staged((ticked(hotfix(4)), 'In Review'))
        git(self.at, 'remote', 'add', 'origin', 'https://github.com/o/r.git')
        (self.at / 'config').mkdir()
        git(self.at, 'update-ref', 'refs/remotes/origin/workspace', self.commit('config/branches', 'main\n', 'tooling'))
        for head, stands in ((self.merge(), True), (self.commit('more.txt', 'more\n', 'work'), False)):
            pull['head']['sha'] = head
            with self.subTest(stands=stands), tempfile.TemporaryDirectory() as tmp:
                args = queue_arguments(Path(tmp), board, [pull], reviews=[record])
                Path(args[args.index('--agent-reviews') + 1]).write_text(json.dumps(saved([record], str(self.at))))
                queued = run('board-queue.py', *args)
                self.assertEqual(queued.returncode, 0, queued.stderr)
                self.assertEqual('In Review → In Progress' in queued.stdout, not stands)
                planned = run('deliver.py', *args[:args.index('--board')], '--project', str(self.at))
                self.assertEqual('  merge #10 ' in planned.stdout, stands, planned.stdout + planned.stderr)

    def test_an_epic_base_merged_into_another_is_no_task(self):
        """It is read as an integration, so its moved target makes the record stale."""
        pull = pr(10, '[I07:E01] Queue Plan', base='i07/e00/main', head='i07/e01/main')
        clean = reviewed(pull)
        self.assertIsNone(cycle(pull, [clean]).problem)
        pull['base']['sha'] = 'd' * 40
        self.assertIn('stale', cycle(pull, [clean], project=str(self.at)).problem)

    def test_a_target_taken_into_a_whole_branch_is_read(self):
        """An integration is reviewed against its target, so a moved one is read, and costs no pass unless it finds."""
        pull = pull_of('epic')
        clean = reviewed(pull)
        pull['base']['sha'] = 'd' * 40
        stale = cycle(pull, [found(clean), clean], project=str(self.at))
        self.assertIn('stale', stale.problem)
        self.assertEqual(stale.used, 1)
        self.assertIsNone(cycle(pull, [found(clean), clean, {**clean, 'base': 'd' * 40}]).problem)


class MergeGate(unittest.TestCase):
    """deliver.py names a pull request for merging only once its cycle ended clean at its head."""

    def out(self, kind: str, records, draft: bool = False, status: str = 'In Review') -> str:
        pull = pull_of(kind)
        pull.update(body=PLAN, draft=draft)
        clean = reviewed(pull)
        board = (epic(943, ('W01', 'Queue plan', '', '')), 'In Progress')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, 'reviews.json')
            path.write_text(json.dumps(saved(records(clean))))
            return survey(staged(board, (hotfix(4), status)), [pull], '--agent-reviews', str(path),
                          held=(links(10, 4),) if kind == 'hot-fix' else ())

    def test_a_task_and_a_hot_fix_are_offered_once_it_ends_clean(self):
        for kind in ('task', 'hot-fix'):
            with self.subTest(kind=kind):
                out = self.out(kind, lambda clean: [found(clean), clean])
                self.assertIn('  merge #10 ', out)
                self.assertNotIn('  review #10', out)

    def test_every_other_state_is_a_review_line(self):
        cases = {'missing agent review; 0 of 5 review passes used': lambda clean: [],
                 '; 1 of 5 review passes used': lambda clean: [found(clean)],
                 'Drops the last key': lambda clean: in_turn(*[found(clean)] * 5, clean)}
        for kind in ('task', 'hot-fix'):
            for said, records in cases.items():
                with self.subTest(kind=kind, said=said):
                    out = self.out(kind, records)
                    line = next(line for line in out.splitlines() if line.startswith('  review #10 '))
                    self.assertIn(said, line)
                    self.assertNotIn('  merge #10', out)
                    self.assertIn('merge: 0, review: 1', out)

    def test_a_draft_that_passed_is_named_and_not_merged(self):
        for kind in ('task', 'hot-fix'):
            with self.subTest(kind=kind):
                out = self.out(kind, lambda clean: [clean], draft=True)
                self.assertIn('its review has passed and it is still a draft', out)
                self.assertNotIn('  merge #10', out)

    def test_a_hot_fix_that_passed_outside_in_review_is_named(self):
        out = self.out('hot-fix', lambda clean: [clean], status='In Progress')
        self.assertIn('its review has passed and its issue stands In Progress', out)
        self.assertNotIn('  merge #10', out)


def documents() -> list[Path]:
    return [path for path in sorted(ROOT.rglob('*.md')) if '.pytest_cache' not in path.parts]


class OneOwner(unittest.TestCase):
    """Review Cycle states the cycle, and every place that runs or reads a review links it or its record."""

    OWNER = ROOT / 'protocols' / 'review-cycle.md'
    RUNNERS = ('protocols/epic-integration.md', 'modes/deliver-mode.md', 'modes/sync-mode.md')
    # Each part of the rule, in the words a restatement would use.
    PARTS = {
        'the limit': r'(?i)\b(?:five|5)[- ](?:review[- ])?pass|\b(?:fifth|sixth)\b(?: review)?[ -]pass|'
                     r'\bpass(?:es)? (?:five|six|5|6)\b|up to (?:five|5) (?:review|round)',
        'the reviewer': r'(?i)wrote none|written none|did not write (?:what|any)|fresh context',
        'what a pass reads': r'(?i)target-to-head|re-?checks?\b.{0,40}\bfix|\bas new code\b|fixes of the (?:pass|round) before|'
                             r'following a round of fixes|(?:first|later|next|each) (?:review )?pass reads',
        'the repeat': r'(?i)until (?:no|review validation|every) .{0,40}finding|repeat .{0,60}until .{0,60}finding'}
    # Who may read for findings is one rule for a pull request and a plan's drafts, which Review Finding states.
    REVIEWER = ROOT / 'artifacts' / 'review-finding.md'

    def test_the_owner_states_every_part(self):
        text = self.OWNER.read_text()
        for part, form in self.PARTS.items():
            if part != 'the repeat':
                with self.subTest(part=part):
                    self.assertRegex((self.REVIEWER if part == 'the reviewer' else self.OWNER).read_text(), form)
        self.assertIn('[Independent Reviewer](../artifacts/review-finding.md#independent-reviewer)', text)
        self.assertEqual(len(re.findall(r'(?i)\bfive\b', text)), 1)

    def step(self, number: int) -> str:
        """One step of the owner's Procedure."""
        return re.split(r'(?m)^### \d+\. .*$', self.OWNER.read_text())[number]

    def test_the_limit_counts_the_passes_that_found_something_alone(self):
        self.assertRegex(self.step(2), r'At most five passes of a pull request may find something, '
                                       r'and one that finds nothing uses none of them\.')

    def test_the_inputs_say_what_each_is_for_and_where_the_record_goes(self):
        inputs = (ROOT / 'artifacts' / 'agent-review.md').read_text()
        inputs = inputs[inputs.index('### Review Inputs'):inputs.index('### Pull Request Record')]
        self.assertIn('the [reviewed checkout](#reviewed-checkout), where the change is read and its findings are fixed',
                      inputs)
        self.assertIn("The review record goes in the unit's record folder. For an epic or initiative review it goes in the "
                      '[planning folder](planning-record.md#planning-folder)', inputs)

    def test_a_finding_is_published_before_its_fix(self):
        """The cycle records a pass before it settles one, so an open finding holds whatever reads it."""
        text = self.OWNER.read_text()
        order = [text.index(part) for part in ('[Review Record]', '[Publish Planning Record]', '[Publish Pull Request]',
                                               'is published before its fix', 'fix every finding on the reviewed branch')]
        self.assertEqual(order, sorted(order))

    def test_a_recorded_finding_is_settled_before_another_pass(self):
        """The routes out of the first step, in order: a finding nobody answered never reaches a new pass."""
        routes = re.findall(r'(?m)^  - (.*)$', self.step(1))
        self.assertEqual(len(routes), 6)
        for route, held in zip(routes, (r'^A head that has passed ends the cycle',
                                        r'^For any other, first \[Return to Draft\]',
                                        r'^Where the reason is a fault .* correct it and read again: it calls for no pass', r'^A held .*\(#5-hold\)',
                                        r'finding of the last record has neither a pushed fix nor a reason against it, '
                                        r'go to .*\(#4-settle-the-findings\)',
                                        r'^Otherwise \[Make the Pass\]\(#2-make-the-pass\)')):
            with self.subTest(route=route):
                self.assertRegex(route, held)

    def test_a_pull_request_that_has_not_passed_is_returned_to_draft_here_alone(self):
        """Epic Integration and Sync mode withdraw a handoff for reasons of their own, and no caller says it of a
        review."""
        called = {str(path.relative_to(ROOT)): len(re.findall(r'\[Return to Draft\]\(', path.read_text()))
                  for path in documents() if '[Return to Draft](' in path.read_text()}
        self.assertEqual(called, {'protocols/review-cycle.md': 1, 'protocols/epic-integration.md': 1,
                                  'modes/sync-mode.md': 1})
        for path in documents():
            if 'test' not in path.relative_to(ROOT).parts:
                with self.subTest(file=str(path.relative_to(ROOT))):
                    self.assertNotRegex(path.read_text(), r'(?i)not passed[^.\n]*\.? *(?:and )?leave it a draft')

    def test_a_recorded_pass_is_held_to_the_answer_it_gives(self):
        """A record under another pull request's address shows here, since its own pull request does not report it."""
        self.assertRegex(self.step(3), r'(?m)^- Return to \[Read the Pass Due\]\(#1-read-the-pass-due\)\. Its answer reports the '
                                       r'pass just recorded, .*, or that record is at fault, or the head or target has moved since and is '
                                       r'read again\.$')

    def test_a_fault_of_a_record_calls_for_its_correction_in_one_place(self):
        self.assertEqual(len(re.findall(r'calls for no pass', self.OWNER.read_text())), 1)

    def test_a_record_that_is_no_pass_is_never_corrected_into_one(self):
        """Editing the names of a self-review, or typing in a missing author, would pass a head nobody else read."""
        self.assertRegex(self.step(1), r'it calls for no pass\. Two are no such fault: .*, and one that \[Review Record\]\([^)]*\) '
                                       r'gives as no pass is replaced by a new pass alone\.')
        self.assertIn('A record whose reviewer is one of its authors, or that names no author, is no pass.',
                      (ROOT / 'artifacts' / 'agent-review.md').read_text())

    def test_an_initiative_is_handed_over_only_where_its_review_is_all_it_lacks(self):
        """An epic still open, or a criterion unticked, leaves its initiative branch out of the Unmerged finding."""
        mode = (ROOT / 'modes' / 'sync-mode.md').read_text()
        handoff = mode[mode.index('#### Initiative Review Handoff'):mode.index('### 13. ')]
        first, *steps = [line for line in handoff.splitlines() if line.startswith('- ')]
        self.assertIn('each initiative review [Open the Initiative Review](#open-the-initiative-review) provided', first)
        self.assertRegex(steps[0], r'every other open initiative review.*\[Return to Draft\]')
        self.assertEqual(handoff.count('Mark Review Ready'), 1)
        opening = mode[mode.index('#### Open the Initiative Review'):mode.index('#### Close Complete Initiative')]
        self.assertIn('it reports unmerged:', opening)
        state = (ROOT / 'artifacts' / 'pull-request.md').read_text()
        self.assertIn('is ready only while the [Unmerged](initiative.md#delivery-findings) finding names its branch', state)

    def test_the_cycle_provides_the_issues_it_saved(self):
        self.assertRegex(self.step(3), r'Save Tracker Issue.*However the cycle ends, provide each issue so saved\.')
        mode = (ROOT / 'modes' / 'deliver-mode.md').read_text()
        self.assertIn('each arising issue the review provided', mode)
        self.assertNotRegex(mode, r'(?i)exclu(?:sion|ded)')

    def test_a_handoff_passes_on_the_reason_it_is_given(self):
        text = (ROOT / 'protocols' / 'epic-integration.md').read_text()
        self.assertRegex(text, r'Where it has not passed, report the reason it gives, \[Withdraw the Review\]')
        self.assertNotIn('a tip moved', text)

    def test_a_later_pass_is_given_the_earlier_findings_and_checks_them(self):
        text = self.step(2)
        given, asked = text[text.index('- Give it '):].split('\n', 1)
        self.assertIn('the findings of the passes before with any reason against one', given)
        self.assertRegex(asked, r'(?m)^  - For each finding of the pass before, return whether it still stands and what '
                                r'settles it\. One that still stands is found again\.$')
        self.assertRegex((ROOT / 'artifacts' / 'agent-review.md').read_text(),
                         r'(?m)^- `scope` .*what the reviewer returned on each finding of the pass before')

    def test_a_finding_shown_to_be_wrong_is_decided_by_the_next_pass(self):
        self.assertRegex(self.step(4), r'shows to be wrong, .*Give the next pass the reason: that pass decides')

    def test_a_hold_names_the_users_two_ways_on(self):
        text = self.step(5)
        self.assertIn('they merge it themselves', text)
        self.assertRegex(text, r'closed and a replacement opened from the same branch')

    def test_no_other_document_states_any(self):
        for path in documents():
            for part, form in self.PARTS.items():
                if path == (self.REVIEWER if part == 'the reviewer' else self.OWNER):
                    continue
                with self.subTest(file=str(path.relative_to(ROOT)), part=part):
                    self.assertEqual([m[0] for m in re.finditer(form, path.read_text())], [])

    def test_the_owner_names_no_kind(self):
        """A kind supplies what differs through Review Inputs, so a new one changes nothing here."""
        self.assertNotRegex(self.OWNER.read_text(), r'(?i)\bepics?\b|\btasks?\b|hot-?fix|\binitiatives?\b')
        source = (SCRIPTS / 'review_cycle.py').read_text()
        rule = source[source.index('class Reviews'):source.index('\ndef _web_url')]
        self.assertNotRegex(rule, r"(?i)hot-?fix|\btask\b|'epic'|\binitiative\b")

    def test_every_place_that_runs_a_review_follows_it(self):
        followed = {str(path.relative_to(ROOT)) for path in documents() if 'test' not in path.relative_to(ROOT).parts
                    and re.search(r'Follow \[Review Cycle\]\((?:\.\./protocols/)?review-cycle\.md\)', path.read_text())}
        self.assertEqual(followed, set(self.RUNNERS))

    def test_nothing_else_makes_a_review_record(self):
        for path in documents():
            if path != self.OWNER and 'test' not in path.relative_to(ROOT).parts:
                with self.subTest(file=str(path.relative_to(ROOT))):
                    self.assertNotRegex(path.read_text(), r'Produce Agent Review|Hot-Fix Review|hotfix-review')

    def test_the_merge_validates_before_each_attempt(self):
        """The second attempt repeats the step, so its validation is the first one's."""
        text = (ROOT / 'protocols' / 'task-pull-request-merge.md').read_text()
        steps = re.findall(r'\[(Validate Agent Review|Update Task Branch|Merge Delivery Pull Request)\]', text)
        self.assertEqual(steps, ['Validate Agent Review', 'Merge Delivery Pull Request', 'Update Task Branch',
                                 'Merge Delivery Pull Request'])
        self.assertLess(text.index('[Update Task Branch]'), text.index('Repeat this step from Fetch Merge Readiness'))
        self.assertLess(text.index('[Fetch Merge Readiness]'), text.index('[Validate Agent Review]'))

    def test_a_survey_reviews_a_pull_request_before_it_merges_it(self):
        mode = (ROOT / 'modes' / 'deliver-mode.md').read_text()
        lines = re.split(r'(?m)^- For ', mode)
        line = next(part for part in lines if part.startswith('each authorized `review` line'))
        self.assertRegex(line, r'report a hold to the user')
        self.assertRegex(line, r'Otherwise \[Review the Pull Request\]\(#9-review-the-pull-request\) for it .*, '
                               r'then merge it as a `merge` line')

    def test_a_delivery_stops_before_its_merge_on_a_hold(self):
        mode = (ROOT / 'modes' / 'deliver-mode.md').read_text()
        step = re.split(r'(?m)^#{3,4} ', mode[mode.index('#### 9. Review the Pull Request'):])[1]
        lines = [line for line in step.splitlines() if line.startswith('- ')]
        self.assertIn('Follow [Review Cycle]', lines[0])
        self.assertRegex(lines[1], r'^- Where it ends without a passed head, .* stop before \[Merge\]\(#10-merge\)')

    def test_a_delivery_reviews_before_it_merges_and_opens_a_draft(self):
        mode = (ROOT / 'modes' / 'deliver-mode.md').read_text()
        self.assertLess(mode.index('Follow [Review Cycle]'), mode.rindex('Follow [Task Pull Request Merge]'))
        opening = (ROOT / 'artifacts' / 'pull-request.md').read_text()
        create = next(line for line in opening.splitlines() if "-f head='[<task-branch>]" in line)
        self.assertIn('-F draft=true', create)


if __name__ == '__main__':
    unittest.main()
