"""The assignees board.py gives an issue for its Status, and an initiative's Status once its
criteria are ticked.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

from test_agent_review import reviewed_pr
from fixtures import SCRIPTS, epic_body, initiative_body, issue, item, links, pr, run, url
from published_reviews import saved

sys.path.insert(0, str(SCRIPTS))
from board import Board, Resolution  # noqa: E402
from statuses import assignee_calls  # noqa: E402

KEY = ('o/r', 12)
PATH = 'repos/o/r/issues/12/assignees'


def held(*logins):
    return {'assignees': [{'login': who} for who in logins]}


class AssigneeCalls(unittest.TestCase):
    def test_ready_unassigned_assigns_the_user(self):
        self.assertEqual(assignee_calls(KEY, 'Ready', held(), 'me'),
                         [f"gh api --method POST {PATH} -f 'assignees[]=me'"])

    def test_every_status_from_ready_on_assigns_the_user(self):
        for status in ('Ready', 'In Progress', 'In Review', 'Done'):
            self.assertEqual(len(assignee_calls(KEY, status, held('other'), 'me')), 1, status)

    def test_the_user_already_assigned_needs_nothing(self):
        self.assertEqual(assignee_calls(KEY, 'In Progress', held('me'), 'me'), [])

    def test_backlog_removes_every_assignee(self):
        self.assertEqual(assignee_calls(KEY, 'Backlog', held('me', 'other'), 'me'),
                         [f"gh api --method DELETE {PATH} -f 'assignees[]=me'",
                          f"gh api --method DELETE {PATH} -f 'assignees[]=other'"])

    def test_backlog_unassigned_needs_nothing(self):
        self.assertEqual(assignee_calls(KEY, 'Backlog', held(), 'me'), [])

    def test_an_issue_without_an_assignees_field_reads_as_unassigned(self):
        self.assertEqual(assignee_calls(KEY, 'Backlog', {}, 'me'), [])


class RequiredLinks(unittest.TestCase):
    def test_pull_requests_without_their_issue_links_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, prs = Path(tmp, 'initiative.json'), Path(tmp, 'prs.json')
            root.write_text(json.dumps(issue(1, '[I01] First: Initiative', body=initiative_body())))
            prs.write_text('')
            done = run('board.py', str(root), '--prs', str(prs), '--board', 'users/o/projectsV2/9',
                       '--fields', str(prs), '--items', str(prs), '--out', str(Path(tmp, 'out')),
                       '--assignee', 'me')
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(done.stderr.strip(), '--links is required')


class RowPrerequisites(unittest.TestCase):
    def test_cross_repository_task_waits_for_its_output_to_reach_its_long_lived_branch(self):
        upstream = issue(2, '[I02:E00] Producer: Work', repo='o/other', body=epic_body(
            (f"[W01]({url('pull', 9, 'o/other')})", 'Produce', ''), ('W02', 'Unrelated', '')))
        key = ('o/r', 3)
        dependency = f"[I02:E00:W01]({url('issues', 2, 'o/other')})"
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency)))
        pulls = [pr(9, '[I02:E00] Produce', merged='2026-01-01T00:00:00Z', repo='o/other',
                    base='i02/e00/main', head='i02/e00/w01-produce')]
        board = Board({('o/other', 2): upstream, key: consumer}, [], 'o/r', pulls)
        self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.UNMET)
        self.assertIn('consumer: I02:E00:W01 o/other#9 absent: o/other i02/e00/main has not merged into main since',
                      board.outputs.lines)
        pulls.append(pr(12, '[I02:E00] Producer', merged='2026-01-02T00:00:00Z', repo='o/other',
                        base='main', head='i02/e00/main'))
        board = Board({('o/other', 2): upstream, key: consumer}, [], 'o/r', pulls)
        self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.MET)
        self.assertEqual(upstream['state'], 'open')
        self.assertIn('consumer: I02:E00:W01 o/other#9 available on o/other main by o/other#12',
                      board.outputs.lines)

    def test_a_cross_repository_output_reaches_a_consumer_of_its_initiative_through_the_declared_branch(self):
        """The producer's epic review merges its base into i02/main, which its initiative declares; the long-lived
        branch receives it only through the initiative review, so a consumer of the same initiative reads the
        initiative branch, and an initiative declaring none leaves it waiting on main."""
        upstream = issue(2, '[I02:E00] Producer: Work', repo='o/other', body=epic_body(
            (f"[W01]({url('pull', 9, 'o/other')})", 'Produce', '')))
        key = ('o/r', 3)
        dependency = f"[I02:E00:W01]({url('issues', 2, 'o/other')})"
        consumer = issue(3, '[I02:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency)))
        pulls = [pr(9, '[I02:E00] Produce', merged='2026-01-01T00:00:00Z', repo='o/other',
                    base='i02/e00/main', head='i02/e00/w01-produce'),
                 pr(12, '[I02:E00] Producer', merged='2026-01-02T00:00:00Z', repo='o/other',
                    base='i02/main', head='i02/e00/main')]
        rows = initiative_body((f"[E00]({url('issues', 2, 'o/other')})", ''), (f"[E01]({url('issues', 3)})", ''))
        for declaration, answer in (('Branch: `i02/main`', Resolution.MET), ('', Resolution.UNMET)):
            with self.subTest(declaration=declaration):
                parent = issue(1, '[I02] Shared: Initiative',
                               body=f'## Overview\n\nOne merge.\n\n{declaration}\n\n{rows}')
                board = Board({('o/other', 2): upstream, key: consumer, ('o/r', 1): parent}, [], 'o/r', pulls)
                self.assertIs(board.met(dependency, key, {}, 'consumer'), answer)
                if answer is Resolution.MET:
                    self.assertIn('consumer: I02:E00:W01 o/other#9 available on o/other i02/main by o/other#12',
                                  board.outputs.lines)

    def test_a_cross_repository_consumer_of_another_initiative_reads_its_own_declared_branch_alone(self):
        """I01 declares i01/main; a producer of I02 whose base merged into i01/main is not integrated for I01's
        consumer, which waits on main, and the absent reading names that route."""
        upstream = issue(2, '[I02:E00] Producer: Work', repo='o/other', body=epic_body(
            (f"[W01]({url('pull', 9, 'o/other')})", 'Produce', '')))
        key = ('o/r', 3)
        dependency = f"[I02:E00:W01]({url('issues', 2, 'o/other')})"
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency)))
        pulls = [pr(9, '[I02:E00] Produce', merged='2026-01-01T00:00:00Z', repo='o/other',
                    base='i02/e00/main', head='i02/e00/w01-produce'),
                 pr(12, '[I02:E00] Producer', merged='2026-01-02T00:00:00Z', repo='o/other',
                    base='i01/main', head='i02/e00/main')]
        parent = issue(1, '[I01] Consumer: Initiative', body='## Overview\n\nOne merge.\n\nBranch: `i01/main`\n\n'
                       + initiative_body((f"[E01]({url('issues', 3)})", '')))
        board = Board({('o/other', 2): upstream, key: consumer, ('o/r', 1): parent}, [], 'o/r', pulls)
        self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.UNMET)
        self.assertIn('consumer: I02:E00:W01 o/other#9 absent: o/other i02/e00/main has not merged into main since',
                      board.outputs.lines)

    def test_a_consumer_outside_the_initiative_reads_the_output_once_the_initiative_review_merges(self):
        """I02 declares i02/main: the producer's epic review carries its base there, and I02's initiative review
        then carries i02/main into main, which is where a consumer of I01 reads it."""
        upstream = issue(2, '[I02:E00] Producer: Work', repo='o/other', body=epic_body(
            (f"[W01]({url('pull', 9, 'o/other')})", 'Produce', '')))
        key = ('o/r', 3)
        dependency = f"[I02:E00:W01]({url('issues', 2, 'o/other')})"
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency)))
        producer_initiative = issue(5, '[I02] Producer: Initiative', repo='o/other',
                                    body='## Overview\n\nOne merge.\n\nBranch: `i02/main`\n\n'
                                    + initiative_body((f"[E00]({url('issues', 2, 'o/other')})", '')))
        issues = {('o/other', 2): upstream, key: consumer, ('o/other', 5): producer_initiative}
        pulls = [pr(9, '[I02:E00] Produce', merged='2026-01-01T00:00:00Z', repo='o/other',
                    base='i02/e00/main', head='i02/e00/w01-produce')]
        board = Board(issues, [], 'o/r', pulls)
        self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.UNMET)
        self.assertIn('consumer: I02:E00:W01 o/other#9 absent: o/other i02/e00/main has not merged into i02/main '
                      'since', board.outputs.lines)
        pulls.append(pr(12, '[I02:E00] Producer', merged='2026-01-02T00:00:00Z', repo='o/other',
                        base='i02/main', head='i02/e00/main'))
        board = Board(issues, [], 'o/r', pulls)
        self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.UNMET)
        self.assertIn('consumer: I02:E00:W01 o/other#9 absent: o/other i02/main has not merged into main since',
                      board.outputs.lines)
        pulls.append(pr(13, '[I02] Producer', merged='2026-01-03T00:00:00Z', repo='o/other',
                        base='main', head='i02/main'))
        unread = {k: v for k, v in issues.items() if k != ('o/other', 5)}
        for given in (issues, unread):
            with self.subTest(initiative=len(given)):
                board = Board(given, [], 'o/r', pulls)
                self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.MET)
                self.assertIn('consumer: I02:E00:W01 o/other#9 available on o/other main by o/other#13 through '
                              'i02/main', board.outputs.lines)

    def test_an_initiative_review_merged_before_the_carry_does_not_carry_the_output(self):
        """I02's initiative review #11 merged i02/main into main before #12 carried the producer's base into
        i02/main, so main does not hold the output."""
        upstream = issue(2, '[I02:E00] Producer: Work', repo='o/other', body=epic_body(
            (f"[W01]({url('pull', 9, 'o/other')})", 'Produce', '')))
        key = ('o/r', 3)
        dependency = f"[I02:E00:W01]({url('issues', 2, 'o/other')})"
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency)))
        producer_initiative = issue(5, '[I02] Producer: Initiative', repo='o/other',
                                    body='## Overview\n\nOne merge.\n\nBranch: `i02/main`\n\n'
                                    + initiative_body((f"[E00]({url('issues', 2, 'o/other')})", '')))
        pulls = [pr(9, '[I02:E00] Produce', merged='2026-01-01T00:00:00Z', repo='o/other',
                    base='i02/e00/main', head='i02/e00/w01-produce'),
                 pr(11, '[I02] Producer', merged='2026-01-01T12:00:00Z', repo='o/other',
                    base='main', head='i02/main'),
                 pr(12, '[I02:E00] Producer', merged='2026-01-02T00:00:00Z', repo='o/other',
                    base='i02/main', head='i02/e00/main')]
        board = Board({('o/other', 2): upstream, key: consumer, ('o/other', 5): producer_initiative}, [], 'o/r',
                      pulls)
        self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.UNMET)
        self.assertIn('consumer: I02:E00:W01 o/other#9 absent: o/other i02/main has not merged into main since',
                      board.outputs.lines)

    def test_a_same_initiative_consumer_waits_on_the_declared_branch_by_name(self):
        upstream = issue(2, '[I02:E00] Producer: Work', repo='o/other', body=epic_body(
            (f"[W01]({url('pull', 9, 'o/other')})", 'Produce', '')))
        key = ('o/r', 3)
        dependency = f"[I02:E00:W01]({url('issues', 2, 'o/other')})"
        consumer = issue(3, '[I02:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency)))
        pulls = [pr(9, '[I02:E00] Produce', merged='2026-01-01T00:00:00Z', repo='o/other',
                    base='i02/e00/main', head='i02/e00/w01-produce')]
        parent = issue(1, '[I02] Shared: Initiative', body='## Overview\n\nOne merge.\n\nBranch: `i02/main`\n\n'
                       + initiative_body((f"[E01]({url('issues', 3)})", '')))
        board = Board({('o/other', 2): upstream, key: consumer, ('o/r', 1): parent}, [], 'o/r', pulls)
        self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.UNMET)
        self.assertIn('consumer: I02:E00:W01 o/other#9 absent: o/other i02/e00/main has not merged into i02/main '
                      'since', board.outputs.lines)

    def test_a_cross_repository_commit_needs_checkout_ancestry_evidence(self):
        upstream = issue(2, '[I02:E00] Producer: Work', repo='o/other', body=epic_body(
            (f"[W01]({url('commit', 'b41c0bf3e2201452ba9b9fffe6c681b157a5e946', 'o/other')})",
             'Produce', '')))
        key = ('o/r', 3)
        dependency = f"[I02:E00:W01]({url('issues', 2, 'o/other')})"
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency)))
        board = Board({('o/other', 2): upstream, key: consumer}, [], 'o/r')
        self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.UNMET)
        self.assertIn('o/other engineering needs a checkout to verify its commit', board.outputs.lines[0])

    def test_a_cross_repository_output_merged_into_a_task_branch_is_unverified(self):
        upstream = issue(2, '[I02:E00] Producer: Work', repo='o/other',
                         body=epic_body((f"[W01]({url('pull', 9, 'o/other')})", 'Produce', '')))
        key = ('o/r', 3)
        dependency = f"[I02:E00:W01]({url('issues', 2, 'o/other')})"
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency)))
        pulls = [pr(9, '[I02:E00] Produce', merged='2026-01-01T00:00:00Z', repo='o/other',
                    base='i02/e00/w02-stack', head='i02/e00/w01-produce')]
        board = Board({('o/other', 2): upstream, key: consumer}, [], 'o/r', pulls)
        self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.UNMET)
        self.assertEqual(board.outputs.lines, ['consumer: I02:E00:W01 o/other#9 unverified: it merged into '
                                               'i02/e00/w02-stack, which is neither an epic base, an initiative '
                                               'branch nor a long-lived branch'])

    def test_an_integration_merged_before_the_delivery_does_not_carry_it(self):
        upstream = issue(2, '[I02:E00] Producer: Work', repo='o/other',
                         body=epic_body((f"[W01]({url('pull', 9, 'o/other')})", 'Produce', '')))
        key = ('o/r', 3)
        dependency = f"[I02:E00:W01]({url('issues', 2, 'o/other')})"
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency)))
        pulls = [pr(9, '[I02:E00] Produce', merged='2026-01-03T00:00:00Z', repo='o/other', base='i02/e00/main'),
                 pr(12, '[I02:E00] Producer', merged='2026-01-02T00:00:00Z', repo='o/other',
                    base='main', head='i02/e00/main')]
        board = Board({('o/other', 2): upstream, key: consumer}, [], 'o/r', pulls)
        self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.UNMET)

    def test_a_same_repository_output_is_unverified_without_a_checkout(self):
        key = ('o/r', 3)
        producer = issue(2, '[I01:E00] Producer: Work', 'closed',
                         body=epic_body((f"[W01]({url('pull', 9)})", 'Produce', '')))
        dependency = f"[E00:W01]({url('issues', 2)})"
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency)))
        pulls = [pr(9, '[I01:E00] Produce', merged='2026-01-01T00:00:00Z', base='i01/e00/main')]
        board = Board({('o/r', 2): producer, key: consumer}, [], 'o/r', pulls)
        self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.UNMET)
        self.assertEqual(board.outputs.lines, ['consumer: E00:W01 #9 unverified: no checkout to read it in'])
        self.assertEqual(board.unresolved, [])

    def test_missing_prerequisite_is_reported_and_blocks(self):
        key = ('o/r', 3)
        dependency = f"[E00:W01]({url('issues', 2)})"
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency)))
        board = Board({key: consumer}, [], 'o/r')
        self.assertIs(board.met(dependency, key, {}, 'consumer'), Resolution.UNRESOLVABLE)
        self.assertEqual(board.unresolved, ['consumer: cannot resolve E00:W01: #2 is not given'])

    def test_local_task_dependency_uses_the_task_merge(self):
        key = ('o/r', 2)
        epic = issue(2, '[I01:E00] Local: Work', body=epic_body(
            (f"[W01]({url('pull', 9)})", 'Produce', ''), ('W02', 'Consume', 'W01')))
        board = Board({key: epic}, [], 'o/r', [pr(9, '[I01:E00] Produce', merged='2026-01-01T00:00:00Z')])
        self.assertIs(board.met('W01', key, {}, 'local'), Resolution.MET)

    def test_delivered_outputs_retain_their_declared_branches(self):
        key = ('o/r', 2)
        identity = 'b41c0bf3e2201452ba9b9fffe6c681b157a5e946'
        commit = url('commit', identity)
        epic = issue(2, '[I01:E00] Producer: Work', body=epic_body(
            (f"[W01]({commit}), [W01]({url('pull', 9)})", 'Produce', '')))
        pull = pr(9, '[I01:E00] Produce', merged='2026-01-01T00:00:00Z', base='i01/e00/main')
        pull['merge_commit_sha'] = 'product-merge'
        board = Board({key: epic}, [], 'o/r', [pull])
        outputs = board.delivered_outputs(key, 'W01')
        self.assertEqual([(output.identity, output.branch) for output in outputs],
                         [(identity, 'engineering'), ('product-merge', 'main')])
        self.assertIsNone(outputs[0].pull)
        self.assertIs(outputs[1].pull, pull)

    def test_a_pushed_commit_beside_an_open_pull_request_leaves_the_row_undelivered(self):
        key = ('o/r', 2)
        commit = url('commit', 'b41c0bf3e2201452ba9b9fffe6c681b157a5e946')
        epic = issue(2, '[I01:E00] Local: Work', body=epic_body(
            (f"[W01]({url('pull', 9)}), [W01]({commit})", 'Produce', ''), ('W02', 'Consume', 'W01')))
        board = Board({key: epic}, [], 'o/r', [pr(9, '[I01:E00] Produce')])
        self.assertIs(board.met('W01', key, {}, 'local'), Resolution.UNMET)


class UnresolvableDependencies(unittest.TestCase):
    """An entry the cell cannot resolve, told apart from one waiting on delivery."""

    def consumer(self, dependency: str) -> tuple[Board, tuple[str, int]]:
        key = ('o/r', 3)
        epic = issue(3, '[I01:E01] Consumer: Work', body=epic_body(
            (f"[W01]({url('pull', 9)})", 'Produce', ''), ('W02', 'Consume', dependency)))
        return Board({key: epic}, [], 'o/r', [pr(9, '[I01:E01] Produce', merged='2026-01-01T00:00:00Z')]), key

    def test_an_entry_naming_no_row_and_linking_no_issue_cannot_resolve(self):
        board, key = self.consumer('E05 (W04)')
        self.assertIs(board.met('E05 (W04)', key, {}, 'E01:W02'), Resolution.UNRESOLVABLE)
        self.assertEqual(board.unresolved,
                         ['E01:W02: cannot resolve E05 (W04): it names no row and links no issue'])

    def test_a_row_the_epic_does_not_carry_cannot_resolve(self):
        board, key = self.consumer('W07')
        self.assertIs(board.met('W07', key, {}, 'E01:W02'), Resolution.UNRESOLVABLE)
        self.assertEqual(board.unresolved, ['E01:W02: cannot resolve W07: #3 has no such row'])

    def test_a_prerequisite_that_has_not_landed_is_unmet(self):
        board, key = self.consumer('W02')
        self.assertIs(board.met('W02', key, {}, 'E01:W03'), Resolution.UNMET)
        self.assertEqual(board.unresolved, [])

    def test_a_delivered_prerequisite_is_met(self):
        board, key = self.consumer('W01')
        self.assertIs(board.met('W01', key, {}, 'E01:W02'), Resolution.MET)

    def test_every_entry_of_a_cell_is_read(self):
        board, key = self.consumer('W07, W08')
        self.assertIs(board.met('W07, W08', key, {}, 'E01:W02'), Resolution.UNRESOLVABLE)
        self.assertEqual(board.unresolved, ['E01:W02: cannot resolve W07: #3 has no such row',
                                            'E01:W02: cannot resolve W08: #3 has no such row'])

    def test_an_unresolvable_entry_outranks_an_unmet_one(self):
        board, key = self.consumer('W02, W07')
        self.assertIs(board.met('W02, W07', key, {}, 'E01:W03'), Resolution.UNRESOLVABLE)

    def test_an_unreadable_table_cannot_resolve_rather_than_ending_the_run(self):
        producer = issue(2, '[I01:E00] Producer: Work', body=epic_body(
            (f"[W01]({url('pull', 9)}), [W02]({url('pull', 9)})", 'Produce', '')))
        key = ('o/r', 3)
        dependency = f"[E00:W01]({url('issues', 2)})"
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(('W01', 'Consume', dependency)))
        board = Board({('o/r', 2): producer, key: consumer}, [], 'o/r')
        self.assertIs(board.met(dependency, key, {}, 'E01:W01'), Resolution.UNRESOLVABLE)
        self.assertEqual(board.unresolved, ['E01:W01: cannot resolve W01: W01: every link on a task row '
                                            'names that row; resolve the others'])


class IssueDependencies(unittest.TestCase):
    """A #N entry names the issue its link names, and the row's own repository's issue unlinked."""

    def board(self) -> tuple[Board, tuple[str, int]]:
        """A consumer in o/r beside issue 9 of o/r, closed, and issue 9 of o/skills, open."""
        key = ('o/r', 3)
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(('W01', 'Consume', '')))
        home = issue(9, 'Home issue', 'closed', '2026-01-01T00:00:00Z')
        outside = issue(9, 'Outside issue', repo='o/skills')
        return Board({key: consumer, ('o/r', 9): home, ('o/skills', 9): outside}, [], 'o/r'), key

    def test_a_link_to_another_repository_names_that_repository_s_issue(self):
        board, key = self.board()
        dependency = f"[#9]({url('issues', 9, 'o/skills')})"
        self.assertIs(board.met(dependency, key, {}, 'E01:W01'), Resolution.UNMET)
        self.assertEqual(board.unresolved, [])

    def test_a_link_to_another_repository_names_its_issue_whatever_the_text(self):
        board, key = self.board()
        dependency = f"[#4]({url('issues', 9, 'o/skills')})"
        self.assertIs(board.met(dependency, key, {}, 'E01:W01'), Resolution.UNMET)
        self.assertEqual(board.unresolved, [])

    def test_a_link_carrying_a_fragment_names_its_issue(self):
        board, key = self.board()
        dependency = f"[#9]({url('issues', 9, 'o/skills')}#issuecomment-1)"
        self.assertIs(board.met(dependency, key, {}, 'E01:W01'), Resolution.UNMET)
        self.assertEqual(board.unresolved, [])

    def test_a_number_whose_link_names_no_issue_cannot_resolve(self):
        board, key = self.board()
        dependency = f"[#9]({url('pull', 9, 'o/skills')})"
        self.assertIs(board.met(dependency, key, {}, 'E01:W01'), Resolution.UNRESOLVABLE)
        self.assertEqual(board.unresolved, ['E01:W01: cannot resolve #9: its link names no issue'])

    def test_an_unlinked_number_names_the_row_s_own_repository_s_issue(self):
        board, key = self.board()
        self.assertIs(board.met('#9', key, {}, 'E01:W01'), Resolution.MET)
        self.assertEqual(board.unresolved, [])

    def test_a_number_and_link_naming_different_issues_of_the_repository_cannot_resolve(self):
        board, key = self.board()
        dependency = f"[#9]({url('issues', 4)})"
        self.assertIs(board.met(dependency, key, {}, 'E01:W01'), Resolution.UNRESOLVABLE)
        self.assertEqual(board.unresolved, ['E01:W01: cannot resolve #9: its link names #4'])


