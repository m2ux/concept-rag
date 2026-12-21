"""Mode summaries in each skill's SKILL.md, and in Align and Sync mode each issue body derived from the issue's latest record.

A mode bullet names a request that selects the mode, as the skill guidelines'
Modes section states. Selectivity is a judgement, so the checks here cover the
clauses a reader can measure: the phrase's shape and the length of the list.

Save Tracker Issue writes a body only while the issue holds the body the change
was read from, so a mode that saves an issue and goes on to derive another body
of it names the record that save provided, as Issue Changes states.
"""
import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
ROOT = Path(__file__).resolve().parents[1]
ALIGN = ROOT / 'modes' / 'align-mode.md'
SYNC = ROOT / 'modes' / 'sync-mode.md'
ISSUE = ROOT / 'artifacts' / 'issue.md'

STATUS = re.compile(r'\b(In Progress|In Review|Backlog|Ready|Done)\b')
RELATION = re.compile(r'\b(of|for|from|with|into|against|as|on|to|whose|that|within|when|in)\b|:')
GERUND = re.compile(r'^[A-Z][a-z]+ing\b')


def mode_bullets(text: str) -> list[tuple[str, str]]:
    lines = text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line == '## Modes')
    except StopIteration:
        return []
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith('## ')), len(lines))
    found = []
    mode = ''
    for line in lines[start:end]:
        if line.startswith('- **['):
            mode = line.split(']')[0].split('[')[-1]
        elif line.startswith('  - ') and mode:
            found.append((mode, line[4:]))
    return found


def problem(bullet: str) -> str | None:
    """Why a mode bullet departs from a selecting phrase, or None when it holds."""
    if bullet.endswith('.'):
        return 'a trailing full stop'
    if ', so ' in bullet:
        return 'a purpose clause'
    for match in STATUS.finditer(bullet):
        prefix = bullet[:match.start()]
        if not prefix.endswith(('as ', 'in ')):
            return 'a board status outside a phrase'
    if GERUND.match(bullet) or bullet.startswith(('To ', 'What ')):
        return None
    if len(bullet.split()) <= 4 and ',' not in bullet:
        return None
    if RELATION.search(bullet):
        return None
    return 'not a noun phrase or a gerund phrase'


class ModeSummaries(unittest.TestCase):
    def test_each_skill_names_a_capability(self):
        departures = []
        seen = []
        for path in sorted(SKILLS.glob('*/SKILL.md')):
            for mode, bullet in mode_bullets(path.read_text()):
                seen.append(f'{path.parent.name} {mode}')
                why = problem(bullet)
                if why:
                    departures.append(f'{path.parent.name} {mode}: {why}: {bullet}')
        self.assertEqual(departures, [])
        self.assertIn('work-planner Advance', seen)
        self.assertIn('work-planner Align', seen)
        self.assertIn('workflow-canon Audit', seen)

    def test_a_placement_rule_is_not_a_capability_phrase(self):
        ruled = (
            'Sync of the board\'s open initiatives, so Status matches delivery',
            'A parallel work map when nothing is In Progress and no initiative has a priority',
            'The highest priority number In Progress together, and the next number Ready together',
            'Partly completed epics In Progress on a running initiative, and its highest set Ready',
        )
        for bullet in ruled:
            self.assertIsNotNone(problem(bullet), bullet)

    def test_a_noun_phrase_and_a_gerund_hold(self):
        held = (
            'Discovery of orphan issues',
            'Closure of complete task issues, epics and initiatives',
            'Placement of initiatives, epics and hot-fixes as In Progress or as Ready',
            'Renumbering of epics and tasks',
            'Authoring definitions and specified changes',
        )
        for bullet in held:
            self.assertIsNone(problem(bullet), bullet)

    def test_a_list_holds_five_items_after_the_direction(self):
        # mode_bullets counts the direction and scope item too, so the cap of
        # five further items is a list of six.
        for path in sorted(SKILLS.glob('*/SKILL.md')):
            counted: dict[str, int] = {}
            for mode, _ in mode_bullets(path.read_text()):
                counted[mode] = counted.get(mode, 0) + 1
            for mode, count in counted.items():
                self.assertLessEqual(count, 6, f'{path.parent.name} {mode}')


