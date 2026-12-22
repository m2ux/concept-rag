"""Mode summaries in each skill's SKILL.md, and in Align, Sync and Deliver mode, Task Merge and Issue Delivery
each issue body derived from the issue's latest record.

A mode bullet names a request that selects the mode, as the skill guidelines'
Modes section states. Selectivity is a judgement, so the checks here cover the
clauses a reader can measure: the phrase's shape and the length of the list.

Save Tracker Issue writes a body only while the issue holds the body the change
was read from, so a procedure that saves an issue and goes on to derive another
body of it names the record that save provided, as Issue Changes states. A call
that provides the saved record leaves its caller nothing to read.
"""
import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
ROOT = Path(__file__).resolve().parents[1]
ALIGN = ROOT / 'modes' / 'align-mode.md'
SYNC = ROOT / 'modes' / 'sync-mode.md'
DELIVER = ROOT / 'modes' / 'deliver-mode.md'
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
ISSUE_DELIVERY = 'issue-delivery.md'
TASK_MERGE = 'task-merge.md'
EPIC, INITIATIVE = frozenset(['epic']), frozenset(['initiative'])
KINDS = EPIC | INITIATIVE
# A step working on a hot-fix, or on an issue not yet saved, works on neither kind: a bullet opening on one, or a
# call made for one.
OTHER = frozenset(['other'])
OTHER_SUBJECT = re.compile(r'^(?:For (?:the merge of )?|[^\]]*\] for )(?:a|the|each) \[?(?:hot-fix|unsaved issue)\b',
                           re.IGNORECASE)
# Each call that provides an issue body from the issue's record, with the kind of issue it serves; an operation
# serving either kind takes its kind from the step applying it. A protocol, or a mode's operation,
# listed here derives an epic's body from the record its caller supplies.
DERIVES = {
    'epic-issue-body.md#sync-epic': EPIC,
    'epic-issue-body.md#revise-epic-rows': EPIC,
    'epic-issue-body.md#populate-epic-issue-body': EPIC,
    'epic-issue-body.md#release-row': EPIC,
    PLAN_GAP: EPIC,
    'epic.md#inspect-epic-delivery': EPIC,
    'delivery-evidence.md#read-delivery-evidence': EPIC,
    'initiative-issue-body.md#sync-initiative': INITIATIVE,
    'acceptance-criteria.md#tick-verified-criteria': None,
    'issue-body.md#apply-body-corrections': None,
    ISSUE_DELIVERY: EPIC,
    TASK_MERGE: EPIC,
    'sync-mode.md#settle-early-ticks': EPIC,
}
# Each call that saves an epic or initiative body: Save Tracker Issue, and each operation, protocol or mode the
# procedures call that reaches it for such a body, with the kinds it saves.
SAVES = {
    SAVE: None,
    'issue-body.md#repair-issue-format': None,
    PLAN_GAP: EPIC,
    ISSUE_DELIVERY: EPIC,
    TASK_MERGE: EPIC,
    'unit-dispatch.md': EPIC,
    'advance-mode.md': KINDS,
    'hoist-mode.md': KINDS,
}
# Each call that reaches Save Tracker Issue for another issue alone: an arising standalone issue an agent
# review saves, the hot-fix under review, a hot-fix whose board status takes its assignee, or the task issue
# Settle Common Findings titles and labels for an Unconverted finding. Check Dependencies and Numbering saves
# nothing: it reaches Save Tracker Issue only through field links, from Edges through Unresolvable Entries,
# Compute Board Queue and Membership to Settle Hot-fix Board Status.
SAVES_ELSEWHERE = frozenset(['review-pull-request.md', 'epic-integration.md', 'hotfix-review.md',
                             'hotfix.md#settle-hot-fix-board-status',
                             'dependency-graph.md#check-dependencies-and-numbering',
                             'sync-mode.md#settle-common-findings'])
# Each saving call that provides the Issue Record of the issue it saved.
PROVIDES = {PLAN_GAP: EPIC, ISSUE_DELIVERY: EPIC, TASK_MERGE: EPIC}
# The runs of a procedure the search reads in sequence: a protocol runs once for each unit its caller gives it,
# so a run follows the saves of the run before it.
RUNS = {ALIGN: 1, SYNC: 1, DELIVER: 1, ROOT / 'protocols' / 'task-merge.md': 2,
        ROOT / 'protocols' / 'issue-delivery.md': 2}