class EpicPrerequisites(unittest.TestCase):
    def test_an_initiative_row_dependency_gates_the_whole_epic(self):
        key = ('o/r', 3)
        producer = issue(2, '[I01:E00] Producer: Work', body=epic_body(('W01', 'Produce', '')))
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(('W01', 'Work', '')))
        initiative = issue(1, '[I01] Theme: Work', body=initiative_body(
            (f"[E00]({url('issues', 2)})", ''), (f"[E01]({url('issues', 3)})", f"[E00]({url('issues', 2)})")))
        board = Board({('o/r', 1): initiative, ('o/r', 2): producer, key: consumer}, [], 'o/r')
        self.assertIs(board.epic_prerequisites_met(key, {}, 'consumer'), Resolution.UNMET)
        producer['state'], producer['state_reason'] = 'closed', 'completed'
        self.assertIs(board.epic_prerequisites_met(key, {}, 'consumer'), Resolution.MET)

    def test_a_task_row_dependency_leaves_the_epic_open(self):
        key = ('o/r', 3)
        consumer = issue(3, '[I01:E01] Consumer: Work', body=epic_body(
            ('W01', 'Consume', f"[E00:W01]({url('issues', 2)})")))
        initiative = issue(1, '[I01] Theme: Work', body=initiative_body((f"[E01]({url('issues', 3)})", '')))
        board = Board({('o/r', 1): initiative, key: consumer}, [], 'o/r')
        self.assertIs(board.epic_prerequisites_met(key, {}, 'consumer'), Resolution.MET)


