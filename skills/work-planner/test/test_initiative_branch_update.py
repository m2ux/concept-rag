"""An initiative branch takes its long-lived branch through one operation, applied where the branch is reviewed.

Update Initiative Branch stands one level above Update Epic Base: a merge in
the branch's own worktree, pushed, which a conflict stops. Each update brings
a checkout it reuses to the fetched branch first, since the remote moves
between runs. Epic Integration applies the update before it updates an epic
base and Sync before an initiative review opens, and each routes any failure
it provides. The commands the two updates share have one specification each.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'scripts'))
import check_skill_files as checker

BRANCHES = ROOT / 'artifacts' / 'delivery-branches.md'
UPDATE_INITIATIVE = '(../artifacts/delivery-branches.md#update-initiative-branch)'
UPDATE_EPIC = '(../artifacts/delivery-branches.md#update-epic-base)'
FAILURE = '[Failure](../artifacts/delivery-branches.md#failure)'
STEP = re.compile(r'^#### \d+\. (.+)$', re.MULTILINE)


def section(path, title):
    """One heading's text in a skill file, to the next heading of its level or higher."""
    lines, _, headings = checker.scan(path)
    found = [(start, level) for start, level, name in headings if name == title]
    if len(found) != 1:
        raise ValueError(f'expected one heading {title!r} in {path.name}: {found}')
    start, level = found[0]
    return '\n'.join(lines[start:checker.heading_end(headings, start, level, len(lines))])


class UpdateInitiativeBranch(unittest.TestCase):
    def setUp(self):
        self.update = section(BRANCHES, 'Update Initiative Branch')

    def test_its_steps_fetch_merge_and_push(self):
        self.assertEqual(STEP.findall(self.update),
                         ['Resolve Initiative Branch', 'Fetch Current Initiative Branch',
                          'Prepare Initiative Branch Checkout', 'Fetch Long-Lived Branch',
                          'Merge Long-Lived Branch', 'Publish Updated Initiative Branch'])

    def test_each_command_runs_in_the_checkout_it_names(self):
        for title, call in (
                ('2. Fetch Current Initiative Branch',
                 '[Fetch Remote Branch](#fetch-remote-branch) in the [Project Checkout](#project-checkout) '
                 'with that initiative branch'),
                ('4. Fetch Long-Lived Branch',
                 '[Fetch Remote Branch](#fetch-remote-branch) in the initiative branch checkout with its '
                 'long-lived branch'),
                ('5. Merge Long-Lived Branch',
                 '[Merge Remote Branch](#merge-remote-branch) in the initiative branch checkout with the '
                 'long-lived branch name'),
                ('6. Publish Updated Initiative Branch',
                 '[Push Checked-Out Branch](#push-checked-out-branch) in the initiative branch checkout')):
            with self.subTest(step=title):
                self.assertIn(call, section(BRANCHES, title))

    def test_a_conflict_stops_it_before_the_push(self):
        self.assertIn('A conflict stops the update and is reported.',
                      section(BRANCHES, '5. Merge Long-Lived Branch'))
        self.assertIn('- After a successful merge:\n  - [Push Checked-Out Branch]',
                      section(BRANCHES, '6. Publish Updated Initiative Branch'))

    def test_its_worktree_is_a_named_checkout_the_field_places(self):
        field = section(BRANCHES, 'Initiative Branches')
        self.assertIn('it takes its long-lived branch by a merge', field)
        self.assertIn('named by the branch under the [worktree directory](#worktree-directory)', field)
        self.assertNotIn('no worktree of its own', BRANCHES.read_text())
        self.assertIn('  - `initiative branch`  An [initiative branch]'
                      "(artifacts/delivery-branches.md#initiative-branches)'s worktree.",
                      (ROOT / 'conventions.md').read_text())
        self.assertIn('callers name the project, initiative branch, epic base, unit or review checkout',
                      section(BRANCHES, 'Checkout'))