# Each operation whose issues other sessions write beside it: each of its steps reads an issue before deriving it.
SHARED = frozenset(['Refill Delivery Capacity', 'Run Delivery Session'])
# The calls that read delivery evidence: a corrected body they provide is saved before any other derivation.
EVIDENCE_READS = frozenset(['delivery-evidence.md#read-delivery-evidence', 'epic.md#inspect-epic-delivery'])
# Each call that takes an issue's record, not a body: the evidence reads, and Plan Gap Task, whose own Sync Epic
# derives the revised epic again.
TAKES_RECORD = EVIDENCE_READS | {PLAN_GAP}
TARGET = re.compile(r'\]\((?:\.\./(?:artifacts|protocols|modes)/)?([\w-]+\.md(?:#[\w-]+)?)\)')
LINK = re.compile(r'\]\((?:(?:\.\./\w+/)?([\w-]+\.md))?(#[\w-]+)?\)')
SAVED = re.compile(r'\bsaved (epic|initiative|issue|body)\b')
# An epic's initiative record and an initiative's epic records are inputs beside the issue a step works on.
BESIDE = re.compile(r'\b(?:initiative|epic) records?\b', re.IGNORECASE)
# The issue a read fetches, as the object opening its instruction: a kind named as the thing read, not as the
# owner or the place of something else.
READ_KIND = re.compile(r"(?:(?:the|each|every|its|their|that|this)(?: saved)? |(?=(?:epic|initiative) #\d))"
                       r"(epic|initiative)(?:'s (?:body|JSON|current JSON)| #\d+)?\b(?!')")
READ_KINDS = re.compile(rf' for ((?:{READ_KIND.pattern.replace("(epic|initiative)", "(?:epic|initiative)")}(?: and )?)+)')
READ_ANY = re.compile(r' for (?:each|every|the selected|each selected) issue\b')
# A fetch an instruction states in words.
FETCH = re.compile(r'\b[Ff]etch (?:the|each|every) (?:saved )?(epic|initiative|body)\b')
# The record an issue's last save or read provided, which a step run once for each item takes, since its own save
# of the item before renews it.
LATEST = re.compile(
    r'\[Issue Record\]\(\.\./artifacts/issue\.md#issue-record\) [^,.]*\blast save(?: or read)? provided')
# The record a save or read named as the one just before provided.
JUST = re.compile(r'\[Issue Record\]\(\.\./artifacts/issue\.md#issue-record\) (?:that|its|each|this)\b[^,.]*\b'
                  r'(?P<event>save|read)\b[^,.]*\bprovided')
# A body an earlier step changed and left unsaved, named as derived from the record.
BODY_FROM = re.compile(r'\bbody\b[^,.]*, derived from the \[Issue Record\]\(')
# Evidence named as a step or operation provided it.
EARLIER = re.compile(r'\b(?:records|snapshot|evidence)\b[^,.]*(?:\]|\bstep \d+) provided\b')


def instructions(text: str) -> list[tuple[str, list[str]]]:
    """Each instruction of a Procedure in reading order, with the bullets enclosing it, innermost first."""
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
    """The kinds of issue an instruction works on: neither where it, or a bullet enclosing it, is for a hot-fix or
    an unsaved issue, else the kinds its deriving or saving calls serve, else the kinds it names, else the kinds
    the nearest enclosing bullet names. Empty where none is named."""
    if any(OTHER_SUBJECT.search(visible(text)) for text in [item] + enclosing):
        return OTHER
    served = frozenset().union(*({**DERIVES, **SAVES}.get(target) or () for target in TARGET.findall(item)))
    return served or next((kinds_named(text) for text in [item] + enclosing if kinds_named(text)), frozenset())


def kinds_fetched(item: str) -> set[str]:
    """The kinds of issue a Read Tracker Issue names as the issue it fetches. A read of another issue, or of an
    issue's discussion, fetches none."""
    if '](../artifacts/' + READ + ')' not in item:
        return set()
    fetched = visible(item.split('](../artifacts/' + READ + ')', 1)[1])
    named = READ_KINDS.match(fetched)
    return set(KINDS) if READ_ANY.match(fetched) else set(READ_KIND.findall(named.group(1))) if named else set()


