"""The script registry, kinds.py, maps each kind of work to its module and selects an item's kind from its title, each kind Work Kind's Registration lists has its own module, each registered module supplies the Kind interface, and no general script branches on a kind's name.
"""
import ast
import inspect
import re
import tempfile
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

from fixtures import SCRIPTS, issue, pr
from fixtures import hotfix as hotfix_issue

sys.path.insert(0, str(SCRIPTS))
import epic  # noqa: E402
import hotfix  # noqa: E402
import initiative  # noqa: E402
import proposal  # noqa: E402
import standalone  # noqa: E402
import task  # noqa: E402
import kinds  # noqa: E402
from kinds import KINDS, OFF_BOARD, Kind, interface, kind_of, select  # noqa: E402

KEY = ('o/r', 4)


def operations() -> dict[str, inspect.Signature]:
    """Each operation the Kind interface declares, with its parameters after self."""
    found = {}
    for name, member in vars(Kind).items():
        if inspect.isfunction(member) and not name.startswith('_'):
            signature = inspect.signature(member)
            found[name] = signature.replace(parameters=list(signature.parameters.values())[1:])
    return found


def linked(record: dict, *numbers: int) -> dict:
    record['closingIssuesReferences'] = [{'repo': 'o/r', 'number': n} for n in numbers]
    return record


class Registry(unittest.TestCase):
    def test_each_kind_maps_to_a_module_in_the_scripts_folder(self):
        self.assertEqual(KINDS, {'proposal': 'proposal', 'initiative': 'initiative', 'epic': 'epic', 'task': 'task',
                                 'hot-fix': 'hotfix', 'issue': 'standalone'})
        for kind, module in KINDS.items():
            with self.subTest(kind=kind):
                self.assertTrue((SCRIPTS / f'{module}.py').is_file())
                self.assertIs(interface(kind).module, sys.modules[module])

    def test_a_name_the_registry_does_not_hold_has_no_interface(self):
        with self.assertRaises(KeyError):
            interface('no-such-kind')


class Lookup(unittest.TestCase):
    def test_a_hot_fix_title_selects_the_hot_fix_kind(self):
        self.assertEqual(kind_of(hotfix_issue(4)), 'hot-fix')
        self.assertEqual(kind_of(pr(951, '[F04] Reject Bad Keys', base='main')), 'hot-fix')

    def test_an_item_of_no_registered_kind_selects_none(self):
        for title in ('[I07] Canon Walk: Definitions Checked', '[I07:E02] Skill Separation',
                      '[I07:E02:W03] Kind Registry', 'Key Validation: Reject Bad Keys', ''):
            with self.subTest(title=title):
                self.assertIsNone(kind_of(issue(5, title, labels=('type:hot-fix',))))
        self.assertIsNone(kind_of({'number': 5, 'title': None}))
        self.assertIsNone(kind_of({'number': 5}))

    def test_an_unknown_prefix_selects_none(self):
        for title in ('[X01] Reject Bad Keys', '[F4] Reject Bad Keys', '[f04] Reject Bad Keys',
                      '[F004] Reject Bad Keys', 'Reject [F04] Bad Keys', ' [F04] Reject Bad Keys'):
            with self.subTest(title=title):
                self.assertIsNone(kind_of(issue(5, title)))


class Substitution(unittest.TestCase):
    def test_every_registered_module_supplies_each_operation_with_its_contract(self):
        for kind in KINDS:
            module = interface(kind)
            for name, signature in operations().items():
                with self.subTest(kind=kind, operation=name):
                    self.assertTrue(callable(getattr(module, name, None)))
                    self.assertEqual(inspect.signature(getattr(module, name)), signature)

    def test_a_registered_module_is_selected_and_reached_through_the_interface(self):
        stand_in = types.ModuleType('stand_in')
        stand_in.tag = lambda item: 'Z01' if (item.get('title') or '').startswith('[Z01]') else None
        stand_in.target = lambda issue: 'workspace'
        with mock.patch.dict(sys.modules, {'stand_in': stand_in}), \
                mock.patch.dict(kinds.KINDS, {'stand-in': 'stand_in'}):
            self.assertEqual(kind_of(issue(5, '[Z01] Stand In')), 'stand-in')
            self.assertEqual(kind_of(hotfix_issue(4)), 'hot-fix')
            self.assertEqual(interface(kind_of(issue(5, '[Z01] Stand In'))).target(issue(5, '[Z01] Stand In')),
                             'workspace')
        self.assertIsNone(kind_of(issue(5, '[Z01] Stand In')))

    def test_the_hot_fix_module_shares_the_contracts_off_board_status_and_key(self):
        self.assertIs(hotfix.OFF_BOARD, OFF_BOARD)
        self.assertIs(hotfix.Key, kinds.Key)

    def test_the_hot_fix_kind_answers_an_item_of_any_kind_with_the_contracts_result_types(self):
        kind = interface('hot-fix')
        for item in (hotfix_issue(4), issue(5, '[I07] Canon Walk'), issue(6, 'Standalone', body=''),
                     {'number': 7, 'title': None, 'state': 'open', 'body': None}):
            with self.subTest(title=item['title']):
                self.assertIn(type(kind.tag(item)), (str, type(None)))
                self.assertIsInstance(kind.labels(item), list)
                self.assertIsInstance(kind.faults(item), list)
                self.assertIsInstance(kind.target(item), str)
                self.assertIsInstance(kind.issue_fields(item['body'] or ''), list)
                self.assertIsInstance(kind.linking_pulls([], KEY), list)
                self.assertIsInstance(kind.delivering_pulls([], KEY, item), list)
                self.assertIsInstance(kind.delivery_fault(linked(pr(951, 'Other', base='main'), 4), KEY, item), str)
                self.assertIn(kind.board_status(item, None, [], lambda pull: False), ('Ready', 'In Progress', 'In Review', 'Done',
                                                                  OFF_BOARD, None))
                self.assertIn(kind.unit_state(item, 'Ready', [], []), ('unrecorded', 'running', 'hold', 'unit', None))