SAVE = 'issue.md#save-tracker-issue'
READ = 'issue.md#read-tracker-issue'
RECORD = 'issue.md#issue-record'
PLAN_GAP = 'epic-issue-body.md#plan-gap-task'
# Each operation that provides an issue body from the issue's record, with the kind of issue it serves; an
# operation serving either kind takes its kind from the step applying it.
DERIVES = {
    'epic-issue-body.md#sync-epic': 'epic',
    'epic-issue-body.md#revise-epic-rows': 'epic',
    PLAN_GAP: 'epic',
    'epic.md#inspect-epic-delivery': 'epic',
    'delivery-evidence.md#read-delivery-evidence': 'epic',
    'initiative-issue-body.md#sync-initiative': 'initiative',
    'acceptance-criteria.md#tick-verified-criteria': None,
    'issue-body.md#apply-body-corrections': None,
}
# Each call that saves an epic or initiative body: Save Tracker Issue, and each operation or protocol the two
# modes call that reaches it for such a body, with the kind it saves. Review Pull Request and Epic Integration
# reach it only for an arising standalone issue, so neither is listed.
SAVES = {
    SAVE: None,
    PLAN_GAP: 'epic',
    'issue-delivery.md': 'epic',
    'issue-body.md#repair-issue-format': None,
}
KINDS = frozenset(['epic', 'initiative'])
TARGET = re.compile(r'\]\(\.\./(?:artifacts|protocols)/([\w-]+\.md(?:#[\w-]+)?)\)')
SAVED = re.compile(r'\bsaved (epic|initiative|issue|body)\b')
# An epic's initiative record and an initiative's epic records are inputs beside the issue a step works on.
BESIDE = re.compile(r'\b(?:initiative|epic) records?\b', re.IGNORECASE)
# The issue a read fetches, as the object opening its instruction: a kind named as the thing read, not as the
# owner or the place of something else.
READ_KIND = re.compile(r"(?:the|each|every) (epic|initiative)(?:'s (?:body|JSON|current JSON))?\b(?!')")
READ_KINDS = re.compile(rf' for ((?:{READ_KIND.pattern.replace("(epic|initiative)", "(?:epic|initiative)")}(?: and )?)+)')
READ_ANY = re.compile(r' for (?:each|every|the selected|each selected) issue\b')


def instructions(text: str) -> list[tuple[str, list[str]]]:
    """Each instruction of a mode's Procedure in reading order, with the bullets enclosing it, innermost first."""
    found, enclosing, inside = [], [], False
    for line in text.splitlines():
        if line.startswith('## '):
            inside = line == '## Procedure'
        elif inside and line.startswith('#'):
            enclosing = []
        elif inside and line.strip():
            bullet = re.match(r'( *)- (.*)', line)
            indent, item = (len(bullet.group(1)), bullet.group(2)) if bullet else (-1, line)
            enclosing = [(depth, outer) for depth, outer in enclosing if depth < indent]
            found.append((item, [outer for _, outer in reversed(enclosing)]))
            enclosing.append((indent, item))
    return found


def visible(text: str) -> str:
    return BESIDE.sub('', re.sub(r'\]\([^)]*\)', ']', text))


def kinds_named(text: str) -> frozenset[str]:
    return frozenset(kind for kind in KINDS if re.search(rf'\b{kind}', visible(text), re.IGNORECASE))


def kinds_of(item: str, enclosing: list[str]) -> frozenset[str]:
    """The kinds of issue an instruction works on: the kind its deriving or saving calls serve, else the kinds
    it names, else the kinds the nearest enclosing bullet names. Empty where none is named."""
    served = {{**DERIVES, **SAVES}.get(target) for target in TARGET.findall(item)} - {None}
    if served:
        return frozenset(served)
    return next((kinds_named(text) for text in [item] + enclosing if kinds_named(text)), frozenset())


