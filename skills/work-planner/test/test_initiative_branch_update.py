"""An initiative branch takes its long-lived branch through one operation, applied where the branch is reviewed, and
each branch update aborts a conflicted merge and confirms a kept checkout clean.

Update Initiative Branch stands one level above Update Epic Base: a merge in
the branch's own worktree, pushed, which a conflict stops. Each update brings
a checkout it reuses to the fetched branch first, since the remote moves
between runs. Epic Integration applies the update before it updates an epic
base and Sync before an initiative review opens, and each routes any failure
it provides. The commands the two updates share have one specification each.
"""
import os
import re
import subprocess
import sys
import tempfile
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


class CarriedBases(unittest.TestCase):
    """An epic base takes its merge target and then each unmerged prerequisite base, before its one push."""

    def test_the_update_merges_each_carried_base_before_it_publishes(self):
        self.assertEqual(STEP.findall(section(BRANCHES, 'Update Epic Base'))[-3:],
                         ['Merge Current Target', 'Merge Carried Bases', 'Publish Updated Epic Base'])
        step = section(BRANCHES, '6. Merge Carried Bases')
        self.assertIn('A conflict stops the update before the push, leaves the pull request open and is reported.',
                      step)
        self.assertLess(step.index('[Merge Remote Branch]'), step.index('[Abort Merge]'))

    def test_a_prepared_base_is_updated_with_the_bases_it_carries(self):
        prepare = section(BRANCHES, '5. Create Missing Epic Bases')
        self.assertLess(prepare.index('(#publish-missing-branch)'), prepare.index(
            '- For each base, created here or kept, that has [Carried Bases](#carried-bases), lacks one of its '
            '[Prerequisite Heads](#prerequisite-heads), or lacks an [output](#producer-outputs) its merge target '
            'holds and an undelivered row of its epic names, '
            '[Update Epic Base](#update-epic-base)'))
        self.assertIn('no task starts on it', prepare)

    def test_the_documented_commands_leave_the_base_holding_every_prerequisite_head(self):
        """E02 needs E00 and E01, both unmerged: the published base, updated by the documented commands, holds
        each of their heads and the merge target's, and a later change to one reaches it by the same route."""
        def git(*args, cwd):
            done = subprocess.run(GIT + args, cwd=cwd, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            return done.stdout.strip()

        def documented(title, cwd, *values):
            """Run one shared specification, its argument links filled in order."""
            line = command(title)
            for value in values:
                line = re.sub(r'\[<[^>]+>\]\(#[^)]+\)', value, line, count=1)
            self.assertNotIn('](#', line)
            done = subprocess.run(line, cwd=cwd, shell=True, capture_output=True, text=True, env={
                **os.environ, 'GIT_AUTHOR_NAME': 'T', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 'T',
                'GIT_COMMITTER_EMAIL': 't@t'})
            self.assertEqual(done.returncode, 0, done.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            origin, work, base = Path(tmp, 'origin'), Path(tmp, 'work'), Path(tmp, 'base')
            origin.mkdir()
            git('init', '--bare', cwd=origin)
            git('clone', str(origin), str(work), cwd=tmp)
            git('commit', '--allow-empty', '-m', 'start', cwd=work)
            git('push', 'origin', 'HEAD:refs/heads/main', cwd=work)

            def change(branch, name):
                """One commit adding name, pushed to branch."""
                (work / name).write_text(name)
                git('add', name, cwd=work)
                git('commit', '-m', name, cwd=work)
                git('push', 'origin', f'HEAD:refs/heads/{branch}', cwd=work)
                return git('rev-parse', 'HEAD', cwd=work)

            def update():
                for branch in ('main', 'i07/e00/main', 'i07/e01/main'):
                    documented('Fetch Remote Branch', base, branch)
                    documented('Merge Remote Branch', base, branch)
                documented('Push Checked-Out Branch', base)

            def holds(commit):
                git('fetch', 'origin', cwd=work)
                git('merge-base', '--is-ancestor', commit, 'origin/i07/e02/main', cwd=work)

            git('checkout', '--detach', cwd=work)
            heads = [change('i07/e00/main', 'one')]
            git('checkout', '--detach', 'origin/main', cwd=work)
            heads.append(change('i07/e01/main', 'two'))
            documented('Fetch Remote Branch', work, 'main')
            git('push', 'origin', 'origin/main:refs/heads/i07/e02/main', cwd=work)
            git('clone', '--branch', 'i07/e02/main', str(origin), str(base), cwd=tmp)
            update()
            for head in heads:
                holds(head)
            git('checkout', '--detach', heads[0], cwd=work)
            requested = change('i07/e00/main', 'three')
            update()
            holds(requested)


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


UPDATES = (('Update Initiative Branch', '3. Prepare Initiative Branch Checkout', '5. Merge Long-Lived Branch',
            'initiative branch'),
           ('Update Epic Base', '3. Prepare Epic Base Checkout', '5. Merge Current Target', 'epic base'),
           ('Update Task Branch', None, '3. Merge Current Task Base', 'unit'))
GIT = ('git', '-c', 'user.email=t@t', '-c', 'user.name=T', '-c', 'init.defaultBranch=main')
CLEAN = re.compile(r"^- A \[Clean Checkout\]\(#clean-checkout\) opens with `([^`]+)` and the checkout's own branch, "
                   r'reads `([^`]+)` and names no merge or other operation in progress\.$', re.MULTILINE)
MERGING = re.compile(r'^- A merge in progress reads `([^`]+)` or `([^`]+)`, whatever its tree holds\.$', re.MULTILINE)


def command(title):
    """The one command a shared specification of Delivery Branches runs."""
    found = re.findall(r'^`(.+)`$', section(BRANCHES, title), re.MULTILINE)
    if len(found) != 1:
        raise ValueError(f'expected one command in {title!r}: {found}')
    return found[0]


class UsableCheckouts(unittest.TestCase):
    """Each branch update leaves its checkout at the head it held when a merge conflicts, and one keeping a
    checkout between runs confirms it clean, with no merge in progress, before it merges."""

    def test_each_update_aborts_a_conflicted_merge(self):
        for operation, _, merge, checkout in UPDATES:
            step = section(BRANCHES, merge)
            with self.subTest(operation=operation):
                merge = f'- [Merge Remote Branch](#merge-remote-branch) in the {checkout} checkout with '
                abort = f'- On a conflict, [Abort Merge](#abort-merge) in the {checkout} checkout, which leaves '
                self.assertLess(step.index(merge), step.index(abort))
                left = step[step.index(abort):].splitlines()[0]
                self.assertIn(' at the head it held before the merge, with ', left)
                self.assertRegex(left, r' A conflict stops the update(?:, leaves the pull request open)? and is '
                                       r'reported\.$')

    def test_a_task_branch_conflict_is_aborted_and_reported_and_nothing_more(self):
        step = section(BRANCHES, '3. Merge Current Task Base')
        self.assertTrue(step.rstrip().endswith(
            '- On a conflict, [Abort Merge](#abort-merge) in the unit checkout, which leaves the task branch at the '
            'head it held before the merge, with the work it held. A conflict stops the update, leaves the pull '
            'request open and is reported.'))
        self.assertNotIn('resolve', step)

    def test_each_kept_checkout_is_confirmed_clean_before_any_merge(self):
        for operation, prepare, _, checkout in UPDATES:
            body = section(BRANCHES, operation)
            with self.subTest(operation=operation):
                if prepare is None:
                    self.assertNotIn('(#check-clean-checkout)', body)
                    continue
                step = section(BRANCHES, prepare)
                check = (f'- [Check Clean Checkout](#check-clean-checkout) in the {checkout} checkout, whose own '
                         f'branch is that {checkout}. For any status but a [Clean Checkout](#clean-checkout), '
                         'leave the checkout as it stands and stop, providing a [Failure](#failure) that names '
                         'the change, branch state or operation in progress found, which the user clears.')
                self.assertLess(step.index(check), step.index('- [Merge Remote Branch](#merge-remote-branch)'))
                self.assertLess(body.index(check), body.index('[Merge Remote Branch](#merge-remote-branch)'))
                self.assertIn('stop on failure, after [Abort Merge](#abort-merge) there for a conflict.', step)

    def test_each_caller_routes_a_failed_update(self):
        merge = section(ROOT / 'protocols' / 'task-pull-request-merge.md', '2. Merge Verified Task Pull').splitlines()
        update = next(index for index, line in enumerate(merge) if UPDATE_EPIC in line)
        self.assertEqual(merge[update + 1], f'- On a {FAILURE} it provides, a conflict or a checkout that is not '
                                            'clean included, provide it to the caller and stop, leaving the pull '
                                            'request open.')

    def test_each_shared_specification_is_one_command_written_once(self):
        lines = BRANCHES.read_text().splitlines()
        for title in ('Abort Merge', 'Check Clean Checkout'):
            with self.subTest(specification=title):
                line = command(title)
                self.assertEqual(lines.count(f'`{line}`'), 1)
                self.assertNotRegex(line, r'&&|\|\||;|\|')
                self.assertIn('Run in the [Checkout](#checkout).', section(BRANCHES, title))
        self.assertIn('provide [Checkout Status](#checkout-status) to the requester',
                      section(BRANCHES, 'Check Clean Checkout'))
        self.assertIn('a merge or other operation in progress where the status names one', section(BRANCHES, 'Checkout Status'))
        self.assertEqual(command('Check Clean Checkout'),
                         'LC_ALL=C git -c status.short=false status --untracked-files=all')
        clean = section(BRANCHES, 'Clean Checkout')
        self.assertIn('A checkout on its own branch whose [Checkout Status](#checkout-status) holds no tracked or '
                      'untracked change and no merge or other operation in progress.', clean)
        self.assertIn('A detached head, another branch and a stopped rebase are each not clean.', clean)

    def test_the_commands_do_what_their_specifications_state(self):
        """The facts the updates rest on: the status reads clean on a clean checkout of its own branch alone,
        whatever the user's status format, names a merge in progress whatever the tree holds, fails outside a
        repository, and an aborted merge returns the checkout to the head it held with a clean tree."""
        check, abort = command('Check Clean Checkout'), command('Abort Merge')
        spec = section(BRANCHES, 'Check Clean Checkout')
        opens, reads_clean = CLEAN.search(spec).groups()
        merging = MERGING.search(spec).groups()

        def git(*args, cwd):
            return subprocess.run(GIT + args, cwd=cwd, capture_output=True, text=True)

        def shell(line, cwd):
            return subprocess.run(line, cwd=cwd, shell=True, capture_output=True, text=True,
                                  env={**os.environ, 'GIT_CONFIG_GLOBAL': str(short),
                                       'GIT_CEILING_DIRECTORIES': str(Path(cwd).parent)})

        def clean(cwd, branch='main'):
            status = shell(check, cwd)
            self.assertEqual(status.returncode, 0)
            return (status.stdout.startswith(f'{opens} {branch}\n') and reads_clean in status.stdout
                    and not any(text in status.stdout for text in merging)
                    and 'in progress' not in status.stdout and 'You are currently' not in status.stdout)

        def merge_named(cwd):
            return [text for text in merging if text in shell(check, cwd).stdout]

        with tempfile.TemporaryDirectory() as tmp:
            # A user whose status prints the short form, which says nothing for a clean tree.
            short = Path(tmp) / 'gitconfig'
            short.write_text('[status]\n\tshort = true\n')
            outside = Path(tmp) / 'outside'
            outside.mkdir()
            self.assertNotEqual(shell(check, outside).returncode, 0)

            root = Path(tmp) / 'project'
            root.mkdir()
            self.assertEqual(git('init', cwd=root).returncode, 0)
            (root / 'f').write_text('base\n')
            git('add', 'f', cwd=root)
            self.assertEqual(git('commit', '-m', 'first', cwd=root).returncode, 0)
            git('checkout', '-b', 'other', cwd=root)
            (root / 'f').write_text('theirs\n')
            self.assertEqual(git('commit', '-am', 'theirs', cwd=root).returncode, 0)
            git('checkout', 'main', cwd=root)
            (root / 'f').write_text('ours\n')
            self.assertEqual(git('commit', '-am', 'ours', cwd=root).returncode, 0)
            head = git('rev-parse', 'HEAD', cwd=root).stdout

            self.assertTrue(clean(root))
            self.assertEqual(shell('git status', root).stdout, '')

            # Another branch, a detached head and a stopped rebase each read the clean sentence or none.
            git('checkout', 'other', cwd=root)
            self.assertFalse(clean(root))
            self.assertTrue(clean(root, 'other'))
            git('checkout', '--detach', 'main', cwd=root)
            self.assertIn(reads_clean, shell(check, root).stdout)
            self.assertFalse(clean(root))
            git('checkout', 'other', cwd=root)
            self.assertNotEqual(git('rebase', 'main', cwd=root).returncode, 0)
            self.assertFalse(clean(root, 'other'))
            git('add', 'f', cwd=root)
            self.assertFalse(clean(root, 'other'))
            self.assertEqual(git('rebase', '--abort', cwd=root).returncode, 0)
            git('checkout', 'main', cwd=root)
            self.assertTrue(clean(root))
            (root / 'stray').write_text('x')
            self.assertFalse(clean(root))
            self.assertIn('stray', shell(check, root).stdout)
            (root / 'stray').unlink()
            (root / 'f').write_text('edited\n')
            self.assertFalse(clean(root))
            git('checkout', 'f', cwd=root)

            self.assertNotEqual(git('merge', '--no-edit', 'other', cwd=root).returncode, 0)
            self.assertFalse(clean(root))
            self.assertEqual(merge_named(root), [merging[0]])
            (root / 'f').write_text('resolved\n')
            git('add', 'f', cwd=root)
            self.assertFalse(clean(root))
            self.assertEqual(merge_named(root), [merging[1]])
            git('reset', '--hard', 'HEAD', cwd=root)
            self.assertTrue(clean(root))

            self.assertNotEqual(git('merge', '--no-edit', 'other', cwd=root).returncode, 0)
            self.assertEqual(shell(abort, root).returncode, 0)
            self.assertEqual(git('rev-parse', 'HEAD', cwd=root).stdout, head)
            self.assertTrue(clean(root))

            # A merge whose result equals the tree it started from holds no change, and is still a merge.
            git('checkout', '-b', 'same', 'main~1', cwd=root)
            (root / 'g').write_text('g\n')
            git('add', 'g', cwd=root)
            self.assertEqual(git('commit', '-m', 'g', cwd=root).returncode, 0)
            git('checkout', 'main', cwd=root)
            self.assertEqual(git('merge', '--no-commit', '--no-ff', '-s', 'ours', 'same', cwd=root).returncode, 0)
            self.assertEqual(git('status', '--porcelain', cwd=root).stdout, '')
            self.assertFalse(clean(root))
            self.assertEqual(merge_named(root), [merging[1]])


if __name__ == '__main__':
    unittest.main()