class Startable(unittest.TestCase):
    """The delivery and planning prerequisites of an unstarted epic."""

    def board(self, questions: bool = False) -> tuple[Board, dict]:
        producer = issue(2, '[I01:E00] Producer: Work', body=epic_body(('W01', 'Produce', '')))
        body = epic_body(('W01', 'Work', '')) + ('\n## Open Questions\n\n- Which shape?\n' if questions else '')
        consumer = issue(3, '[I01:E01] Consumer: Work', body=body)
        initiative = issue(1, '[I01] Theme: Work', body=initiative_body(
            (f"[E00]({url('issues', 2)})", ''), (f"[E01]({url('issues', 3)})", f"[E00]({url('issues', 2)})")))
        return Board({('o/r', 1): initiative, ('o/r', 2): producer, ('o/r', 3): consumer}, [], 'o/r'), producer

    def startable(self, board: Board, depends: str) -> Resolution:
        return board.startable(('o/r', 1), ('o/r', 3), depends, {'E00': ('o/r', 2)}, 'E01')

    def test_an_epic_waits_on_its_prerequisite_epic(self):
        board, producer = self.board()
        self.assertIs(self.startable(board, 'E00'), Resolution.UNMET)
        producer['state'], producer['state_reason'] = 'closed', 'completed'
        self.assertIs(self.startable(board, 'E00'), Resolution.MET)

    def test_an_open_question_holds_an_epic_whose_delivery_is_met(self):
        board, producer = self.board(questions=True)
        producer['state'], producer['state_reason'] = 'closed', 'completed'
        self.assertIs(self.startable(board, 'E00'), Resolution.UNMET)

    def test_a_question_in_a_later_open_questions_section_still_holds_the_epic(self):
        board, producer = self.board(questions=True)
        consumer = board.issues['o/r', 3]
        consumer['body'] = consumer['body'].replace(
            '## Open Questions', '## Open Questions\n\n## Open Questions', 1)
        producer['state'], producer['state_reason'] = 'closed', 'completed'
        self.assertIs(self.startable(board, 'E00'), Resolution.UNMET)

    def test_an_entry_that_cannot_resolve_is_the_answer(self):
        board, producer = self.board()
        producer['state'], producer['state_reason'] = 'closed', 'completed'
        self.assertIs(self.startable(board, 'E09 (W04)'), Resolution.UNRESOLVABLE)