def kinds_read(item: str, saved: set[str]) -> set[str]:
    """The kinds of issue whose current record an instruction reads: the kinds a Read Tracker Issue names as
    the issue it fetches, and the saved issue an instruction names, which is the one the last save wrote. A
    read of another issue, or of an issue's discussion, reads none."""
    found = set()
    if '](../artifacts/' + READ + ')' in item:
        fetched = visible(item.split('](../artifacts/' + READ + ')', 1)[1])
        named = READ_KINDS.match(fetched)
        found |= set(KINDS) if READ_ANY.match(fetched) else set(READ_KIND.findall(named.group(1))) if named else set()
    for word in SAVED.findall(item):
        found |= {word} if word in KINDS else saved
    return found


def stale_derivations(text: str) -> list[str]:
    """Each instruction deriving an issue body, after a save of that kind of issue, from no record named since.

    A save is a link to a call SAVES lists. A derivation is a link to an operation DERIVES lists, or a Save
    Tracker Issue whose own instruction derives nothing, since it writes a body derived earlier. A derivation
    names its record by linking Issue Record in its own instruction; a read of that kind of issue, or the
    saved issue named, makes the record current for the instructions after it. A save naming no kind writes
    the kinds derived since the save before it."""
    findings, stale, derived, saved = [], set(), set(), set()
    for item, enclosing in instructions(text):
        kinds = kinds_of(item, enclosing)
        targets = TARGET.findall(item)
        stale -= kinds_read(item, saved)
        for position, target in enumerate(targets):
            if target in DERIVES:
                subject = kinds or KINDS
                if stale & subject and RECORD not in targets:
                    findings.append(item)
                stale -= subject
                derived |= subject
            if target in SAVES:
                subject = kinds or derived or KINDS
                if target == SAVE and stale & subject and not any(
                        earlier in DERIVES for earlier in targets[:position]):
                    findings.append(item)
                stale |= subject
                saved, derived = set(subject), set()
    return findings


def procedure(*lines: str) -> str:
    return '\n'.join(('## Procedure', '', '### 1. Step', '') + lines)


SAVE_IT = '[Save Tracker Issue](../artifacts/issue.md#save-tracker-issue)'
SYNC_EPIC = '[Sync Epic](../artifacts/epic-issue-body.md#sync-epic)'
SYNC_INITIATIVE = '[Sync Initiative](../artifacts/initiative-issue-body.md#sync-initiative)'
NAMED = '[Issue Record](../artifacts/issue.md#issue-record)'