def kinds_read(item: str, saved: set[str]) -> set[str]:
    """The kinds of issue whose current record an instruction reads: the kinds it fetches, and the saved issue a
    fetch names."""
    return kinds_fetched(item) | kinds_saved(item, saved) if fetches(item) else kinds_fetched(item)


def fetches(item: str) -> bool:
    return '](../artifacts/' + READ + ')' in item or bool(FETCH.search(visible(item)))


def kinds_saved(item: str, saved: set[str]) -> set[str]:
    """The kinds of the saved issue an instruction names, which is the one the last save wrote."""
    found = set()
    for word in SAVED.findall(item):
        found |= {word} if word in KINDS else saved
    return found


def operations(text: str) -> dict[str, str]:
    """Each operation of a Procedure, under its unnumbered heading, as a Procedure of its own. A Procedure of
    numbered steps is one operation, named Procedure."""
    found, name = {}, None
    for line in text.splitlines():
        if line.startswith('## '):
            name = 'Procedure' if line == '## Procedure' else None
        elif name and re.match(r'### \D', line):
            name = line[4:]
        elif name:
            found.setdefault(name, ['## Procedure']).append(line)
    return {name: '\n'.join(lines) for name, lines in found.items() if instructions('\n'.join(lines))}


def steps(text: str) -> list[str]:
    """Each step of a Procedure as a Procedure of its own."""
    found = []
    for line in text.splitlines()[1:]:
        if line.startswith('#') or not found:
            found.append(['## Procedure'])
        found[-1].append(line)
    return ['\n'.join(lines) for lines in found]


def sequences():
    """Each operation of each procedure the search reads, with its runs and whether other sessions write its
    issues beside it."""
    for path, runs in RUNS.items():
        for name, text in operations(path.read_text()).items():
            yield f'{path.name} {name}', text, runs, name in SHARED


def stale_derivations(text: str, runs: int = 1, shared: bool = False) -> list[str]:
    """Each instruction deriving an issue body, after a save of that kind of issue, from no record named or read
    since, and each naming a record of a kind the procedure saves other than the latest.

    A save is a link to a call SAVES lists. A derivation is a link to a call DERIVES lists, or a Save Tracker
    Issue whose own instruction derives nothing, since it writes a body derived earlier. After a save, each
    derivation names its record by linking Issue Record or naming the saved issue in its own instruction, or
    follows a read of that kind of issue since the save. A save naming no kind writes the kinds derived since
    the save before it. A linked record of a kind the procedure saves is the one the issue's last save or read
    provided, or the one the save or read just before it, as it names that event, provided. A derivation after
    an unsaved change to the issue's body takes that body, named as derived from the record. An instruction that
    derives and saves one kind may run again after its own save, so it names its record whatever precedes it,
    and one run for each item names the record the issue's last save or read provided. Each run after the first
    begins where the run before it ended. A shared procedure begins each step with no current record, and names
    the one a save or read in the step provided, within the run for each item where the derivation is one."""
    if shared:
        return [item for step in steps(text) for item in derivations_from(step, 1, True)]
    return derivations_from(text, runs, False)