def board_fields(*names: str) -> list[dict]:
    return [{'id': 7, 'name': 'Status', 'options': [{'name': name, 'id': n} for n, name in enumerate(names, start=1)]}]


class InitiativeStatus(unittest.TestCase):
    def planned(self, initiative: dict, epic: dict, *statuses: str, held: str = 'In Progress', reviews=()) -> str:
        initiative['id'], epic['id'] = 11, 12
        initiative['assignees'] = epic['assignees'] = [{'login': 'me'}]
        on_board = [item(initiative, held), item(epic, 'Done')]
        on_board[0]['id'], on_board[1]['id'] = 100, 101
        with tempfile.TemporaryDirectory() as tmp:
            root, epic_path = Path(tmp, 'initiative.json'), Path(tmp, 'epic.json')
            fields, items, pulls = Path(tmp, 'fields.json'), Path(tmp, 'items.json'), Path(tmp, 'prs.json')
            held_links = Path(tmp, 'links.json')
            reviews_path = Path(tmp, 'reviews.json')
            reviews_path.write_text(json.dumps(saved(reviews)))
            root.write_text(json.dumps(initiative))
            epic_path.write_text(json.dumps(epic))
            fields.write_text(json.dumps(board_fields(*statuses)))
            items.write_text(json.dumps(on_board))
            pulls.write_text('')
            held_links.write_text('[]')
            done = run('board.py', str(root), '--epics', str(epic_path), '--prs', str(pulls),
                       '--links', str(held_links),
                       '--board', 'users/o/projectsV2/9', '--fields', str(fields), '--items', str(items),
                       '--out', str(Path(tmp, 'out')), '--assignee', 'me',
                       '--agent-reviews', str(reviews_path))
            self.assertEqual(done.returncode, 0, done.stderr)
            return done.stdout

    def ticked(self, state: str = 'open') -> tuple[dict, dict]:
        epic = issue(2, '[I01:E00] First: Epic', 'closed')
        body = initiative_body((f"[E00]({url('issues', 2)})", '')).replace('- [ ] **AC1.**', '- [x] **AC1.**')
        return issue(1, '[I01] First: Initiative', state, body=body), epic

    def test_ticked_criteria_move_an_open_initiative_to_in_review(self):
        initiative, epic = self.ticked()
        out = self.planned(initiative, epic, 'Backlog', 'Ready', 'In Progress', 'In Review', 'Done')
        self.assertIn('set #1 [I01] First: Initiative: In Progress → In Review', out)

    def test_an_unticked_criterion_leaves_the_initiative_in_progress(self):
        epic = issue(2, '[I01:E00] First: Epic', 'closed')
        initiative = issue(1, '[I01] First: Initiative', body=initiative_body((f"[E00]({url('issues', 2)})", '')))
        out = self.planned(initiative, epic, 'Backlog', 'Ready', 'In Progress', 'In Review', 'Done')
        self.assertNotIn('→ In Review', out)
        self.assertIn('to do: 0', out)

    def test_a_closed_initiative_is_done(self):
        initiative, epic = self.ticked('closed')
        out = self.planned(initiative, epic, 'Backlog', 'Ready', 'In Progress', 'In Review', 'Done', held='In Review')
        self.assertIn('set #1 [I01] First: Initiative: In Review → Done', out)

    def test_in_review_falls_back_when_the_board_lacks_it(self):
        initiative, epic = self.ticked()
        out = self.planned(initiative, epic, 'Backlog', 'Ready', 'In Progress', 'Done', held='Ready')
        self.assertIn('set #1 [I01] First: Initiative: Ready → In Progress', out)
        self.assertNotIn('In Review', out)

    def open_pair(self, initiative_status: str, epic_status: str, epic: dict | None = None,
                  pulls: str = '', held: tuple[dict, ...] = (), tasks: tuple[dict, ...] = (),
                  statuses: tuple[str, ...] = ('Backlog', 'Ready', 'In Progress', 'Done'),
                  code: int = 0, reviews=(), task_held: tuple[str, ...] = ()) -> str:
        epic = epic or issue(2, '[I01:E00] First: Epic', body=epic_body(('W01', 'Go', '')))
        initiative = issue(1, '[I01] First: Initiative',
                           body=initiative_body((f"[E00]({url('issues', 2)})", '')))
        initiative['id'], epic['id'] = 11, 12
        if initiative_status != 'Backlog':
            initiative['assignees'] = [{'login': 'me'}]
        if epic_status != 'Backlog':
            epic['assignees'] = [{'login': 'me'}]
        on_board = [item(initiative, initiative_status), item(epic, epic_status)]
        on_board[0]['id'], on_board[1]['id'] = 100, 101
        for n, task in enumerate(tasks):
            task['id'] = 20 + n
            task['assignees'] = [{'login': 'me'}]
            on_board.append({**item(task, task_held[n] if task_held else 'Backlog'), 'id': 200 + n})
        with tempfile.TemporaryDirectory() as tmp:
            root, epic_path = Path(tmp, 'initiative.json'), Path(tmp, 'epic.json')
            fields, items, prs = Path(tmp, 'fields.json'), Path(tmp, 'items.json'), Path(tmp, 'prs.json')
            held_links = Path(tmp, 'links.json')
            reviews_path = Path(tmp, 'reviews.json')
            reviews_path.write_text(json.dumps(saved(reviews)))
            root.write_text(json.dumps(initiative))
            epic_path.write_text(json.dumps(epic))
            fields.write_text(json.dumps(board_fields(*statuses)))
            items.write_text(json.dumps(on_board))
            prs.write_text(pulls)
            held_links.write_text(json.dumps(list(held)))
            task_paths = []
            for n, task in enumerate(tasks):
                path = Path(tmp, f'task-{n}.json')
                path.write_text(json.dumps(task))
                task_paths.append(str(path))
            done = run('board.py', str(root), '--epics', str(epic_path), '--prs', str(prs),
                       '--links', str(held_links), *(['--tasks', *task_paths] if task_paths else []),
                       '--board', 'users/o/projectsV2/9', '--fields', str(fields), '--items', str(items),
                       '--out', str(Path(tmp, 'out')), '--assignee', 'me',
                       '--agent-reviews', str(reviews_path))
            self.assertEqual(done.returncode, code, done.stderr)
            return done.stdout

    def test_a_task_gated_on_an_unresolvable_entry_keeps_its_status(self):
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body(('W01', 'Go', 'E05 (W04)')))
        task = issue(3, '[I01:E00:W01] Go: Work')
        out = self.open_pair('In Progress', 'Ready', epic, tasks=(task,), code=1)
        self.assertIn('cannot resolve E05 (W04)', out)
        self.assertNotIn('[I01:E00:W01] Go: Work:', out)

    def test_an_unstarted_epic_stays_in_backlog(self):
        out = self.open_pair('Backlog', 'Backlog')
        self.assertNotIn('→ Ready', out)
        self.assertIn('to do: 0', out)

    def test_a_ready_initiative_with_no_delivery_stays_ready(self):
        out = self.open_pair('Ready', 'Backlog')
        self.assertNotIn('→ Backlog', out)
        self.assertIn('to do: 0', out)

    def test_a_delivered_row_alone_leaves_the_epic_out_of_progress(self):
        epic = issue(2, '[I01:E00] First: Epic',
                     body=epic_body(('[W01](https://github.com/o/r/pull/9)', 'Go', '')))
        merged = json.dumps(pr(9, '[I01:E00] Go', merged='2026-01-01T00:00:00Z')) + '\n'
        for held in ('In Progress', 'In Review'):
            out = self.open_pair('In Progress', held, epic, merged)
            self.assertIn(f'set #2 [I01:E00] First: Epic: {held} → Backlog', out)

    def test_an_open_pull_request_with_an_unticked_criterion_leaves_the_epic_in_progress(self):
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body(('W01', 'Go', '')))
        open_pr = json.dumps(pr(9, '[I01:E00] Go')) + '\n'
        out = self.open_pair('Backlog', 'Backlog', epic, open_pr,
                             statuses=('Backlog', 'Ready', 'In Progress', 'In Review', 'Done'))
        self.assertIn('set #2 [I01:E00] First: Epic: Backlog → In Progress', out)
        self.assertNotIn('→ In Review', out)

    def test_current_review_moves_epic_to_review_and_changed_target_retracts_it(self):
        epic = issue(2, '[I01:E00] First: Epic',
                     body=epic_body(('[W01](https://github.com/o/r/pull/9)', 'Go', ''))
                     .replace('- [ ] **AC1.**', '- [x] **AC1.**'))
        pull, record = reviewed_pr('01:E00')
        merged = pr(9, '[I01:E00] Go', merged='2026-01-01T00:00:00Z')
        out = self.open_pair('In Progress', 'In Progress', epic,
                             json.dumps(merged) + '\n' + json.dumps(pull),
                             held=(links(10, 2),), reviews=(record,),
                             statuses=('Backlog', 'Ready', 'In Progress', 'In Review', 'Done'))
        self.assertIn('In Progress → In Review', out)
        pull['base']['sha'] = 'c' * 40
        out = self.open_pair('In Progress', 'In Review', epic,
                             json.dumps(merged) + '\n' + json.dumps(pull),
                             held=(links(10, 2),), reviews=(record,), code=1,
                             statuses=('Backlog', 'Ready', 'In Progress', 'In Review', 'Done'))
        self.assertIn('In Review → In Progress', out)
        self.assertIn('stale agent review', out)

    def test_ticked_criteria_without_agent_review_hold_epic_in_progress(self):
        epic = issue(2, '[I01:E00] First: Epic',
                     body=epic_body(('[W01](https://github.com/o/r/pull/9)', 'Go', ''))
                     .replace('- [ ] **AC1.**', '- [x] **AC1.**'))
        merged = json.dumps(pr(9, '[I01:E00] Go', merged='2026-01-01T00:00:00Z')) + '\n'
        out = self.open_pair('In Progress', 'In Progress', epic, merged,
                             statuses=('Backlog', 'Ready', 'In Progress', 'In Review', 'Done'), code=1)
        self.assertNotIn('→ In Review', out)
        self.assertIn('missing open epic integration pull request', out)

    def test_a_task_is_ready_though_a_sibling_row_waits_on_another_epic(self):
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body(
            (f"[W01]({url('issues', 3)})", 'Go', ''),
            ('W02', 'Consume', f"[E01:W01]({url('issues', 4)})")))
        task = issue(3, '[I01:E00:W01] Go: Task')
        out = self.open_pair('Ready', 'Ready', epic, tasks=(task,),
                             statuses=('Backlog', 'Ready', 'In Progress', 'In Review', 'Done'))
        self.assertIn('[I01:E00:W01] Go: Task: Backlog → Ready', out)

    def task_pair(self, held: tuple[dict, ...], draft: bool = False, base: str | None = None,
                  head: str | None = None) -> str:
        """An epic whose W01 links a task issue, and an open pull request naming the epic."""
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body((f"[W01]({url('issues', 3)})", 'Go', '')))
        task = issue(3, '[I01:E00:W01] Go: Task')
        open_pr = pr(9, '[I01:E00] Go', draft=draft, base=base, head=head)
        return self.open_pair('In Progress', 'In Progress', epic, json.dumps(open_pr) + '\n', held=held,
                              tasks=(task,), statuses=('Backlog', 'Ready', 'In Progress', 'In Review', 'Done'))

    def test_a_ready_pull_request_linking_the_task_issue_puts_it_in_progress(self):
        out = self.task_pair((links(9, 3),))
        self.assertIn('set #3 [I01:E00:W01] Go: Task: Backlog → In Progress', out)
        self.assertNotIn('→ In Review', out)

    def test_a_draft_pull_request_linking_the_task_issue_puts_it_in_progress(self):
        out = self.task_pair((links(9, 3),), draft=True)
        self.assertIn('set #3 [I01:E00:W01] Go: Task: Backlog → In Progress', out)
        self.assertNotIn('→ In Review', out)

    def test_an_integration_pull_request_linking_the_task_issue_leaves_it_waiting(self):
        for draft in (False, True):
            with self.subTest(draft=draft):
                out = self.task_pair((links(9, 3, 2),), draft=draft, base='workspace', head='i01/e00/workspace')
                self.assertNotIn('[I01:E00:W01] Go: Task: Backlog →', out)
                self.assertIn('set #2 [I01:E00] First: Epic: In Progress → Backlog', out)

    def test_a_merged_pull_request_and_a_completed_task_issue_put_it_done(self):
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body((f"[W01]({url('issues', 3)})", 'Go', '')))
        task = issue(3, '[I01:E00:W01] Go: Task', 'closed')
        merged = pr(9, '[I01:E00] Go', merged='2026-01-01T00:00:00Z', base='i01/e00/workspace')
        review = pr(10, '[I01:E00] First', draft=True, base='workspace', head='i01/e00/workspace')
        out = self.open_pair('In Progress', 'In Progress', epic, json.dumps(merged) + '\n' + json.dumps(review),
                             held=(links(9, 3), links(10, 2)), tasks=(task,),
                             statuses=('Backlog', 'Ready', 'In Progress', 'In Review', 'Done'))
        self.assertIn('set #3 [I01:E00:W01] Go: Task: Backlog → Done', out)

    def test_a_pull_request_linking_nothing_leaves_the_task_issue_ready(self):
        out = self.task_pair(())
        self.assertNotIn('→ In Review', out)
        self.assertIn('set #3 [I01:E00:W01] Go: Task: Backlog → Ready', out)

    def held_row(self, link: str) -> str:
        """An epic whose W01 id carries the given link, with the task issue its title names."""
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body((f'[W01]({link})', 'Go', '')))
        return self.open_pair('In Progress', 'In Progress', epic, tasks=(issue(3, '[I01:E00:W01] Go: Task'),),
                              statuses=('Backlog', 'Ready', 'In Progress', 'In Review', 'Done'))

    def test_a_row_a_session_holds_puts_its_task_issue_in_progress(self):
        record = 'https://github.com/o/r/tree/engineering/artifacts/planning/2026-10-06-2-i01-e00-w01-go/'
        self.assertIn('set #3 [I01:E00:W01] Go: Task: Backlog → In Progress', self.held_row(record))

    def test_a_row_linking_its_work_item_leaves_the_task_issue_out_of_progress(self):
        item_file = 'https://github.com/o/r/blob/engineering/artifacts/planning/2026-10-06-2-i01-e00-w01-go/w01.md'
        self.assertNotIn('→ In Progress', self.held_row(item_file))

    def test_a_backlog_epic_takes_its_unstarted_task_issues_and_keeps_done(self):
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body(
            (f"[W01]({url('issues', 3)})", 'Go', ''), (f"[W02]({url('issues', 4)})", 'Done', '')))
        unstarted = issue(3, '[I01:E00:W01] Go: Task')
        done = issue(4, '[I01:E00:W02] Done: Task', 'closed')
        out = self.open_pair('Backlog', 'Backlog', epic, tasks=(unstarted, done), task_held=('Ready', 'Done'),
                             statuses=('Backlog', 'Ready', 'In Progress', 'In Review', 'Done'))
        self.assertIn('set #3 [I01:E00:W01] Go: Task: Ready → Backlog', out)
        self.assertIn("--method DELETE repos/o/r/issues/3/assignees -f 'assignees[]=me'", out)
        self.assertNotIn('set #4', out)
        self.assertNotIn('DELETE repos/o/r/issues/4/assignees', out)

    def test_a_ready_epic_with_a_delivered_row_stays_ready(self):
        epic = issue(2, '[I01:E00] First: Epic',
                     body=epic_body(('[W01](https://github.com/o/r/pull/9)', 'Go', '')))
        merged = json.dumps(pr(9, '[I01:E00] Go', merged='2026-01-01T00:00:00Z')) + '\n'
        out = self.open_pair('Ready', 'Ready', epic, merged)
        self.assertNotIn('→ In Progress', out)
        self.assertIn('to do: 0', out)


