"""Agent review has one home: which scripts may read it, that no kind of work reaches it, that dependencies point one
way, and that outside its two documents a file names a pull request and uses the answer alone.
"""
import ast
import re
import sys
import unittest
from pathlib import Path

from fixtures import SCRIPTS, pr
from published_reviews import record_of

sys.path.insert(0, str(SCRIPTS))
from kinds import KINDS  # noqa: E402

ROOT = SCRIPTS.parent
CYCLE = 'review_cycle'
KIND_MODULES = {'kinds', *KINDS.values()}


def source(name: str) -> str:
    return (SCRIPTS / f'{name}.py').read_text()


def imports(text: str) -> dict[str, set[str]]:
    """Each module the source imports, at its top, inside a function or by a name it is given as text, mapped to what
    it takes from it."""
    found = {}
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.setdefault(alias.name, set()).add('*')
        elif isinstance(node, ast.ImportFrom):
            found.setdefault(node.module, set()).update(alias.name for alias in node.names)
        elif isinstance(node, ast.Call) and ast.unparse(node.func).split('.')[-1] in ('import_module', '__import__'):
            for part in ast.walk(node):
                if isinstance(part, ast.Constant) and isinstance(part.value, str):
                    found.setdefault(part.value, set()).add('*')
    return found


def graph() -> dict[str, set[str]]:
    """Each script mapped to the scripts it loads. The registry loads every kind it names when it is asked for one."""
    names = {path.stem for path in SCRIPTS.glob('*.py')}
    found = {name: set(imports(source(name))) & names for name in names}
    found['kinds'] |= set(KINDS.values())
    return found


def reached(name: str, edges: dict[str, set[str]]) -> set[str]:
    """Every script a script loads, directly or through another."""
    found, due = set(), [name]
    while due:
        for other in edges[due.pop()] - found:
            found.add(other)
            due.append(other)
    return found


def values(text: str) -> set[str]:
    """Every string the source holds outside its docstrings."""
    tree = ast.parse(text)
    prose = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr)}
    return {node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in prose}


# The fields only a review record has. The others are names GitHub's records and other artifacts use too.
FIELDS = set(record_of({**pr(1, 'x', base='main'), 'head': {'sha': ''}, 'base': {'sha': '', 'ref': ''}},
                       bases={'x': 'y'})) - {'pull_request', 'head', 'base', 'url', 'scope', 'criteria'}


class Scripts(unittest.TestCase):
    # agent_review answers for one pull request, and each other loads the reviews its run is given.
    READERS = {'agent_review', 'board', 'board-queue', 'deliver'}

    def test_only_the_named_scripts_load_it_and_take_the_reviews_alone(self):
        self.assertEqual({name for name, loaded in graph().items() if CYCLE in loaded}, self.READERS)
        for name in self.READERS:
            with self.subTest(script=name):
                self.assertEqual(imports(source(name))[CYCLE], {'Reviews'})

    def test_no_kind_reaches_review(self):
        edges = graph()
        for name in KIND_MODULES:
            with self.subTest(module=name):
                self.assertEqual(reached(name, edges) & {CYCLE, 'agent_review', 'epic_reviews'}, set())

    def test_it_loads_no_kind_and_nothing_it_loads_leads_back(self):
        edges = graph()
        self.assertEqual(edges[CYCLE] & KIND_MODULES, set())
        self.assertNotIn(CYCLE, reached(CYCLE, edges))

    def test_finding_an_epics_reviews_stands_apart_from_reading_them(self):
        self.assertEqual({'epic_reviews', CYCLE} & (graph()['epic_reviews'] | graph()[CYCLE]), set())

    def test_no_other_script_names_a_field_of_a_record(self):
        self.assertLessEqual({'findings', 'authors', 'reviewer', 'base_ref'}, FIELDS)
        self.assertLessEqual(FIELDS, values(source(CYCLE)))
        for path in sorted(SCRIPTS.glob('*.py')):
            if path.stem != CYCLE:
                with self.subTest(script=path.stem):
                    self.assertEqual(values(path.read_text()) & FIELDS, set())
                    self.assertNotRegex(path.read_text(), r'\._(?:records|project)\b|review pass(?:es)? \{|\bLIMIT\b')


    def test_no_other_test_names_a_field_of_a_record(self):
        """Each takes its records from published_reviews."""
        own = {'published_reviews', 'test_review_cycle', 'test_agent_review', 'test_review_scope', Path(__file__).stem}
        for path in sorted(Path(__file__).parent.glob('*.py')):
            if path.stem not in own:
                with self.subTest(module=path.stem):
                    self.assertEqual(values(path.read_text()) & FIELDS, set())