def derivations_from(text: str, runs: int, shared: bool) -> list[str]:
    saving = set()
    for item, enclosing in instructions(text):
        if any(target in SAVES for target in TARGET.findall(item)):
            saving |= (kinds_of(item, enclosing) or KINDS) & KINDS

    def latest(item: str, subject: set[str], loop: int | None) -> bool:
        subject = subject if shared else subject & saving
        if not subject or not shared and LATEST.search(item):
            return True
        just = JUST.search(item)
        return bool(just) and 'earlier' not in just.group(0) and all(
            last.get(kind) == just.group('event') and (loop is None or read_at.get(kind, -1) >= loop)
            for kind in subject)

    findings, derived, changed, saved, last, read_at, at = [], set(), set(), set(), {}, {}, {}
    stale, spent = set(KINDS) if shared else set(), set()
    for _ in range(runs):
        for index, (item, enclosing) in enumerate(instructions(text)):
            at[item] = index
            loop = index if item.startswith('For each ') else next(
                (at[outer] for outer in enclosing if outer.startswith('For each ')), None) if shared else None
            kinds = kinds_of(item, enclosing)
            targets = TARGET.findall(item)
            linked = RECORD in targets
            named = linked or not fetches(item) and bool(kinds_saved(item, saved))
            refused, renews = False, False
            first = next((position for position, target in enumerate(targets) if target in DERIVES), len(targets))
            for kind in kinds_read(item, saved):
                stale.discard(kind)
                spent.discard(kind)
                last[kind], read_at[kind] = 'read', index
            for position, target in enumerate(targets):
                if linked and position == first:
                    refused |= not latest(item, (kinds or KINDS) & KINDS, loop)
                    refused |= target not in TAKES_RECORD and bool((kinds or KINDS) & changed) and not (
                        BODY_FROM.search(item))
                if target in DERIVES:
                    subject = (kinds or KINDS) & KINDS
                    changed |= set() if target in EVIDENCE_READS else subject
                    saves = bool(subject) and any(later in SAVES for later in targets[position:])
                    refused |= not named and (bool(stale & subject) or saves)
                    renews |= saves
                    spent -= subject
                    derived |= subject
                    last.update(dict.fromkeys(subject, 'derive'))
                if target in SAVES:
                    subject = (kinds or derived or KINDS) & KINDS
                    refused |= target == SAVE and bool(spent & subject) and not any(
                        earlier in DERIVES for earlier in targets[:position])
                    stale |= subject
                    spent |= subject
                    changed -= subject
                    saved, derived = set(subject), set()
                    last.update(dict.fromkeys(subject, 'save'))
            if linked and first == len(targets):
                refused |= not latest(item, (kinds or KINDS) & KINDS, loop)
            refused |= renews and item.startswith('For each ') and not LATEST.search(item)
            if refused and item not in findings:
                findings.append(item)
    return findings


def repeated_reads(text: str) -> list[str]:
    """Each instruction fetching an issue whose saved record a call has provided, with no derivation or fetch
    of that kind of issue since the call."""
    findings, provided = [], set()
    for item, enclosing in instructions(text):
        kinds = kinds_of(item, enclosing)
        targets = TARGET.findall(item)
        fetched = kinds_fetched(item) | {kind for word in FETCH.findall(visible(item))
                                         for kind in ([word] if word in KINDS else KINDS)}
        if fetched & provided:
            findings.append(item)
        provided -= fetched
        for target in targets:
            if target in DERIVES:
                provided -= kinds or KINDS
            if target in PROVIDES:
                provided |= kinds & PROVIDES[target]
    return findings


def earlier_evidence(text: str) -> list[str]:
    """Each derivation taking pull request records, an issue-link snapshot or evidence as an earlier step, a call
    or another source provided it."""
    return [item for item, _ in instructions(text)
            if EARLIER.search(visible(item)) and any(target in DERIVES for target in TARGET.findall(item))]


def bodies() -> dict[str, str]:
    """The text of each mode's and protocol's Procedure and of each section of the skill's documents, under
    the name a link reaches it by."""
    found = {}
    for folder in ('artifacts', 'modes', 'protocols'):
        for path in sorted((ROOT / folder).glob('*.md')):
            lines, heads, fenced = path.read_text().splitlines(), [], False
            for index, line in enumerate(lines):
                fenced ^= line.startswith('```')
                title = None if fenced else re.match(r'(#+) (.*)', line)
                if title:
                    anchor = re.sub(r'[^\w\- ]', '', title.group(2).lower()).replace(' ', '-')
                    heads.append((index, len(title.group(1)), anchor))
            for position, (start, level, anchor) in enumerate(heads):
                end = next((index for index, deep, _ in heads[position + 1:] if deep <= level), len(lines))
                found[f'{path.name}#{anchor}'] = '\n'.join(lines[start + 1:end])
            found[path.name] = found.get(f'{path.name}#procedure', '')
    return found


def reached(name: str, found: dict[str, str]) -> set[str]:
    """Each procedure and section a call reaches through the links of the text it names."""
    seen, queue = set(), [name]
    while queue:
        current = queue.pop()
        for file, mark in LINK.findall(found.get(current, '')):
            linked = (file or current.split('#')[0]) + mark
            if linked in found and linked not in seen:
                seen.add(linked)
                queue.append(linked)
    return seen


def procedure(*lines: str) -> str:
    return '\n'.join(('## Procedure', '', '### 1. Step', '') + lines)