RECORD = 'https://github.com/o/r/tree/engineering/artifacts/planning/2026-11-01-2-i01-e00-w01-go/'
STATUSES = ('Backlog', 'Ready', 'In Progress', 'In Review', 'Done')


def placed(initiative: dict, epics: list[tuple[dict, str | None]], pulls: list[dict] = (),
           initiative_status: str | None = 'Backlog', reviews=(), held=(), code: int = 0,
           others: tuple[tuple[dict, str], ...] = ()) -> str:
    """board.py on one initiative and its epics, each with the Status it holds; None is off the board.
    Others are further board items, each with its Status, that board.py is not given as issues."""
    initiative['id'] = 11
    on_board = [] if initiative_status is None else [{**item(initiative, initiative_status), 'id': 100}]
    for n, (epic, status) in enumerate(epics):
        epic['id'] = 12 + n
        if status is not None:
            on_board.append({**item(epic, status), 'id': 101 + n})
    for n, (other, status) in enumerate(others):
        on_board.append({**item(other, status), 'id': 300 + n})
    with tempfile.TemporaryDirectory() as tmp:
        files = {name: Path(tmp, f'{name}.json') for name in ('initiative', 'fields', 'items', 'prs',
                                                              'links', 'reviews')}
        files['initiative'].write_text(json.dumps(initiative))
        files['fields'].write_text(json.dumps(board_fields(*STATUSES)))
        files['items'].write_text(json.dumps(on_board))
        files['prs'].write_text(''.join(json.dumps(p) + '\n' for p in pulls))
        files['links'].write_text(json.dumps(list(held)))
        files['reviews'].write_text(json.dumps(saved(reviews)))
        epic_paths = []
        for n, (epic, _status) in enumerate(epics):
            path = Path(tmp, f'epic-{n}.json')
            path.write_text(json.dumps(epic))
            epic_paths.append(str(path))
        done = run('board.py', str(files['initiative']), '--epics', *epic_paths,
                   '--prs', str(files['prs']), '--links', str(files['links']),
                   '--agent-reviews', str(files['reviews']), '--board', 'users/o/projectsV2/9',
                   '--fields', str(files['fields']), '--items', str(files['items']),
                   '--out', str(Path(tmp, 'out')), '--assignee', 'me')
    if done.returncode != code:
        raise AssertionError(done.stderr or done.stdout)
    return done.stdout