class RepeatedSaves(unittest.TestCase):
    def test_no_step_derives_a_body_from_a_record_read_before_a_save(self):
        for path in (ALIGN, SYNC):
            with self.subTest(mode=path.name):
                self.assertEqual(stale_derivations(path.read_text()), [])

    def test_the_search_reads_each_mode_s_named_records(self):
        """With the Issue Record link taken out, each mode holds a derivation the search refuses."""
        for path in (ALIGN, SYNC):
            with self.subTest(mode=path.name):
                self.assertTrue(stale_derivations(path.read_text().replace(NAMED, 'record')))

    def test_a_call_that_saves_an_epic_is_a_save_of_it(self):
        derive = f'- {SYNC_EPIC} for the epic.'
        read = '- [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for the epic.'
        for call in ('- Follow [Issue Delivery](../protocols/issue-delivery.md) with the pull request.',
                     '- [Plan Gap Task](../artifacts/epic-issue-body.md#plan-gap-task) for the delivered row.',
                     '- [Repair Issue Format](../artifacts/issue-body.md#repair-issue-format) for the issue.'):
            with self.subTest(call=call):
                self.assertEqual(stale_derivations(procedure(call, derive)), [derive[2:]])
                self.assertEqual(stale_derivations(procedure(call, read, derive)), [])
        review = '- Follow [Review Pull Request](../protocols/review-pull-request.md) for that base.'
        self.assertEqual(stale_derivations(procedure(review, derive)), [])

    def test_plan_gap_task_takes_the_record_a_save_before_it_provided(self):
        gap = '- [Plan Gap Task](../artifacts/epic-issue-body.md#plan-gap-task) for the delivered row.'
        self.assertEqual(stale_derivations(procedure(f'- {SAVE_IT} with the epic body.', gap)), [gap[2:]])

    def test_only_a_read_of_the_saved_kind_makes_its_record_current(self):
        save, derive = f'- {SAVE_IT} with the epic body.', f'- {SYNC_EPIC} again for the epic.'
        for read in ('for its discussion.', 'for the task issue.', "for the proposal the initiative's References name.",
                     'for the initiative.', 'for the task issues under the epic.', "for the epic's discussion."):
            with self.subTest(read=read):
                self.assertEqual(stale_derivations(procedure(
                    save, f'- [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) {read}', derive)),
                    [derive[2:]])
        for read in ('for the epic.', "for the initiative's body and every epic's body.", 'for each issue.',
                     'for the saved issue.'):
            with self.subTest(read=read):
                self.assertEqual(stale_derivations(procedure(
                    save, f'- [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) {read}', derive)), [])

    def test_a_record_named_outside_the_derivation_does_not_serve_it(self):
        save, derive = f'- {SAVE_IT} with the epic body.', f'- {SYNC_EPIC} again for the epic.'
        self.assertEqual(stale_derivations(procedure(
            save, f'- Retain the {NAMED} that save provided.', derive)), [derive[2:]])

    def test_a_derivation_after_a_save_names_the_record_the_save_provided(self):
        derive = f'- {SYNC_EPIC} again for the epic.'
        self.assertEqual(stale_derivations(procedure(f'- {SAVE_IT} with the epic body.', derive)), [derive[2:]])
        self.assertEqual(stale_derivations(procedure(
            f'- {SAVE_IT} with the epic body.', f'- {SYNC_EPIC} again with the {NAMED} that save provided.')), [])
        self.assertEqual(stale_derivations(procedure(
            f'- {SAVE_IT} with the epic body.',
            '- [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for the epic.', derive)), [])
        self.assertEqual(stale_derivations(procedure(
            f'- {SAVE_IT} with the epic body.', f'- {SYNC_EPIC} again with the saved epic.')), [])

    def test_a_second_save_writes_a_body_derived_since_the_first(self):
        second = f'- {SAVE_IT} from the output body file.'
        self.assertEqual(stale_derivations(procedure(
            f'- {SYNC_EPIC} for the epic.', f'- {SAVE_IT} with its ticks.', second)), [second[2:]])
        self.assertEqual(stale_derivations(procedure(
            f'- {SYNC_EPIC} for the epic.', f'- {SAVE_IT} with its ticks.',
            f'- {SYNC_EPIC} again with the {NAMED} that save provided.', second)), [])

    def test_a_save_of_one_kind_leaves_the_other_kinds_record_current(self):
        self.assertEqual(stale_derivations(procedure(
            f'- {SAVE_IT} with the epic body.', f'- {SYNC_INITIATIVE} with the initiative JSON.')), [])
        self.assertEqual(stale_derivations(procedure(
            '- For an initiative being aligned:', f'  - {SAVE_IT} with the provided body.',
            f'- {SYNC_EPIC} for the epic.')), [])

    def test_a_save_naming_no_kind_writes_the_kinds_derived_before_it(self):
        derive = f'- {SYNC_EPIC} again for the epic.'
        self.assertEqual(stale_derivations(procedure(
            f'- {SYNC_EPIC} for the epic.', f'- {SAVE_IT} with the provided body.', derive,
            f'- {SYNC_INITIATIVE} with the initiative JSON.')), [derive[2:]])
        late = f'- {SYNC_INITIATIVE} with the initiative JSON.'
        self.assertEqual(stale_derivations(procedure(f'- {SAVE_IT} with the provided bodies.', late)), [late[2:]])

    def test_issue_changes_states_which_record_a_later_derivation_takes(self):
        field = ISSUE.read_text().split('\n### Issue Changes\n', 1)[1].split('\n### ', 1)[0]
        self.assertIn('A body derived after a save of the issue is derived from the [Issue Record](#issue-record) '
                      'that save provided, or from one read since.', field)