def call(target: str) -> str:
    folder = 'artifacts' if '#' in target else 'modes' if target.endswith('-mode.md') else 'protocols'
    return f'[Call](../{folder}/{target})'


SAVE_IT = '[Save Tracker Issue](../artifacts/issue.md#save-tracker-issue)'
READ_IT = '[Read Tracker Issue](../artifacts/issue.md#read-tracker-issue)'
SYNC_EPIC = '[Sync Epic](../artifacts/epic-issue-body.md#sync-epic)'
SYNC_INITIATIVE = '[Sync Initiative](../artifacts/initiative-issue-body.md#sync-initiative)'
TICK = '[Tick Verified Criteria](../artifacts/acceptance-criteria.md#tick-verified-criteria)'
NAMED = '[Issue Record](../artifacts/issue.md#issue-record)'
LAST = f"{NAMED} the epic's last save or read provided"


class RepeatedSaves(unittest.TestCase):
    def test_no_step_derives_a_body_from_a_record_read_before_a_save(self):
        for name, text, runs, shared in sequences():
            with self.subTest(procedure=name):
                self.assertEqual(stale_derivations(text, runs, shared), [])

    def test_the_search_reads_each_procedure_s_named_records(self):
        """With the Issue Record link taken out, each procedure naming one holds a derivation the search refuses."""
        named = [(name, text, runs, shared) for name, text, runs, shared in sequences() if NAMED in text]
        self.assertEqual({name.split()[0] for name, *_ in named}, {path.name for path in RUNS})
        for name, text, runs, shared in named:
            with self.subTest(procedure=name):
                self.assertTrue(stale_derivations(text.replace(NAMED, 'record'), runs, shared))

    def test_each_unnumbered_operation_is_a_sequence_of_its_own(self):
        derive = f'{SYNC_EPIC} for the epic.'
        text = '\n'.join(('## Procedure', '', '### Coordinate', '', f'- {SAVE_IT} with the epic body.', '',
                          '### Deliver', '', '#### 1. Step', '', f'- {derive}'))
        self.assertEqual(list(operations(text)), ['Coordinate', 'Deliver'])
        self.assertEqual(stale_derivations(operations(text)['Deliver']), [])
        self.assertEqual(stale_derivations(text), [derive])
        self.assertEqual(list(operations(procedure(f'- {derive}'))), ['Procedure'])
        self.assertIn('Run Delivery Session', operations(DELIVER.read_text()))

    def test_a_shared_procedure_reads_the_issue_in_each_step_that_derives_it(self):
        read = f'- {READ_IT} for the epic.'
        fresh = f'- {SYNC_EPIC} for its rows with the {NAMED} that read provided, and {SAVE_IT} with the body.'
        merge = f'- Follow [Task Merge](task-merge.md) with the {NAMED} that save provided.'
        for derive in (f'- {SYNC_EPIC} for its rows with the {LAST}, and {SAVE_IT} with the body.',
                       fresh, f'- {SYNC_EPIC} for its rows.'):
            with self.subTest(derive=derive):
                self.assertEqual(stale_derivations(procedure(derive), shared=True), [derive[2:]])
        self.assertEqual(stale_derivations(procedure(f'- {SYNC_EPIC} for its rows with the {LAST}.')), [])
        self.assertEqual(stale_derivations(procedure(read, fresh, merge), shared=True), [])
        later = '\n'.join((procedure(read, fresh), '', '#### 2. Next', '', merge))
        self.assertEqual(stale_derivations(later, shared=True), [merge[2:]])

    def test_a_shared_run_for_each_item_reads_the_issue_in_each_run(self):
        read = f'  - {READ_IT} for the epic.'
        merge = f'  - Follow [Task Merge](task-merge.md) with that merge and the {NAMED} that read provided.'
        self.assertEqual(stale_derivations(procedure('- For each confirmed merge:', read, merge), shared=True), [])
        self.assertEqual(stale_derivations(procedure(
            read[2:], '- For each confirmed merge:', merge), shared=True), [merge[4:]])

    def test_the_table_lists_each_call_that_reaches_a_save(self):
        found = bodies()
        self.assertIn(SAVE, found)
        called = {target for path in RUNS for item, _ in instructions(path.read_text())
                  for target in TARGET.findall(item)}
        self.assertEqual({target for target in called if target == SAVE or SAVE in reached(target, found)},
                         set(SAVES) | SAVES_ELSEWHERE)

    def test_a_call_that_saves_an_issue_is_a_save_of_it(self):
        read = {'epic': f'- {READ_IT} for the epic.', 'initiative': f'- {READ_IT} for the initiative.'}
        derive = {'epic': f'- {SYNC_EPIC} for the epic.',
                  'initiative': f'- {SYNC_INITIATIVE} with the initiative JSON.'}
        for target, kinds in SAVES.items():
            saving = f'- {call(target)} with the {LAST}.' if kinds else f'- {call(target)} with the provided bodies.'
            for kind in sorted(kinds or KINDS):
                with self.subTest(call=target, kind=kind):
                    self.assertEqual(stale_derivations(procedure(saving, derive[kind])), [derive[kind][2:]])
                    self.assertEqual(stale_derivations(procedure(saving, read[kind], derive[kind])), [])
            for kind in sorted(KINDS - (kinds or KINDS)):
                with self.subTest(call=target, spared=kind):
                    self.assertEqual(stale_derivations(procedure(saving, derive[kind])), [])
        for target in sorted(SAVES_ELSEWHERE):
            with self.subTest(call=target):
                self.assertEqual(stale_derivations(procedure(f'- {call(target)} for that base.', derive['epic'])), [])

    def test_a_link_within_the_protocols_folder_is_the_same_call(self):
        derive = f'- {SYNC_EPIC} for the epic.'
        for target in (ISSUE_DELIVERY, TASK_MERGE):
            with self.subTest(call=target):
                self.assertEqual(stale_derivations(procedure(
                    f'- Follow [Call]({target}) with the {LAST}.', derive)), [derive[2:]])

    def test_a_call_for_a_hot_fix_saves_neither_kind(self):
        derive = f'- {SYNC_EPIC} for the epic.'
        self.assertEqual(stale_derivations(procedure(
            '- For the merge of a [hot-fix](../artifacts/hotfix.md):',
            '  - Follow [Issue Delivery](issue-delivery.md) for the hot-fix.',
            f'  - {SAVE_IT} with the provided body.', derive)), [])
        both = f'  - {SYNC_EPIC} for its rows, and {SAVE_IT} with the provided body.'
        self.assertEqual(stale_derivations(procedure(
            f'- {SAVE_IT} with the epic body.', '- For a task row, unlike a hot-fix:', both)), [both[4:]])

    def test_a_call_that_derives_and_saves_names_its_record(self):
        for target in sorted(set(DERIVES) & set(SAVES)):
            with self.subTest(call=target):
                bare = f'- {call(target)} for the delivered row.'
                self.assertEqual(stale_derivations(procedure(bare)), [bare[2:]])
                self.assertEqual(stale_derivations(procedure(f'- {call(target)} with the {LAST}.')), [])
        both = f'- {SYNC_EPIC} for its rows, and {SAVE_IT} with the provided body.'
        self.assertEqual(stale_derivations(procedure(both)), [both[2:]])
        self.assertEqual(stale_derivations(procedure(
            f'- {SYNC_EPIC} for its rows with the {LAST}, and {SAVE_IT} with the provided body.')), [])

    def test_a_step_run_for_each_item_takes_the_latest_record(self):
        once = f'- {READ_IT} for the epic.'
        each = f'- For each criterion, {TICK} with the {NAMED} that read provided, and {SAVE_IT} with the epic body.'
        self.assertEqual(stale_derivations(procedure(once, each)), [each[2:]])
        self.assertEqual(stale_derivations(procedure(
            once, f'- For each criterion, {TICK} with the {LAST}, and {SAVE_IT} with the epic body.')), [])
        self.assertEqual(stale_derivations(procedure(once, each.replace('For each criterion, ', ''))), [])

    def test_a_later_run_follows_the_saves_of_the_run_before_it(self):
        derive, save = f'- {SYNC_EPIC} for the current epic.', f'- {SAVE_IT} with the retained epic body.'
        self.assertEqual(stale_derivations(procedure(derive, save)), [])
        self.assertEqual(stale_derivations(procedure(derive, save), runs=2), [derive[2:]])
        self.assertEqual(stale_derivations(procedure(f'- {SYNC_EPIC} for the {LAST}.', save), runs=2), [])

    def test_plan_gap_task_takes_the_record_a_save_before_it_provided(self):
        gap = '- [Plan Gap Task](../artifacts/epic-issue-body.md#plan-gap-task) for the delivered row.'
        self.assertEqual(stale_derivations(procedure(f'- {SAVE_IT} with the epic body.', gap)), [gap[2:]])

    def test_only_a_read_of_the_saved_kind_makes_its_record_current(self):
        save, derive = f'- {SAVE_IT} with the epic body.', f'- {SYNC_EPIC} again for the epic.'
        for read in ('for its discussion.', 'for the task issue.', "for the proposal the initiative's References name.",
                     'for the initiative.', 'for the task issues under the epic.', "for the epic's discussion.",
                     'for each missing issue.'):
            with self.subTest(read=read):
                self.assertEqual(stale_derivations(procedure(save, f'- {READ_IT} {read}', derive)), [derive[2:]])
        for read in ('for the epic.', "for the initiative's body and every epic's body.", 'for each issue.',
                     'for the saved issue.', 'for its epic.', 'for epic #943.'):
            with self.subTest(read=read):
                self.assertEqual(stale_derivations(procedure(save, f'- {READ_IT} {read}', derive)), [])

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
            f'- {SAVE_IT} with the epic body.', f'- {READ_IT} for the epic.', derive)), [])
        self.assertEqual(stale_derivations(procedure(
            f'- {SAVE_IT} with the epic body.', f'- {SYNC_EPIC} again with the saved epic.')), [])

    def test_a_named_derivation_leaves_each_later_one_to_name_its_own(self):
        save, read = f'- {SAVE_IT} with the epic body.', f'- {READ_IT} for the epic.'
        named = f'- {SYNC_EPIC} again with the {NAMED} that save provided.'
        unnamed = f'- {SYNC_EPIC} again for the epic.'
        self.assertEqual(stale_derivations(procedure(save, named, unnamed)), [unnamed[2:]])
        self.assertEqual(stale_derivations(procedure(save, named, read, unnamed)), [])

    def test_a_named_record_of_a_saved_kind_is_the_latest(self):
        save, read = f'- {SAVE_IT} with the epic body.', f'- {READ_IT} for the epic.'
        for record in ('[Fetch](#2-fetch) provided', 'the survey read', 'the caller read before its first run'):
            derive = f'- {SYNC_EPIC} for the {NAMED} {record}.'
            with self.subTest(record=record):
                self.assertEqual(stale_derivations(procedure(read, derive, save)), [derive[2:]])
                self.assertEqual(stale_derivations(procedure(derive, save), runs=2), [derive[2:]])
                self.assertEqual(stale_derivations(procedure(read, derive)), [])
        for before, record in ((save, 'that save provided'), (read, 'that read provided'),
                               (save, 'its Normalized save provided'), (read, "the epic's last save or read provided")):
            with self.subTest(record=record):
                self.assertEqual(stale_derivations(procedure(
                    before, f'- {SYNC_EPIC} for the {NAMED} {record}.', save)), [])
        after = f'- {TICK} with the {NAMED} that read provided.'
        self.assertEqual(stale_derivations(procedure(read, f'- {SYNC_EPIC} for the epic.', after, save)), [after[2:]])

    def test_a_record_named_by_its_event_follows_that_event(self):
        save, read = f'- {SAVE_IT} with the epic body.', f'- {READ_IT} for the epic.'
        for before, record in (((read, save), 'that read provided'), ((save, read), 'that save provided'),
                               ((read, save), 'each earlier read provided'), ((save,), 'each earlier save provided')):
            derive = f'- {SYNC_EPIC} again with the {NAMED} {record}.'
            with self.subTest(record=record, before=len(before)):
                self.assertEqual(stale_derivations(procedure(*before, derive, save)), [derive[2:]])

    def test_a_derivation_after_an_unsaved_change_takes_that_body(self):
        read, save = f'- {READ_IT} for the epic.', f'- {SAVE_IT} with the retained epic body.'
        populate = f'- [Populate](../artifacts/epic-issue-body.md#populate-epic-issue-body) with the {LAST}.'
        dropped = f'- {SYNC_EPIC} again for the {LAST}.'
        taken = f'- {SYNC_EPIC} again for the populated body, derived from the {LAST}.'
        tick = f'- {TICK} for the verified ids, the {LAST}.'
        self.assertEqual(stale_derivations(procedure(read, populate, dropped, save)), [dropped[2:]])
        self.assertEqual(stale_derivations(procedure(read, populate, taken, save)), [])
        self.assertEqual(stale_derivations(procedure(read, taken.replace('again', 'first'), tick, save)), [tick[2:]])
        self.assertEqual(stale_derivations(procedure(read, populate, save, read, dropped, save)), [])
        evidence = f'- [Read](../artifacts/delivery-evidence.md#read-delivery-evidence) with the {LAST}.'
        gap = f'- [Plan Gap Task](../artifacts/epic-issue-body.md#plan-gap-task) using the {LAST}.'
        self.assertEqual(stale_derivations(procedure(read, populate, evidence, gap)), [])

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