def listing(*numbers: int) -> dict:
    """An initiative whose table lists the epics of these issue numbers, as E00, E01 and on."""
    return issue(1, '[I01] First: Initiative', body=initiative_body(
        *((f"[E{n:02d}]({url('issues', number)})", '') for n, number in enumerate(numbers))))


def ticked(body: str) -> str:
    return body.replace('- [ ] **AC1.**', '- [x] **AC1.**')


class EpicActivity(unittest.TestCase):
    """An open epic is In Progress while a session holds a row or a delivery pull request is open
    on it, until it passes the reviewed-handoff gate."""

    def test_a_reservation_alone_puts_the_epic_in_progress(self):
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body((f'[W01]({RECORD})', 'Go', '')))
        out = placed(listing(2), [(epic, 'Backlog')])
        self.assertIn('set #2 [I01:E00] First: Epic: Backlog → In Progress', out)
        self.assertIn('set #1 [I01] First: Initiative: Backlog → In Progress', out)

    def test_an_open_delivery_pull_request_alone_puts_the_epic_in_progress(self):
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body(('W01', 'Go', '')))
        task = pr(9, '[I01:E00] Go', base='i01/e00/workspace', head='i01/e00/w01-go')
        out = placed(listing(2), [(epic, 'Ready')], [task])
        self.assertIn('set #2 [I01:E00] First: Epic: Ready → In Progress', out)

    def test_an_integration_draft_alone_is_not_work_under_way(self):
        epic = issue(2, '[I01:E00] First: Epic',
                     body=epic_body((f"[W01]({url('pull', 9)})", 'Go', ''), ('W02', 'More', '')))
        merged = pr(9, '[I01:E00] Go', merged='2026-01-01T00:00:00Z')
        draft = pr(10, '[I01:E00] Integration', base='workspace', head='i01/e00/workspace', draft=True)
        out = placed(listing(2), [(epic, 'In Progress')], [merged, draft], held=(links(10, 2),))
        self.assertIn('set #2 [I01:E00] First: Epic: In Progress → Backlog', out)
        self.assertNotIn('[I01] First: Initiative: Backlog →', out)

    def test_an_inactive_epic_keeps_ready_or_backlog_and_joins_the_board_at_backlog(self):
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body(('W01', 'Go', '')))
        for held in ('Ready', 'Backlog'):
            self.assertNotIn('[I01:E00] First: Epic:', placed(listing(2), [(epic, held)]))
        self.assertIn('add #2 [I01:E00] First: Epic (Backlog)', placed(listing(2), [(epic, None)]))

    def test_a_completed_epic_is_done(self):
        epic = issue(2, '[I01:E00] First: Epic', 'closed', body=epic_body((f'[W01]({RECORD})', 'Go', '')))
        out = placed(listing(2), [(epic, 'In Progress')])
        self.assertIn('set #2 [I01:E00] First: Epic: In Progress → Done', out)

    def test_an_active_epic_passing_the_handoff_gate_is_in_review(self):
        epic = issue(2, '[I01:E00] First: Epic',
                     body=ticked(epic_body((f'[W01]({RECORD})', 'Go', ''))))
        pull, record = reviewed_pr('01:E00')
        out = placed(listing(2), [(epic, 'In Progress')], [pull], 'In Progress', reviews=(record,),
                     held=(links(10, 2),))
        self.assertIn('set #2 [I01:E00] First: Epic: In Progress → In Review', out)

    def test_stale_review_holds_an_active_completed_epic_in_progress(self):
        epic = issue(2, '[I01:E00] First: Epic',
                     body=ticked(epic_body((f'[W01]({RECORD})', 'Go', ''))))
        pull, record = reviewed_pr('01:E00')
        pull['head']['sha'] = 'c' * 40
        out = placed(listing(2), [(epic, 'In Review')], [pull], 'In Progress', reviews=(record,), code=1)
        self.assertIn('set #2 [I01:E00] First: Epic: In Review → In Progress', out)
        self.assertIn('stale agent review', out)