# The two documents that hold review: its procedure and its record.
HOME = {'protocols/review-cycle.md', 'artifacts/agent-review.md'}
# What another file may link in the record's document: the answers, what a caller supplies, and the operations.
ANSWERS = {'review-eligibility', 'open-finding', 'published-reviews', 'review-inputs', 'fetch-published-reviews',
           'validate-agent-review'}
# What a restatement of review says, by what it restates. The words are review's own, so a file that needs one of
# them is saying what review says.
RESTATED = {
    'a field of a record': '`(?:' + '|'.join(sorted(FIELDS)) + ')`',
    'the record': r'(?i)\b(?<!pull request )review records?\b',
    'what keeps a review current':
        r'(?i)\b(?:stale|missing|absent|unreadable|current|failing|unresolved)\b[^.\n]{0,16}\b(?:agent|published) '
        r'(?:agent[- ])?reviews?\b|'
        r'\breviews?\b[^.\n]{0,40}\b(?:stale|unreadable|repeated|moves|no longer|earlier head|stays current)\b',
    'what a pass is':
        r'(?i)\breview passes (?:made|used|of a pull)\b|\bpass(?:es)? of a (?:pull request|review)\b|'
        r'\bpass (?:reads|found)\b|\b(?:five|fifth|first|second|last|clean) (?:review )?pass(?:es)?\b',
    'who reviews, and what becomes of a finding':
        r'(?i)\breviewer\b[^.\n]{0,40}\b(?:wrote|diff)\b|\bfix (?:each|every|its) findings?\b',
}
# Each file that asks whether one pull request has passed, at the point of its own decision.
ASKED = {
    'protocols/review-cycle.md': 1,            # whether a pass is due
    'protocols/task-pull-request-merge.md': 1,  # the merge
    'protocols/epic-integration.md': 2,        # whether there is anything to do, and the handoff
    'modes/sync-mode.md': 1,                   # an initiative review leaving draft
    'artifacts/hotfix.md': 1,                  # the hot-fix's Status
}


def corpus() -> dict[str, str]:
    return {str(path.relative_to(ROOT)): path.read_text() for path in sorted(ROOT.rglob('*.md'))
            if not {'test', '.pytest_cache'} & set(path.relative_to(ROOT).parts)}


def restatements(text: str) -> list[tuple[str, str]]:
    """Each place the text of a file outside review's own says what review alone may, with what it restates."""
    prose = re.sub(r'\]\([^)]*\)', ']', re.sub(r'`cd [^`]*`', '', text))
    found = [(part, match[0]) for part, form in RESTATED.items() for match in re.finditer(form, prose)]
    return found + [('a part of the record', anchor) for anchor in
                    re.findall(r'agent-review\.md(?:#([\w-]+))?\)', text) if anchor not in ANSWERS]


class Documents(unittest.TestCase):
    def test_no_other_file_restates_review(self):
        for name, text in corpus().items():
            if name not in HOME:
                with self.subTest(file=name):
                    self.assertEqual(restatements(text), [])

    def test_no_other_script_restates_review(self):
        for path in sorted(SCRIPTS.glob('*.py')):
            if path.stem not in (CYCLE, 'agent_review'):
                with self.subTest(script=path.stem):
                    self.assertEqual(restatements(path.read_text()), [])

    def test_the_published_reviews_are_defined_once(self):
        defining = [name for name, text in corpus().items() if re.search(r'(?m)^#+ Published Reviews$', text)]
        self.assertEqual(defining, ['artifacts/agent-review.md'])

    def test_only_the_named_files_ask_whether_a_pull_request_has_passed(self):
        found = {name: len(re.findall(r'\[Validate Agent Review\]\([^)]*#validate-agent-review\)', text))
                 for name, text in corpus().items()}
        self.assertEqual({name: count for name, count in found.items() if count}, ASKED)


if __name__ == '__main__':
    unittest.main()