class ReusedCheckouts(unittest.TestCase):
    """A checkout kept from an earlier run stands behind its remote, so each update merges the fetched
    branch into its checkout before it merges anything else, whether or not it added the worktree."""

    def test_each_update_brings_a_reused_checkout_to_the_fetched_branch(self):
        for title, checkout, branch in (
                ('3. Prepare Initiative Branch Checkout', 'initiative branch', 'that initiative branch'),
                ('3. Prepare Epic Base Checkout', 'epic base', 'that epic base')):
            step = section(BRANCHES, title)
            with self.subTest(step=title):
                added = (f'- For an absent {checkout} checkout, [Add Branch Worktree](#add-branch-worktree) '
                         'in the project checkout')
                merged = ('- [Merge Remote Branch](#merge-remote-branch) in the '
                          f'{checkout} checkout with {branch}, which brings a checkout kept from an earlier run')
                self.assertLess(step.index(added), step.index(merged))
                self.assertNotIn('existing one', step)


class SharedBranchCommands(unittest.TestCase):
    """The worktree and the push the two updates share are one specification each."""

    def test_each_update_links_the_shared_specifications(self):
        for title in ('Update Initiative Branch', 'Update Epic Base'):
            body = section(BRANCHES, title)
            with self.subTest(operation=title):
                self.assertIn('(#add-branch-worktree)', body)
                self.assertIn('(#push-checked-out-branch)', body)
                self.assertNotIn('git ', body)

    def test_each_command_is_written_once(self):
        lines = BRANCHES.read_text().splitlines()
        self.assertEqual(lines.count('`git push`'), 1)
        self.assertEqual(sum(line.startswith("`git worktree add '[<worktree-path>](#worktree-path)' '[<")
                             for line in lines), 1)
        self.assertIn('`git push`', section(BRANCHES, 'Push Checked-Out Branch'))

    def test_the_worktree_specification_cites_each_kinds_placement(self):
        spec = section(BRANCHES, 'Add Branch Worktree')
        self.assertIn("'[<branch>](#worktree-branch)'`", spec)
        self.assertIn('supply it as [Epic Bases](#epic-bases) or [Initiative Branches](#initiative-branches) '
                      'anchors it', spec)


class AppliedWhereTheBranchIsReviewed(unittest.TestCase):
    def test_epic_integration_updates_it_before_the_epic_base(self):
        refresh = section(ROOT / 'protocols' / 'epic-integration.md', '2. Refresh and Validate')
        self.assertIn("- Where the epic base's [merge target](../artifacts/delivery-branches.md#merge-target) is an "
                      '[initiative branch](../artifacts/delivery-branches.md#initiative-branches), '
                      '[Update Initiative Branch]' + UPDATE_INITIATIVE, refresh)
        self.assertLess(refresh.index(UPDATE_INITIATIVE), refresh.index(UPDATE_EPIC))
        self.assertIn(f'A {FAILURE} it provides, a conflict included, is a failed preparation.', refresh)

    def test_sync_updates_each_unmerged_branch_before_its_review(self):
        opening = section(ROOT / 'modes' / 'sync-mode.md', 'Open the Initiative Review').splitlines()
        loop = next(index for index, line in enumerate(opening)
                    if line.startswith('- For each [initiative branch]') and line.endswith('it reports unmerged:'))
        items = [line for line in opening[loop + 1:] if line.startswith('  - ')]
        self.assertTrue(items[0].startswith('  - [Update Initiative Branch]' + UPDATE_INITIATIVE))
        self.assertTrue(items[1].startswith(f'  - On a {FAILURE} it provides, a conflict included, report it to '
                                            'the user as a blocker and continue with the next branch.'))
        self.assertIn('neither opened nor handed off until the failure is resolved', items[1])
        self.assertTrue(items[2].startswith('  - [Review Pull Request](../protocols/review-pull-request.md)'))


if __name__ == '__main__':
    unittest.main()
