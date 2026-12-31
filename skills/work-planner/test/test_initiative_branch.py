"""initiative_branch: one merge target for an epic base, which every script reading it agrees on, declared or not.
"""
import sys
import unittest
from unittest import mock

from fixtures import SCRIPTS, epic_body, issue, pr, url

sys.path.insert(0, str(SCRIPTS))
import board  # noqa: E402
import deliver  # noqa: E402
import epic_reviews  # noqa: E402
import sync  # noqa: E402
from initiative_branch import declared_for, merge_target  # noqa: E402

BASE = 'i07/e00/main'
CASES = {'declared': ({'main': 'i07/main'}, 'i07/main', 'main'),
         'undeclared': ({}, 'main', 'i07/main')}


class MergeTarget(unittest.TestCase):
    """The epic base i07/e00/main merges into i07/main where I07 declares it and into main otherwise."""

    def test_the_merge_target_follows_the_declaration(self):
        for case, (declared, target, _other) in CASES.items():
            with self.subTest(case=case):
                self.assertEqual(merge_target(BASE, declared), target)
        self.assertEqual(merge_target('main', {'main': 'i07/main'}), 'main')

    def test_a_task_branch_has_no_merge_target(self):
        """A task branch, i07/e00/w01-work, is no epic base, so it is its own target, declared or not."""
        for declared in ({'w01-work': 'i07/w01-work', 'main': 'i07/main'}, {}):
            with self.subTest(declared=declared):
                self.assertEqual(merge_target('i07/e00/w01-work', declared), 'i07/e00/w01-work')

    def test_every_reader_agrees_on_the_merge_target(self):
        """The epic sync's target check, the handoff's integration match, the survey's base line, a consumer's
        reading of a producer output, and a cross-repository output's integration all take the one target."""
        for case, (declared, target, other) in CASES.items():
            with self.subTest(case=case):
                review = pr(980, '[I07:E00] Epic', base=target, head=BASE)
                stray = pr(981, '[I07:E00] Epic', base=other, head=BASE)
                with mock.patch.object(sync, 'LONG_LIVED', ('main',)):
                    self.assertEqual(sync.misrouted([review], '07', '00', declared), [])
                    self.assertEqual(len(sync.misrouted([stray], '07', '00', declared)), 1)
                self.assertTrue(epic_reviews.integration(review, '07', '00', declared))
                self.assertFalse(epic_reviews.integration(stray, '07', '00', declared))
                line = deliver.branch_lines('i07/e00/w01-work', [BASE], sources=declared)
                self.assertEqual(' from i07/main' in line, target == 'i07/main')
                outputs = board.Outputs('checkout', {'07': declared} if declared else {})
                with mock.patch.object(board.Outputs, 'commit',
                                       lambda self, revision: '' if revision.endswith('/e01/main') else 'c' * 40):
                    self.assertEqual(outputs.consumer('i07/e01', 'main')[0][0], f'origin/{target}')
                producer = issue(2, '[I07:E00] Producer: Work', repo='o/other', body=epic_body(
                    (f"[W01]({url('pull', 9, 'o/other')})", 'Produce', '')))
                consumer = issue(3, '[I07:E01] Consumer: Work', body=epic_body(
                    ('W01', 'Consume', f"[I07:E00:W01]({url('issues', 2, 'o/other')})")))
                pulls = [pr(9, '[I07:E00] Produce', merged='2026-01-01T00:00:00Z', repo='o/other',
                            base=BASE, head='i07/e00/w01-produce'),
                         pr(12, '[I07:E00] Producer', merged='2026-01-02T00:00:00Z', repo='o/other',
                            base=target, head=BASE)]
                found = board.Board({('o/other', 2): producer, ('o/r', 3): consumer}, [], 'o/r', pulls,
                                    board.Outputs(branches={'07': declared} if declared else {}))
                self.assertIs(found.met(f"[I07:E00:W01]({url('issues', 2, 'o/other')})", ('o/r', 3), {},
                                        'consumer'), board.Resolution.MET)


    def test_a_pull_request_from_an_epic_base_is_never_task_work(self):
        """An open review from i07/e00/main into main, before I07's declared i07/main is adopted, is off the
        merge target, so it is no integration evidence; and it is no task delivery either, whatever its base."""
        review = pr(980, '[I07:E00] Epic', base='main', head=BASE)
        task = pr(950, '[I07:E00] Work', base=BASE, head='i07/e00/w01-work')
        self.assertFalse(board.delivers(review, '07', '00'))
        self.assertTrue(board.delivers(task, '07', '00'))
        self.assertFalse(epic_reviews.integration(review, '07', '00', {'main': 'i07/main'}))


class DeclaredFor(unittest.TestCase):
    """An initiative not given declares no branch unless a pull request titled with its own prefix has one of
    its own initiative branches as base or head; a given initiative's declarations hold whatever the evidence."""

    def test_only_its_own_prefix_and_branch_are_evidence(self):
        cases = {
            'another initiative of a longer number': pr(1, '[I070] Other', base='i07/main', head='i070/e00/main'),
            "another initiative's pull request on i07/main": pr(2, '[I08:E00] Other', base='i07/main',
                                                                 head='i08/e00/main'),
            'an [I07] pull request on i08/main': pr(3, '[I07:E00] Work', base='i08/main', head='i07/e00/main'),
            'an epic base alone': pr(4, '[I07:E00] Work', base='main', head='i07/e00/main'),
            'a task branch': pr(5, '[I07:E00] Work', base='i07/e00/main', head='i07/e00/w01-work'),
        }
        for case, pull in cases.items():
            with self.subTest(case=case):
                self.assertEqual(declared_for({}, [pull], '07'), {})
        for pull in (pr(6, '[I07:E00] Epic', base='i07/main', head='i07/e00/main'),
                     pr(7, '[I07] Initiative', base='main', head='i07/main')):
            with self.subTest(pull=pull['number']):
                self.assertIsNone(declared_for({}, [pull], '07'))

    def test_a_given_initiative_declares_what_its_record_names(self):
        evidence = [pr(6, '[I07:E00] Epic', base='i07/main', head='i07/e00/main')]
        self.assertEqual(declared_for({'07': {}}, evidence, '07'), {})
        self.assertEqual(declared_for({'07': {'main': 'i07/main'}}, evidence, '07'), {'main': 'i07/main'})

if __name__ == '__main__':
    unittest.main()
