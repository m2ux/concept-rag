"""tooling reads the auto-close declaration a project's tooling branch holds: confirmed disabled, unconfirmed where nothing is declared, and a fault naming the file for anything else."""
import tempfile
import unittest
from pathlib import Path

from fixtures import commit_branches, git, repository, run, tooling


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


if __name__ == '__main__':
    unittest.main()
