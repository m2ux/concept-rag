"""Every worktree the skill creates is placed by a field, and git places a
relative path where the command runs.

A worktree path that reads as a project-root path lands wherever the command
runs instead. Update Epic Base is reached from a dispatched unit session
working in its own worktree, so a base checked out that way nests inside it,
and the three commands that create a worktree each carry a path a caller
composes. The structural test holds each of them to a field that says where
its kind sits; the behavioural test pins the fact those fields rely on, so a
spec cannot claim a resolution git does not perform.
"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'scripts'))
import check_skill_files as checker

CREATES_WORKTREE = 'git worktree add'
GIT = ('git', '-c', 'user.email=t@t', '-c', 'user.name=T', '-c', 'init.defaultBranch=main')


def specs_creating_a_worktree():
    """Each callable worktree-creating command and its non-payload prose."""
    for path in (ROOT / 'artifacts' / 'delivery-branches.md',):
        lines, fenced, headings = checker.scan(path)
        payload = checker.scan_blocks(lines).spans
        for start, level, title in checker.specifications(lines, headings, checker.contract(path, {})):
            end = checker.heading_end(headings, start, level, len(lines))
            if any(CREATES_WORKTREE in lines[i] and (fenced[i] or i in payload)
                   for i in range(start + 1, end)):
                prose = [lines[i] for i in range(start + 1, end)
                         if not fenced[i] and i not in payload]
                yield path, title, prose


def git(*args, cwd):
    return subprocess.run(GIT + args, cwd=cwd, capture_output=True, text=True)


class WorktreePlacement(unittest.TestCase):
    def test_a_worktree_command_cites_the_field_that_places_it(self):
        """A command that creates a worktree takes a path, so the spec names
        where that kind of worktree sits rather than leaving it to the
        caller's working directory."""
        found = list(specs_creating_a_worktree())
        self.assertEqual({title for _, title, _ in found},
                         {'Add Task Worktree', 'Add Branch Worktree', '6. Add Detached Review Worktree'})
        self.assertEqual(len(found), 3)
        for path, title, body in found:
            with self.subTest(file=path.name, command=title):
                prose = '\n'.join(line for line in body if not line.startswith(('```', 'git ')))
                anchors = re.findall(r'\]\(#([a-z0-9-]+)\)', prose)
                self.assertTrue(anchors, 'the spec cites no placement field')
                fields = set()
                section = None
                for _, level, name in checker.scan(path)[2]:
                    if level == 2:
                        section = name
                    elif level == 3 and section == 'Fields':
                        fields.add(checker.anchor_of(name))
                for anchor in anchors:
                    self.assertIn(anchor, fields)

    def test_a_relative_path_lands_where_the_command_runs(self):
        """The fact each placement field rests on. A path given relative to a
        linked worktree creates the new worktree inside that worktree, and an
        anchored path reaches the main working tree wherever it runs from."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'project'
            root.mkdir()
            self.assertEqual(git('init', cwd=root).returncode, 0)
            (root / 'f').write_text('x')
            git('add', 'f', cwd=root)
            self.assertEqual(git('commit', '-m', 'first', cwd=root).returncode, 0)

            linked = root / '.worktrees' / 'unit'
            self.assertEqual(git('worktree', 'add', str(linked), '-b', 'unit', cwd=root).returncode, 0)

            # A dispatched session runs in the linked worktree and composes the
            # path the field states, spelled from the project root.
            self.assertEqual(git('worktree', 'add', '.worktrees/base', '-b', 'base',
                                 cwd=linked).returncode, 0)
            self.assertTrue((linked / '.worktrees' / 'base').is_dir(),
                            'git resolved the path against something other than the '
                            'working directory; the placement fields say it does not')
            self.assertFalse((root / '.worktrees' / 'base').exists())

            # The same session, giving the anchored path the field requires.
            anchored = root / '.worktrees' / 'anchored'
            self.assertEqual(git('worktree', 'add', str(anchored), '-b', 'anchored',
                                 cwd=linked).returncode, 0)
            self.assertTrue(anchored.is_dir())


class WorktreeDirectory(unittest.TestCase):
    """One field names the directory every placement field puts its worktrees under."""

    CITE = re.compile(r'\[worktree directory\]\((?:[\w./-]*delivery-branches\.md)?#worktree-directory\)', re.IGNORECASE)
    PLACED = ('Epic Bases', 'Initiative Branches', 'Review Worktrees', 'Task Branches', 'Worktree Path')

    def setUp(self):
        self.path = ROOT / 'artifacts' / 'delivery-branches.md'
        self.lines, _, self.headings = checker.scan(self.path)

    def field(self, title):
        fields = next(start for start, level, name in self.headings if level == 2 and name == 'Fields')
        end = checker.heading_end(self.headings, fields, 2, len(self.lines))
        start = next(start for start, level, name in self.headings
                     if level == 3 and name == title and fields < start < end)
        return '\n'.join(self.lines[start + 1:checker.heading_end(self.headings, start, 3, len(self.lines))])

    def test_a_field_names_the_directory(self):
        self.assertIn("`.worktrees` at the root of the repository's main working tree",
                      self.field('Worktree Directory'))

    def test_each_placement_field_cites_it(self):
        for title in self.PLACED:
            with self.subTest(field=title):
                self.assertRegex(self.field(title), self.CITE)

    def test_no_line_names_the_directory_without_citing_it(self):
        named = 0
        for folder in (ROOT / 'modes', ROOT / 'protocols', ROOT / 'artifacts'):
            for path in sorted(folder.glob('*.md')):
                for number, line in enumerate(path.read_text().splitlines(), 1):
                    count = line.lower().count('worktree directory')
                    if not count or line == '### Worktree Directory':
                        continue
                    named += 1
                    with self.subTest(file=path.name, line=number):
                        self.assertEqual(count, len(self.CITE.findall(line)))
        self.assertGreaterEqual(named, len(self.PLACED))

    def test_the_search_counts_every_spelling(self):
        line = 'Under the Worktree Directory and the [worktree directory](#worktree-directory).'
        self.assertEqual((line.lower().count('worktree directory'), len(self.CITE.findall(line))), (2, 1))


if __name__ == '__main__':
    unittest.main()