class ProvidedRecords(unittest.TestCase):
    def test_no_step_reads_an_epic_after_a_call_that_provides_its_saved_record(self):
        for path in (ALIGN, SYNC):
            with self.subTest(mode=path.name):
                self.assertEqual(repeated_reads(path.read_text()), [])

    def test_a_read_after_a_providing_call_is_refused(self):
        for target in PROVIDES:
            provide = f'- {call(target)} with the {LAST}.'
            for read in (f'- {READ_IT} for the epic.', f'- {READ_IT} for each epic whose body that step saved.',
                         f'- {READ_IT} for its epic.', f'- {READ_IT} for epic #943.',
                         f'- {READ_IT} for each issue.', '- Fetch the saved epic.', '- When it returns, fetch the saved body.'):
                with self.subTest(call=target, read=read):
                    self.assertEqual(repeated_reads(procedure(provide, read)), [read[2:]])
                    self.assertEqual(repeated_reads(procedure(provide, '- Report the result.', read)), [read[2:]])
            for read in (f'- {READ_IT} for its discussion.', f'- {READ_IT} for the initiative.',
                         f'- {READ_IT} for the task issues under the epic.'):
                with self.subTest(call=target, read=read):
                    self.assertEqual(repeated_reads(procedure(provide, read)), [])

    def test_a_read_after_the_record_is_taken_is_a_new_read(self):
        provide = f'- {call(PLAN_GAP)} with the {LAST}.'
        read = f'- {READ_IT} for the epic.'
        self.assertEqual(repeated_reads(procedure(provide, f'- {SYNC_EPIC} again with the {LAST}.', read)), [])
        self.assertEqual(repeated_reads(procedure(provide, read, read)), [read[2:]])

    def test_only_a_call_that_provides_the_record_makes_a_read_a_repeat(self):
        read = f'- {READ_IT} for the epic.'
        self.assertEqual(repeated_reads(procedure(f'- {SAVE_IT} with the epic body.', read)), [])
        self.assertEqual(repeated_reads(procedure(
            '- For a hot-fix:', '  - Follow [Issue Delivery](issue-delivery.md) for the hot-fix.', read)), [])


class CurrentEvidence(unittest.TestCase):
    def test_no_re_derivation_takes_evidence_an_earlier_step_provided(self):
        for path in (ALIGN, SYNC):
            with self.subTest(mode=path.name):
                self.assertEqual(earlier_evidence(path.read_text()), [])

    def test_evidence_named_by_the_step_that_provided_it_is_refused(self):
        for source in ('[Fetch](#2-fetch)', 'step 2',
                       '[Read Delivery Evidence](../artifacts/delivery-evidence.md#read-delivery-evidence)'):
            early = (f'- {SYNC_EPIC} again for the {LAST}, with the pull request records and issue-link snapshot '
                     f'{source} provided and the fetched epic bases.')
            with self.subTest(source=source):
                self.assertEqual(earlier_evidence(procedure(early)), [early[2:]])
        self.assertEqual(earlier_evidence(procedure(
            f'- {SYNC_EPIC} again for the {LAST}, linking every match from [Match](#4-match), with the current '
            'pull request records and issue-link snapshot.')), [])
        self.assertEqual(earlier_evidence(procedure(
            f'- {SYNC_EPIC} again for the {LAST}, with the pull request records the refetch before provided.')), [])