def registration() -> list[str]:
    """Each kind Work Kind's Registration lists, by its bold name, in lower case."""
    text = (SCRIPTS.parent / 'artifacts' / 'work-kind.md').read_text()
    section = text.split('### Registration', 1)[1].split('\n### ', 1)[0]
    return [name.lower() for name in re.findall(r'^- \*\*(.+?)\*\*', section, re.M)]


def kind_name(module: str) -> str:
    """The kind a registered module's docstring names in its opening: The <kind> kind."""
    found = re.match(r'The (.+?) kind\b', ast.get_docstring(ast.parse((SCRIPTS / f'{module}.py').read_text())) or '')
    return found[1].lower() if found else ''


def kind_branches(path) -> list[str]:
    """Each place a script compares a value with a kind's name, keys a mapping by one, or subscripts by one."""
    names = set(KINDS) | {'standalone'}
    # issue also names a field of the records the scripts read, so only a comparison with it is a branch.
    keys = names - {'issue'}
    found = []

    def named(node, among=names) -> bool:
        if isinstance(node, ast.Constant):
            return node.value in among
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            return any(named(item, among) for item in node.elts)
        return False
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Compare) and any(named(side) for side in (node.left, *node.comparators)):
            found.append(f'{path.name}:{node.lineno} compares with a kind name')
        elif isinstance(node, ast.Dict) and any(named(key, keys) for key in node.keys if key is not None):
            found.append(f'{path.name}:{node.lineno} keys a mapping by a kind name')
        elif isinstance(node, ast.Subscript) and named(node.slice, keys):
            found.append(f'{path.name}:{node.lineno} subscripts by a kind name')
    return found


class RegistrationCoverage(unittest.TestCase):
    """Every kind Work Kind's Registration lists has its own module in kinds.py, and no general script
    branches on a kind's name."""

    def test_every_registered_kind_maps_to_its_own_module(self):
        listed = registration()
        self.assertEqual(len(listed), len(KINDS))
        self.assertEqual(len(set(KINDS.values())), len(KINDS))
        self.assertEqual(sorted(kind_name(module) for module in KINDS.values()), sorted(listed))
        for kind, module in KINDS.items():
            with self.subTest(kind=kind):
                self.assertTrue((SCRIPTS / f'{module}.py').is_file())

    def test_the_registry_reaches_each_kind_module(self):
        for kind, module in (('proposal', proposal), ('initiative', initiative), ('epic', epic), ('task', task),
                             ('hot-fix', hotfix), ('issue', standalone)):
            with self.subTest(kind=kind):
                self.assertIs(interface(kind).module, module)

    def test_each_registered_module_states_whether_it_is_a_unit_and_a_unit_supplies_its_delivery_rules(self):
        delivery = ('target', 'board_status', 'linking_pulls', 'delivery_fault', 'delivering_pulls', 'unit_state',
                    'issue_fields')
        for kind, module in KINDS.items():
            with self.subTest(kind=kind):
                supplied = vars(sys.modules[module]) if module in sys.modules else vars(interface(kind).module)
                self.assertTrue(callable(supplied.get('unit')))
                if supplied['unit']():
                    self.assertEqual([name for name in delivery if not callable(supplied.get(name))], [])

    def test_no_general_script_branches_on_a_kind_name(self):
        kind_modules = set(KINDS.values()) | {'kinds'}
        found = [line for path in sorted(SCRIPTS.glob('*.py')) if path.stem not in kind_modules
                 for line in kind_branches(path)]
        self.assertEqual(found, [])

    def test_the_scan_finds_each_form_of_branch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, 'general.py')
            path.write_text("if kind == 'epic':\n    pass\nok = kind in ('initiative', 'other')\n"
                            "TABLE = {'task': 1}\nTABLE['proposal']\nfine = kind == 'tasks'\n")
            self.assertEqual(len(kind_branches(path)), 4)

    def test_every_kind_module_supplies_the_operations_its_kind_answers_through_the_interface(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                operations_of = interface(kind)
                self.assertIsInstance(operations_of.unit(), bool)
                self.assertIn(operations_of.rows(), ('tasks', 'epics', None))
                self.assertTrue((SCRIPTS.parent / 'artifacts' / operations_of.body_artifact()).is_file())
        self.assertEqual([kind for kind in KINDS if interface(kind).unit()], ['hot-fix'])

    def test_select_gives_each_issue_the_kind_that_claims_it(self):
        for found, kind in ((issue(1, '[P01] Key Plan: Reject', labels=('type:proposal',)), 'proposal'),
                            (issue(2, '[I07] Canon Walk: Checked'), 'initiative'),
                            (issue(3, '[I07:E02] Skill Separation'), 'epic'),
                            (issue(4, '[I07:E02:W03] Kind Registry'), 'task'),
                            (issue(5, '[I07:E02] Kind Registry', labels=('type:task',)), 'task'),
                            (issue(9, '[I07] Kind Registry', labels=('type:task',)), 'task'),
                            (hotfix_issue(6), 'hot-fix'),
                            (issue(7, 'Key Validation: Reject Bad Keys'), 'issue'),
                            (issue(8, '[I07:E02:W03:W04] Too Deep'), None)):
            with self.subTest(title=found['title']):
                self.assertEqual(select(found), kind)


if __name__ == '__main__':
    unittest.main()
