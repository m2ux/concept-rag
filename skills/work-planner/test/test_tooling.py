"""tooling reads the auto-close declaration a project's tooling branch holds: confirmed disabled, unconfirmed where nothing is declared, and a fault naming the file for anything else."""
import sys
import tempfile
import unittest
from pathlib import Path

from fixtures import commit_branches, git, repository, run, tooling

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'scripts'))
import check_skill_files as checker  # noqa: E402


class AutoClose(unittest.TestCase):
    """Each declaration is read at the tooling branch's remote head, whatever the checkout's files hold."""

    def setUp(self):
        self.checkout = Path(self.enterContext(tempfile.TemporaryDirectory()))
        repository(self.checkout, 'main')
        self.declaration = self.checkout / 'config' / 'auto-close'

    def declare(self, content: bytes) -> str:
        self.declaration.write_bytes(content)
        git(self.checkout, 'add', 'config')
        git(self.checkout, 'commit', '-m', 'declare auto-close')
        commit = git(self.checkout, 'rev-parse', 'HEAD')
        tooling(self.checkout, commit)
        return commit

    def read(self):
        return run('tooling.py', 'auto-close', '--project', str(self.checkout))

    def test_a_declared_disabled_setting_is_confirmed(self):
        for content in (b'disabled\n', b'disabled'):
            with self.subTest(content=content):
                commit = self.declare(content)
                done = self.read()
                self.assertEqual((done.returncode, done.stdout), (0, 'disabled\n'), done.stderr)
                self.assertIn(f'source: config/auto-close at {commit} in ', done.stderr)

    def test_an_absent_declaration_is_unconfirmed(self):
        done = self.read()
        self.assertEqual((done.returncode, done.stdout), (1, ''))
        self.assertRegex(done.stderr, r'^unconfirmed: config/auto-close at [0-9a-f]{40} in \S+ is absent')
        self.assertNotIn('fault:', done.stderr)

    def test_a_repository_without_the_tooling_branch_is_unconfirmed(self):
        git(self.checkout, 'update-ref', '-d', 'refs/remotes/origin/workspace')
        done = self.read()
        self.assertEqual((done.returncode, done.stdout), (1, ''))
        self.assertIn('unconfirmed: config/auto-close at origin/workspace in ', done.stderr)

    def test_any_other_content_is_a_fault_naming_the_file(self):
        for content in (b'enabled\n', b'', b'\n', b'Disabled\n', b'disabled\nenabled\n', b'disabled # asked\n', b'\xff\xfe'):
            with self.subTest(content=content):
                commit = self.declare(content)
                done = self.read()
                self.assertEqual((done.returncode, done.stdout), (1, ''))
                self.assertIn(f'fault: config/auto-close at {commit} in ', done.stderr)
                self.assertNotIn('unconfirmed:', done.stderr)

    def test_a_folder_in_its_place_is_a_fault(self):
        self.declaration.mkdir()
        (self.declaration / 'value').write_text('disabled\n')
        git(self.checkout, 'add', 'config')
        git(self.checkout, 'commit', '-m', 'a folder')
        tooling(self.checkout, git(self.checkout, 'rev-parse', 'HEAD'))
        self.assertIn('fault: config/auto-close at ', self.read().stderr)

    def test_a_working_file_or_another_branch_declares_nothing(self):
        self.declaration.write_text('disabled\n')
        self.assertIn('unconfirmed:', self.read().stderr)
        git(self.checkout, 'add', 'config')
        commit_branches(self.checkout, 'main')
        self.assertIn('unconfirmed:', self.read().stderr)


class ConfirmedOnce(unittest.TestCase):
    """The confirmation reads the declaration first, asks only where none is made, and keeps the answer there."""

    def setUp(self):
        path = ROOT / 'artifacts' / 'issue.md'
        lines, _, headings = checker.scan(path)
        start = next(i for i, level, name in headings if level == 3 and name == 'Confirm Repository Auto-Close')
        self.operation = '\n'.join(lines[start:checker.heading_end(headings, start, 3, len(lines))])

    def test_the_declaration_is_read_before_the_user_is_asked_and_the_answer_is_published(self):
        positions = [self.operation.index(part) for part in (
            'scripts/tooling.py auto-close --project', '- Where it is `disabled`', '- For a fault', '- Where it is unconfirmed',
            'put the setting to the user', '(delivery-branches.md#publish-declaration)')]
        self.assertEqual(positions, sorted(positions))

    def test_a_setting_the_session_confirmed_is_provided_before_anything_is_read_or_asked(self):
        first = next(line for line in self.operation.splitlines() if line.startswith('- '))
        self.assertEqual(first, '- A setting this session has confirmed for the repository is provided as it stands, '
                                'and nothing is read or asked.')

    def test_a_declared_disabled_setting_asks_nothing(self):
        self.assertIn('- Where it is `disabled`, take it as confirmed and ask nothing.', self.operation.splitlines())

    def test_the_tooling_branch_is_fetched_before_it_is_read(self):
        read = next(line for line in self.operation.splitlines() if line.endswith('Then Read Auto-Close Declaration.'))
        self.assertIn('[Fetch Remote Branch](delivery-branches.md#fetch-remote-branch) in the project checkout', read)

    def test_a_faulty_declaration_is_a_blocker_put_to_no_one(self):
        fault = next(line for line in self.operation.splitlines() if line.startswith('- For a fault'))
        self.assertTrue(fault.startswith('- For a fault, provide a blocker'), fault)
        self.assertNotRegex(fault, r'\b(?:ask|user|answer)')

    def test_only_a_disabled_answer_is_published_and_the_user_is_told_it_is(self):
        published = next(line for line in self.operation.splitlines() if '#publish-declaration)' in line)
        self.assertIn('Where the user answers that it is disabled, [Publish Declaration]', published)
        self.assertEqual(self.operation.count('#publish-declaration)'), 1)
        asked = next(line for line in self.operation.splitlines() if 'put the setting to the user' in line)
        self.assertIn('the answer disabled is committed to the tooling branch on origin', asked)


if __name__ == '__main__':
    unittest.main()