class EpicReviews(unittest.TestCase):
    """Each open epic whose review pull request does not link its issue, and each base of one that holds merged
    work no review pull request carries, is unresolved, and the run exits 1."""

    LANDED = {'merged': '2026-01-01T00:00:00Z'}

    def epic(self, state='open', closed_as='completed'):
        epic = issue(2, '[I01:E00] First: Epic', state, body=epic_body(('W01', 'Go', '')))
        return epic if state == 'open' else {**epic, 'state_reason': closed_as}

    def task(self, number=9, branch='main', repo='o/r', **state):
        return pr(number, '[I01:E00] Go', base=f'i01/e00/{branch}', head='i01/e00/w01-go', repo=repo,
                  **(state or self.LANDED))

    def review(self, number=10, branch='main', repo='o/r', **state):
        return pr(number, '[I01:E00] First', base=branch, head=f'i01/e00/{branch}', repo=repo, **state)

    def gaps(self, pulls, held=(), epic=None, code=1, others=(), initiative=None, further=()):
        """The gaps named for E00, #2, and each further open epic of the initiative, by its Epic cells."""
        out = placed(initiative or listing(2, *(e['number'] for e in further)),
                     [(e, 'Ready') for e in (epic or self.epic(), *further)], pulls, held=held, code=code,
                     others=others)
        return [line.removeprefix('  unresolved: ') for line in out.splitlines() if line.startswith('  unresolved: ')]

    def test_a_review_that_does_not_link_its_epic_is_named(self):
        for state in ({}, {'draft': True}, self.LANDED):
            for held in ((), (links(10, 3),), (links(10, 2, issue_repo='o/other'),)):
                with self.subTest(state=state, held=held):
                    self.assertEqual(self.gaps([self.task(), self.review(**state)], held),
                                     ['#2: review pull request #10 does not link it'])

    def test_a_review_linking_its_epic_is_not_named(self):
        for state in ({}, {'draft': True}, self.LANDED):
            with self.subTest(state=state):
                self.assertEqual(self.gaps([self.task(), self.review(**state)], (links(10, 2),), code=0), [])

    def test_a_base_with_merged_work_and_no_review_is_named(self):
        self.assertEqual(self.gaps([self.task()]),
                         ['#2: i01/e00/main holds merged work and has no review pull request'])

    def test_a_review_closed_without_merging_is_none(self):
        self.assertEqual(self.gaps([self.task(), self.review(state='closed')]),
                         ['#2: i01/e00/main holds merged work and has no review pull request'])

    def test_a_base_no_work_has_merged_into_is_not_named(self):
        for pulls in ([], [self.task(state='open')], [self.task(state='closed')],
                      [pr(9, '[I01:E00] Go', base='main', head='i01/e00/w01-go', **self.LANDED)],
                      [pr(9, '[I01:E00] Go', base='i01/e00/w01-go', head='i01/e00/w01-part', **self.LANDED)]):
            with self.subTest(pulls=pulls):
                self.assertEqual(self.gaps(pulls, code=0), [])

    def test_each_long_lived_branch_has_its_own_review(self):
        pulls = [self.task(), self.task(11, 'workflows'), self.review()]
        self.assertEqual(self.gaps(pulls, (links(10, 2),)),
                         ['#2: i01/e00/workflows holds merged work and has no review pull request'])
        self.assertEqual(self.gaps([*pulls, self.review(12, 'workflows')], (links(10, 2),)),
                         ['#2: review pull request #12 does not link it'])

    def test_a_pull_request_in_another_repository_the_initiative_changes_is_read_there(self):
        other = 'o/Other'

        def gaps(pulls, held=(), code=1):
            """Those of an initiative whose E01 lives in the other repository."""
            elsewhere = issue(7, '[I01:E01] Elsewhere: Epic', body=epic_body(('W01', 'Go', '')), repo=other)
            both = issue(1, '[I01] First: Initiative', body=initiative_body(
                (f"[E00]({url('issues', 2)})", ''), (f"[E01]({url('issues', 7, other)})", '')))
            return self.gaps(pulls, held, code=code, initiative=both, further=(elsewhere,))
        self.assertEqual(gaps([self.task(repo=other), self.review()], (links(10, 2),)),
                         ['#2: o/Other:i01/e00/main holds merged work and has no review pull request'])
        pulls = [self.task(repo=other), self.review(repo=other)]
        self.assertEqual(gaps(pulls), ['#2: review pull request o/Other#10 does not link it'])
        self.assertEqual(gaps(pulls, (links(10, 2, repo=other, issue_repo='o/r'),), code=0), [])

    def test_a_repository_the_initiative_does_not_change_keeps_its_own_pull_requests(self):
        """Its pull requests are another initiative's of the same number, whether its epic is on this board or not."""
        other = 'o/other'
        own = issue(7, '[I01:E00] Elsewhere: Epic', repo=other)
        for others in ((), ((own, 'Ready'),)):
            with self.subTest(others=others):
                self.assertEqual(self.gaps([self.task(repo=other), self.review(repo=other)], code=0,
                                           others=others), [])

    def test_each_open_epic_is_read_whatever_branch_its_review_targets(self):
        second = issue(3, '[I01:E01] Second: Epic', body=epic_body(('W01', 'Go', '')))
        pulls = [self.task(), self.review(), pr(11, '[I01:E01] Second', base='i01/main', head='i01/e01/main'),
                 pr(12, '[I01:E01] Go', base='i01/e01/workflows', head='i01/e01/w01-go', **self.LANDED)]
        self.assertEqual(self.gaps(pulls, (links(10, 2),), further=(second,)),
                         ['#3: review pull request #11 does not link it',
                          '#3: i01/e01/workflows holds merged work and has no review pull request'])

    def test_another_epic_s_pull_requests_are_not_this_one_s(self):
        pulls = [pr(9, '[I01:E01] Go', base='i01/e01/main', head='i01/e01/w01-go', **self.LANDED),
                 pr(10, '[I02:E00] First', base='main', head='i02/e00/main')]
        self.assertEqual(self.gaps(pulls, code=0), [])

    def test_a_closed_epic_is_not_named(self):
        for closed_as in ('completed', 'not_planned'):
            with self.subTest(closed_as=closed_as):
                epic = self.epic('closed', closed_as)
                self.assertEqual(self.gaps([self.task()], epic=epic, code=0), [])
                self.assertEqual(self.gaps([self.task(), self.review()], epic=epic, code=0), [])

    def test_the_status_of_the_epic_is_as_it_is_with_its_review_linked(self):
        for held, code in ((), 1), ((links(10, 2),), 0):
            out = placed(listing(2), [(self.epic(), 'In Progress')], [self.task(), self.review()], held=held, code=code)
            with self.subTest(held=held):
                self.assertIn('set #2 [I01:E00] First: Epic: In Progress → Backlog', out)


class InitiativeMembership(unittest.TestCase):
    """An initiative is raised to In Progress only by the epics its table lists."""

    def test_an_epic_that_has_left_the_table_does_not_raise_the_initiative(self):
        listed = issue(2, '[I01:E00] First: Epic', body=epic_body(('W01', 'Go', '')))
        left = issue(5, '[I01:E01] Moved: Epic', body=epic_body((f'[W01]({RECORD})', 'Go', '')))
        open_pr = pr(9, '[I01:E01] Go')
        for initiative_status in ('Backlog', 'Ready'):
            out = placed(listing(2), [(listed, 'Backlog'), (left, 'In Progress')], [open_pr],
                         initiative_status)
            self.assertNotIn('[I01] First: Initiative:', out)
            self.assertNotIn('#5', out)

    def test_the_same_epic_listed_raises_the_initiative(self):
        listed = issue(2, '[I01:E00] First: Epic', body=epic_body(('W01', 'Go', '')))
        member = issue(5, '[I01:E01] Moved: Epic', body=epic_body((f'[W01]({RECORD})', 'Go', '')))
        out = placed(listing(2, 5), [(listed, 'Backlog'), (member, 'In Progress')], [pr(9, '[I01:E01] Go')])
        self.assertIn('set #1 [I01] First: Initiative: Backlog → In Progress', out)

    def test_completed_work_alone_starts_no_initiative(self):
        done = issue(2, '[I01:E00] First: Epic', 'closed', body=epic_body(('W01', 'Go', '')))
        self.assertIn('add #1 [I01] First: Initiative (Backlog)', placed(listing(2), [(done, 'Done')], [], None))

    def test_an_initiative_with_no_active_epic_keeps_its_status(self):
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body(('W01', 'Go', '')))
        for held in ('Backlog', 'Ready', 'In Progress'):
            self.assertNotIn('[I01] First: Initiative:', placed(listing(2), [(epic, 'Ready')], [], held))


class ClosedRemoval(unittest.TestCase):
    """Every board item closed other than as completed leaves the board, cited or not."""

    def closed(self, number: int, reason: str) -> dict:
        dropped = issue(number, f'[I01:E0{number}] Dropped: Epic', 'closed')
        dropped['state_reason'] = reason
        return dropped

    def test_a_cited_item_closed_as_not_planned_is_removed(self):
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body(('W01', 'Go', '')))
        initiative = listing(2)
        initiative['body'] += f"\nSuperseded: {url('issues', 5)}\n"
        out = placed(initiative, [(epic, 'Ready')], others=((self.closed(5, 'not_planned'), 'Done'),))
        self.assertIn('remove #5 [I01:E05] Dropped: Epic (closed, not completed)', out)

    def test_an_uncited_item_closed_as_not_planned_is_removed(self):
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body(('W01', 'Go', '')))
        out = placed(listing(2), [(epic, 'Ready')], others=((self.closed(5, 'not_planned'), 'Done'),))
        self.assertIn('remove #5 [I01:E05] Dropped: Epic (closed, not completed)', out)

    def test_an_uncited_item_closed_as_completed_keeps_its_place(self):
        epic = issue(2, '[I01:E00] First: Epic', body=epic_body(('W01', 'Go', '')))
        out = placed(listing(2), [(epic, 'Ready')], others=((self.closed(5, 'completed'), 'Done'),))
        self.assertNotIn('#5', out)


if __name__ == '__main__':
    unittest.main()
