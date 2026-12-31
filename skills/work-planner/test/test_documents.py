"""The installed prose API exposes complete inputs and directed reading paths, Work Priority, Proposal and Test Plan
each define what every other file reaching it links, Proposals Board alone selects and creates the proposals
board, every document naming a config/ declaration reads it on the tooling branch, each call of Produce Agent
Review names its checkout and record folder, Repository Labels names the source of a required label's colour
and description, and Align mode settles each delivery finding Sync Epic reports, each disposition stated once, with
early ticks settled last and every Sync Epic call of Align and Sync mode linking the epic's Delivery Matches, and
every Sync Epic call names the pull request records and issue-link snapshot the sync requires, which a delivery
session reads before its own."""
import json
import re
import tempfile
import sys
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'scripts'))
import check_skill_files as checker
from test_kind_operations import CALL, KIND, registration, registration_lines, selections


def executable_scripts(paths):
    """Scripts in cited operations selected by the installed declaration."""
    _, called = checker.citations(paths)
    run = set()
    for path in paths:
        lines, fenced, headings = checker.scan(path)
        entry = checker.contract(path, {})
        if not entry or entry.get('commands') not in ('html', 'span'):
            continue
        for start, level, title in checker.specifications(lines, headings, entry):
            end = checker.heading_end(headings, start, level, len(lines))
            if not checker.in_step(headings, start) and not called.get(path, {}).get(checker.anchor_of(title)):
                continue
            blocks = checker.scan_blocks(lines)
            ranges = ((index, index) for index in blocks.spans) if entry['commands'] == 'span' else blocks.invocations
            for first, last in ranges:
                if not (start < first <= last < end):
                    continue
                for line in lines[first:last + 1]:
                    run.update(re.findall(r'skills/work-planner/scripts/([\w-]+)\.py', line))
    return run


def registered_operations():
    """Each operation Work Kind's Registration reaches, by artifact and anchor, with its references.
    A kind's operation is referenced by its registration line and each general line applying the Work Kind
    operation that dispatches to it; a Work Kind operation, by each registration line naming its interface."""
    numbers = registration_lines()
    selected = {}
    for artifacts in registration().values():
        for path, title, links in artifacts:
            number = next(number for number, line in numbers.items()
                          if line.lstrip().startswith(f'- [{title}]({Path(path).name})'))
            site = f'artifacts/work-kind.md:{number}'
            for name, target in links:
                file, _, anchor = target.partition('#')
                selected.setdefault(((ROOT / file).resolve(), anchor), []).extend(
                    [site] + [where for where, _ in selections(name)])
                selected.setdefault((KIND.resolve(), checker.anchor_of(name)), []).append(site)
    return selected


class DocumentInterfaces(unittest.TestCase):
    def test_artifact_operations_have_multiple_linked_references(self):
        paths = sorted(path for path in ROOT.rglob('*.md') if 'test' not in path.relative_to(ROOT).parts)
        references = {}
        for path in paths:
            lines, fenced, headings = checker.scan(path)
            if path.parent.name != 'artifacts':
                continue
            section = next((i for i, depth, title in headings
                            if depth == 2 and title == 'Operations'), None)
            if section is None:
                continue
            end = checker.heading_end(headings, section, 2, len(lines))
            # A command specification keeps its subject's file whatever runs it.
            held = {start for start, _, _ in checker.specifications(lines, headings, checker.contract(path, {}))}
            for start, depth, title in headings:
                if section < start < end and depth == 3 and start not in held:
                    references[(path.resolve(), checker.anchor_of(title))] = []
        for path in paths:
            lines, fenced, _ = checker.scan(path)
            for index, target in checker.targets(path, lines, fenced):
                name, _, fragment = target.partition('#')
                destination = (path.parent / name).resolve() if name else path.resolve()
                key = destination, checker.anchor_of(fragment)
                if key in references:
                    references[key].append(f'{path.relative_to(ROOT)}:{index + 1}')
        for key, sites in registered_operations().items():
            if key in references:
                references[key].extend(sites)
        self.assertTrue(references)
        for (path, operation), sites in references.items():
            with self.subTest(file=path.name, operation=operation):
                self.assertGreaterEqual(len(sites), 2,
                                        f'one linked use belongs in its caller: {sites}')

    def test_calls_go_down_the_layer_stack(self):
        """A mode aggregates protocol calls as an application calls services,
        so a call reaches the layer below it. A protocol that runs a mode, or
        an artifact that names either, inverts that and the lifecycle of one
        user goal becomes a step of the change it was meant to coordinate."""
        below = {'modes': ('modes', 'protocols', 'artifacts'),
                 'protocols': ('protocols', 'artifacts'),
                 'artifacts': ('artifacts',)}
        for folder, reachable in below.items():
            for path in sorted((ROOT / folder).glob('*.md')):
                lines, fenced, _ = checker.scan(path)
                for _, target in checker.targets(path, lines, fenced):
                    name = target.partition('#')[0]
                    if not name:
                        continue
                    destination = (path.parent / name).resolve()
                    if destination.parent.name not in below:
                        continue
                    with self.subTest(file=path.name, target=target):
                        self.assertIn(destination.parent.name, reachable)

    def test_artifact_operations_bind_arguments_at_their_use_and_consecutive_steps(self):
        for path in sorted((ROOT / 'artifacts').glob('*.md')):
            lines, fenced, headings = checker.scan(path)
            payload = checker.scan_blocks(lines).spans
            entry = checker.contract(path, {})
            self.assertEqual(entry.get('steps'), 'headings')
            held = checker.specification_spans(lines, headings, entry)
            section = None
            for position, (start, level, title) in enumerate(headings):
                if level == 2:
                    section = title
                if section != entry['procedures'] or level != 3 or start in held:
                    continue
                with self.subTest(file=path.name, operation=title):
                    end = next((i for i, depth, _ in headings[position + 1:] if depth <= 3), len(lines))
                    body = [lines[i] for i in range(start + 1, end)
                            if not fenced[i] and i not in payload and i not in held]
                    steps = [(i, name) for i, depth, name in headings
                             if start < i < end and depth == 4 and checker.HEADING_STEP.match(name)]
                    self.assertGreaterEqual(len(title.split()), 2)
                    self.assertTrue(steps, 'operation exposes no heading steps')
                    numbers = [int(checker.HEADING_STEP.match(name)[1]) for _, name in steps]
                    self.assertEqual(numbers, list(range(1, len(numbers) + 1)))
                    self.assertFalse(any(re.match(r'^\d+\. ', line) for line in body))
                    self.assertFalse(any(re.match(r'^\*\*(?:Inputs|Outputs):', line) for line in body))
                    self.assertFalse(any(i in payload and i not in held for i in range(start + 1, end)),
                                     'a command belongs to a specification in its running step')
                    self.assertFalse(any(re.match(r'^(?:\d+\. |\- )\*\*', line) for line in body))
                    self.assertFalse(any(line.startswith(('Result:', '**Result:')) for line in body))

    def test_references_cannot_route_to_modes_or_artifacts(self):
        for path in (ROOT / 'references').glob('*.md'):
            lines, fenced, _ = checker.scan(path)
            for _, target in checker.targets(path, lines, fenced):
                name = target.partition('#')[0]
                self.assertNotIn((path.parent / name).resolve().parent.name,
                                 ('modes', 'artifacts', 'protocols'))

    def test_link_text_names_no_dissolved_document(self):
        """Link text naming a document outlives the document. `Work Breakdown
        Guide` survived the reference it named by a year, on an anchor that
        pointed at neither rule its sentences invoked."""
        nouns = ('guide', 'manual', 'handbook', 'specification')
        titles = set()
        for folder in ('modes', 'artifacts', 'protocols', 'references'):
            for path in (ROOT / folder).glob('*.md'):
                for _, _, title in checker.scan(path)[2]:
                    titles.add(title.strip().lower().replace('*', ''))
        for folder in ('modes', 'artifacts', 'protocols', 'references'):
            for path in sorted((ROOT / folder).glob('*.md')):
                for text in re.findall(r'\[([^\]]+)\]\([^)\s]*#[a-z0-9-]+\)',
                                       path.read_text()):
                    if text.strip().lower().endswith(nouns):
                        with self.subTest(file=path.name, text=text):
                            self.assertIn(text.strip().lower(), titles)

    def test_every_operation_and_protocol_is_reached(self):
        """An operation exists because a procedure calls it. Splitting one
        document into many invents surface on the way, so the orphan is the
        thing to look for, not only the dropped link."""
        folders = ('modes', 'artifacts', 'protocols', 'references')
        cited, operations, protocols = set(), {}, set()
        for name in ('SKILL.md', 'guidelines.md'):
            cited |= set(checker.LINK.findall((ROOT / name).read_text()))
        cited |= {f'{path.relative_to(ROOT)}#{anchor}' for path, anchor in registered_operations()}
        for folder in folders:
            for path in sorted((ROOT / folder).glob('*.md')):
                cited |= set(checker.LINK.findall(path.read_text()))
                if folder == 'protocols':
                    protocols.add(path.name)
                section = None
                for _, level, title in checker.scan(path)[2]:
                    if level == 2:
                        section = title
                    elif level == 3 and section == 'Operations':
                        operations[checker.anchor_of(title)] = f'{folder}/{path.name}'
        fragments = {t.rpartition('#')[2] for t in cited if '#' in t}
        files = {t.rpartition('/')[2] for t in cited}
        for anchor, where in sorted(operations.items()):
            with self.subTest(operation=anchor, file=where):
                self.assertIn(anchor, fragments)
        for name in sorted(protocols):
            with self.subTest(protocol=name):
                self.assertIn(name, files)

    def test_every_script_is_run_by_a_cited_command(self):
        """Scripts are invoked by cited executable sections or imported by
        scripts invoked there, a script importing through import_module each
        script it names as a string. Literal specimens supply no executable reach."""
        paths = sorted(ROOT.rglob('*.md'))
        run = executable_scripts(paths)
        self.assertTrue(run, "installed declarations expose no script invocation")
        scripts = {path.stem: path.read_text() for path in (ROOT / 'scripts').glob('*.py')}
        grown = True
        while grown:
            imported = {name for name, text in scripts.items() if any(
                re.search(rf'^(?:import|from) {re.escape(name)}\b', scripts[user], re.MULTILINE)
                for user in run if user in scripts)}
            imported |= {name for name in scripts for user in run if user in scripts
                         and 'import_module' in scripts[user]
                         and re.search(rf"""['"]{re.escape(name)}['"]""", scripts[user])}
            grown = not imported <= run
            run |= imported
        for name in sorted(scripts):
            with self.subTest(script=name):
                self.assertIn(name, run)

    def test_script_reach_requires_the_installed_command_declaration(self):
        paths = sorted(ROOT.rglob('*.md'))
        self.assertIn('sync', executable_scripts(paths))
        installed = checker.contract

        def without_html(path, cache):
            entry = dict(installed(path, cache) or {})
            entry.pop('commands', None)
            return entry

        with mock.patch.object(checker, 'contract', side_effect=without_html):
            self.assertFalse(executable_scripts(paths))

    def test_script_reach_excludes_specimens_and_unexecuted_blocks(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory)
            (fixture / 'guidelines.md').write_text(
                '# Guidelines\n\n## Sections\n\n| Option | artifacts |\n| --- | --- |\n'
                '| sections | Operations, Fields |\n| procedures | Operations |\n'
                '| steps | headings |\n| commands | html |\n')
            path = fixture / 'artifacts/control.md'
            path.parent.mkdir()
            path.write_text("""# Script Evidence

## Operations

### Inspect Selected Tool

#### 1. Invoke Selected Tool

Run [Run Selected Tool](#run-selected-tool).

##### Run Selected Tool

<big><pre>python3 skills/work-planner/scripts/live.py</pre></big>

````markdown
<big><pre>python3 skills/work-planner/scripts/literal.py</pre></big>
````

## Fields

### Example

<big><pre>python3 skills/work-planner/scripts/unexecuted.py</pre></big>
""")
            self.assertEqual(executable_scripts([path]), {'live'})

    def test_protocols_are_entered_whole(self):
        """A protocol is one coordinated sequence, so a caller runs the file
        rather than reaching into a step of it."""
        for folder in ('modes', 'protocols'):
            for path in sorted((ROOT / folder).glob('*.md')):
                lines, fenced, _ = checker.scan(path)
                for _, target in checker.targets(path, lines, fenced):
                    name, _, fragment = target.partition('#')
                    if not name:
                        continue
                    destination = (path.parent / name).resolve()
                    if destination.parent.name == 'protocols' and destination != path:
                        with self.subTest(file=path.name, target=target):
                            self.assertEqual(fragment, '')


SYNC_EPIC_CALL = re.compile(
    r'(?:^\s*(?:-\s+)?|[,:;.!?]\s+|\b(?:then|and|or)\s+)\[Sync Epic\]\(')


# The field links naming the inputs an initiative branch is read from.
INITIATIVE_FIELDS = ('#initiative-record', '#pull-request-records')
# A call scoped to a hot-fix or a task issue reaches no initiative, so it names no initiative input.
NO_INITIATIVE = re.compile(r'\bfor (?:the|a|an eligible) (?:hot-fix|task issue)\b')


def callables():
    """Each operation, command and field of an artifact by (file, anchor), and each protocol by (file, ''),
    with its path and its numbered body lines."""
    found = {}
    for path in sorted(ROOT.rglob('*.md')):
        rel = path.relative_to(ROOT)
        if 'test' in rel.parts:
            continue
        lines, _, headings = checker.scan(path)
        if rel.parts[0] == 'protocols':
            found[(path.name, '')] = (path, list(enumerate(lines)))
        elif rel.parts[0] == 'artifacts':
            for start, level, title in headings:
                if level == 3:
                    end = checker.heading_end(headings, start, 3, len(lines))
                    found[(path.name, checker.anchor_of(title))] = (path, [(i, lines[i]) for i in range(start + 1, end)])
    return found


def calls(path, line):
    """The (file, anchor) each call link on a line reaches."""
    for _, target in CALL.findall(line):
        file, _, anchor = target.partition('#')
        yield Path(file).name if file else path.name, anchor


def initiative_inputs():
    """The inputs each callable needs, derived from the documents: a command block running sync.py for an epic
    needs the initiative record and one for an initiative its pull request records. Branch operations reading
    their merge target need the initiative record. Callers pass the inputs their operations need."""
    found = callables()
    needs = {}
    for key, (path, body) in found.items():
        text = '\n'.join(line for _, line in body)
        reads_merge_target = key[0] == 'delivery-branches.md' and 'merge target' in text and '](#initiative-record)' in text
        if "sync.py '[<epic-json-file>]" in text or reads_merge_target:
            needs.setdefault(key, set()).add('#initiative-record')
        if "sync.py '[<initiative-json-file>]" in text:
            needs.setdefault(key, set()).add('#pull-request-records')
    changed = True
    while changed:
        changed = False
        for key, (path, body) in found.items():
            for _, line in body:
                for target in calls(path, line):
                    if target != key and target in needs and not needs[target] <= needs.get(key, set()):
                        needs.setdefault(key, set()).update(needs[target])
                        changed = True
    return needs


class InitiativeInputs(unittest.TestCase):
    """An epic sync reads its bases against the initiative's declared branches, and an initiative sync its
    initiative review among its pull requests, so every command block running sync.py for either passes the
    input, and every call reaching one, directly or through any operation or protocol, names it."""

    def documents(self):
        return [path for path in sorted(ROOT.rglob('*.md')) if 'test' not in path.relative_to(ROOT).parts]

    def test_every_sync_command_block_passes_the_input(self):
        found = 0
        for path in self.documents():
            lines = checker.scan(path)[0]
            for first, block in checker.scan_blocks(lines).spans.items():
                if 'scripts/sync.py' not in block:
                    continue
                where = f'{path.relative_to(ROOT)}:{first + 1}'
                with self.subTest(block=where):
                    if "sync.py '[<epic-json-file>]" in block:
                        found += 1
                        self.assertIn('--initiative', block)
                    elif "sync.py '[<initiative-json-file>]" in block:
                        found += 1
                        self.assertIn('--prs', block)
        self.assertGreaterEqual(found, 2)

    def test_the_inputs_reach_through_every_intermediate(self):
        needs = initiative_inputs()
        for key in (('acceptance-criteria.md', 'tick-verified-criteria'), ('task-merge.md', ''),
                    ('delivery-branches.md', 'update-epic-base'), ('task-pull-request-merge.md', '')):
            with self.subTest(callable=key):
                self.assertIn(key, needs)

    def test_every_call_names_the_input(self):
        """Work Kind's Registration declares which operations a kind supplies and calls none of them."""
        needs = initiative_inputs()
        declared = {number - 1 for number in registration_lines()}
        for path in self.documents():
            lines, fenced, _ = checker.scan(path)
            for index, line in enumerate(lines):
                if fenced[index] or NO_INITIATIVE.search(line) or (path == KIND and index in declared):
                    continue
                for target in calls(path, line):
                    if target in needs:
                        with self.subTest(call=f'{path.relative_to(ROOT)}:{index + 1}', target=target):
                            self.assertTrue(any(field in line for field in needs[target]), line)


class EpicDeliveryCallers(unittest.TestCase):
    """Sync Epic reads the long-lived branch names at the epic's bases, so a
    call to Sync Epic without them never reports an epic closable."""

    def calls(self):
        found = []
        for path in sorted(ROOT.rglob('*.md')):
            lines, fenced, headings = checker.scan(path)
            steps = checker.procedure_spans(lines, fenced, headings, checker.contract(path, {}))
            payload = checker.scan_blocks(lines).spans
            for index, line in enumerate(lines):
                if index in steps and not fenced[index] and index not in payload and SYNC_EPIC_CALL.search(line):
                    found.append((f'{path.relative_to(ROOT)}:{index + 1}', line))
        return found

    def test_sync_epic_calls_pass_the_epic_bases(self):
        calls = self.calls()
        callers = {where.partition(':')[0] for where, _ in calls}
        self.assertTrue({'modes/deliver-mode.md', 'modes/sync-mode.md',
                         'modes/align-mode.md', 'protocols/review-pull-request.md',
                         'protocols/task-merge.md', 'protocols/issue-delivery.md',
                         'artifacts/epic-issue-body.md'} <= callers)
        for where, line in calls:
            with self.subTest(call=where):
                self.assertIn('epic bases', checker.LINK.sub(lambda match: match[0][1:match[0].index(']')], line).lower())
                self.assertIn('epic-issue-body.md#initiative-record', line)

    def test_initiative_syncs_pass_the_pull_request_records(self):
        """Sync Initiative reads an initiative review among its pull requests, so every call supplies them."""
        found = []
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts:
                continue
            for number, line in enumerate(path.read_text().splitlines(), 1):
                if any(name == 'Sync Initiative' for name, _ in CALL.findall(line)):
                    found.append((f'{path.relative_to(ROOT)}:{number}', line))
        self.assertTrue(found)
        for where, line in found:
            with self.subTest(call=where):
                self.assertIn('initiative-issue-body.md#pull-request-records', line)

    def test_sync_epic_takes_the_epic_bases(self):
        path = ROOT / 'artifacts' / 'epic-issue-body.md'
        lines, _, headings = checker.scan(path)
        start = next(i for i, level, title in headings
                     if level == 3 and checker.anchor_of(title) == 'sync-epic')
        end = checker.heading_end(headings, start, 3, len(lines))
        section = '\n'.join(lines[start + 1:end])
        for target in checker.LINK.findall(section):
            if target.startswith('#') and checker.field_contract(path, target, 'Fields'):
                contract_start = next(i for i, level, title in headings
                                      if level == 3 and checker.anchor_of(title) == target[1:])
                contract_end = checker.heading_end(headings, contract_start, 3, len(lines))
                section += '\n' + '\n'.join(lines[contract_start + 1:contract_end])
        self.assertIn('epic bases', section)
        self.assertIn('`--revision`', section)

    def test_a_report_of_the_operation_is_not_a_call(self):
        self.assertIsNone(SYNC_EPIC_CALL.search(
            'When [Sync Epic](x.md) reports an epic base unmerged'))
        self.assertIsNone(SYNC_EPIC_CALL.search(
            'When the preceding Sync Epic call reports a row done'))
        for verb in ('Run', 'Reapply', 'Repeat', 'Repeating'):
            self.assertIsNone(SYNC_EPIC_CALL.search(
                f'{verb} [Sync Epic](x.md) with the saved epic.'))
        self.assertIsNotNone(SYNC_EPIC_CALL.search(
            '[Sync Epic](x.md) with the saved epic bases.'))


WORK_PRIORITY = ROOT / 'artifacts' / 'work-priority.md'
# Each Work Priority field, with a statement only its definition makes.
PRIORITY_DEFINITIONS = {
    'Priority Label': 'count as the larger number',
    'Priority Sets': 'A parallel work map is',
    'Epic Priority': 'Equal priorities identify epics',
    'Execution Order': 'Equally ranked initiatives',
}
# The defined name Execution Order, in its capitals: in lower case the phrase also names the order
# of a body's checks or of its Depends on cells.
PRIORITY_TERMS = re.compile(r'(?i:priority labels?|parallel work map|priority sets?\b|epic priority)|Execution Order')


class WorkPriorityHome(unittest.TestCase):
    """Work Priority alone defines Priority Label, Priority Sets, Epic Priority and Execution Order,
    and every other file naming one links it."""

    def documents(self):
        return sorted(path for path in ROOT.rglob('*.md')
                      if 'test' not in path.relative_to(ROOT).parts and path != WORK_PRIORITY)

    def test_work_priority_holds_each_definition_as_a_field(self):
        lines, _, headings = checker.scan(WORK_PRIORITY)
        fields = next(i for i, depth, title in headings if depth == 2 and title == 'Fields')
        end = checker.heading_end(headings, fields, 2, len(lines))
        held = {title for i, depth, title in headings if depth == 3 and fields < i < end}
        self.assertLessEqual(set(PRIORITY_DEFINITIONS), held)
        text = WORK_PRIORITY.read_text()
        for name, statement in PRIORITY_DEFINITIONS.items():
            with self.subTest(definition=name):
                self.assertIn(statement, text)

    def test_no_other_file_heads_or_restates_a_definition(self):
        for path in self.documents():
            text = path.read_text()
            titles = {title for _, _, title in checker.scan(path)[2]}
            for name, statement in PRIORITY_DEFINITIONS.items():
                with self.subTest(file=str(path.relative_to(ROOT)), definition=name):
                    self.assertNotIn(name, titles)
                    self.assertNotIn(statement, text)

    def test_every_file_naming_a_definition_links_work_priority(self):
        """The entry point's mode list names requests, and its links reach modes, so it is the one
        file that names a definition unlinked."""
        for path in self.documents():
            if path == ROOT / 'SKILL.md':
                continue
            lines, fenced, _ = checker.scan(path)
            if not any(PRIORITY_TERMS.search(line) for index, line in enumerate(lines) if index not in fenced):
                continue
            linked = {(path.parent / target.partition('#')[0]).resolve()
                      for _, target in checker.targets(path, lines, fenced)}
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertIn(WORK_PRIORITY.resolve(), linked)


PROPOSAL = ROOT / 'artifacts' / 'proposal.md'
PROPOSAL_STATUSES = ('Suggested', 'Considering', 'Approved', 'Held', 'Declined')
# A file reaches the proposal statuses when it names a status on a line naming a proposal: Held and Approved also
# name a held plan change and an approved merge.
PROPOSAL_STATUS = re.compile(r'\b(?:' + '|'.join(PROPOSAL_STATUSES) + r')\b')


def reaches_proposal_status(line):
    """Whether a line names a proposal status beside a proposal."""
    return bool(PROPOSAL_STATUS.search(line) and re.search(r'(?i)\bproposal', line))


class ProposalHome(unittest.TestCase):
    """Proposal alone defines the proposal statuses and their assignee rules, and every other file reaching
    them links it."""

    def documents(self):
        return sorted(path for path in ROOT.rglob('*.md')
                      if 'test' not in path.relative_to(ROOT).parts and path != PROPOSAL)

    def test_proposal_status_defines_each_status_and_its_assignee(self):
        lines, _, headings = checker.scan(PROPOSAL)
        start = next(i for i, depth, title in headings if depth == 3 and title == 'Proposal Status')
        body = '\n'.join(lines[start + 1:checker.heading_end(headings, start, 3, len(lines))])
        for status in PROPOSAL_STATUSES:
            with self.subTest(status=status):
                self.assertRegex(body, rf'- \*\*{status}\.\*\*\n  .*assignee')

    def test_no_other_file_defines_a_status(self):
        for path in self.documents():
            text = path.read_text()
            titles = {title for _, _, title in checker.scan(path)[2]}
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertFalse({'Proposals', 'Proposal Status'} & titles)
                for status in PROPOSAL_STATUSES:
                    self.assertNotIn(f'**{status}.**', text)

    def test_every_file_reaching_the_statuses_links_proposal(self):
        reaching = []
        for path in self.documents():
            lines, fenced, _ = checker.scan(path)
            if not any(reaches_proposal_status(line) for index, line in enumerate(lines) if not fenced[index]):
                continue
            reaching.append(str(path.relative_to(ROOT)))
            linked = {(path.parent / target.partition('#')[0]).resolve()
                      for _, target in checker.targets(path, lines, fenced)}
            with self.subTest(file=reaching[-1]):
                self.assertIn(PROPOSAL.resolve(), linked)
        self.assertLessEqual({'modes/propose-mode.md', 'modes/plan-mode.md'}, set(reaching))

    def test_the_search_recognises_a_proposal_status_and_skips_other_uses(self):
        for line in ('names an [Approved](x.md) proposal', 'A new proposal lands at Suggested'):
            with self.subTest(line=line):
                self.assertTrue(reaches_proposal_status(line))
        for line in ('settled as [Held Change](x.md) states', '#### 2. Merge Approved Delivery',
                     'raises one proposal on the proposals board'):
            with self.subTest(line=line):
                self.assertFalse(reaches_proposal_status(line))


TEST_PLAN = ROOT / 'artifacts' / 'test-plan.md'
# Each Test Plan rule, as the field defining it, with a statement only that definition makes.
TEST_PLAN_DEFINITIONS = {
    'Plan Table': 'with columns Test, Description, Coverage and Pass',
    'Plan Columns': 'Pass is empty while a check awaits a result',
    'Result Evidence': 'using the result as link text',
    'Passed Plan': 'The test plan has passed when',
}
TEST_PLAN_TERM = re.compile(r'(?i)\btest[ -]plan\b')


class TestPlanHome(unittest.TestCase):
    """Test Plan alone defines the plan's table, its columns, its result evidence and when it has passed, and every
    other file naming a test plan links it."""

    def documents(self):
        return sorted(path for path in ROOT.rglob('*.md')
                      if 'test' not in path.relative_to(ROOT).parts and path != TEST_PLAN)

    def test_test_plan_holds_each_definition_as_a_field(self):
        lines, _, headings = checker.scan(TEST_PLAN)
        fields = next(i for i, depth, title in headings if depth == 2 and title == 'Fields')
        end = checker.heading_end(headings, fields, 2, len(lines))
        for name, statement in TEST_PLAN_DEFINITIONS.items():
            start = next((i for i, depth, title in headings if depth == 3 and title == name and fields < i < end), None)
            with self.subTest(definition=name):
                self.assertIsNotNone(start)
                self.assertIn(statement, '\n'.join(lines[start + 1:checker.heading_end(headings, start, 3, end)]))

    def test_no_other_file_heads_or_restates_a_definition(self):
        for path in self.documents():
            text = path.read_text()
            titles = {title for _, _, title in checker.scan(path)[2]}
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertFalse(({'Test Plan'} | set(TEST_PLAN_DEFINITIONS)) & titles)
                for statement in TEST_PLAN_DEFINITIONS.values():
                    self.assertNotIn(statement, text)

    def test_every_file_naming_a_test_plan_links_test_plan(self):
        reaching = []
        for path in self.documents():
            lines, fenced, _ = checker.scan(path)
            if not any(TEST_PLAN_TERM.search(line) for index, line in enumerate(lines) if not fenced[index]):
                continue
            reaching.append(str(path.relative_to(ROOT)))
            linked = {(path.parent / target.partition('#')[0]).resolve()
                      for _, target in checker.targets(path, lines, fenced)}
            with self.subTest(file=reaching[-1]):
                self.assertIn(TEST_PLAN.resolve(), linked)
        self.assertLessEqual({'artifacts/pull-request-body.md', 'artifacts/pull-request.md', 'artifacts/delivery-plan.md',
                              'artifacts/epic.md', 'modes/deliver-mode.md', 'modes/align-mode.md',
                              'modes/sync-mode.md'}, set(reaching))


PROPOSALS_BOARD = ROOT / 'artifacts' / 'proposals-board.md'
BOARD_SECTIONS = ('Select Proposals Board', 'Create Proposals Board')


class ProposalsBoardHome(unittest.TestCase):
    """Proposals Board alone selects, finds and creates the proposals board, and the shared Board artifact links
    neither it nor Proposal."""

    def test_proposals_board_holds_its_operations_and_command(self):
        titles = {title for _, depth, title in checker.scan(PROPOSALS_BOARD)[2] if depth >= 3}
        self.assertLessEqual(set(BOARD_SECTIONS), titles)

    def test_no_other_file_holds_them(self):
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts or path == PROPOSALS_BOARD:
                continue
            titles = {title for _, _, title in checker.scan(path)[2]}
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertFalse(set(BOARD_SECTIONS) & titles)

    def test_board_links_neither_proposals_board_nor_proposal(self):
        board = ROOT / 'artifacts' / 'board.md'
        lines, fenced, _ = checker.scan(board)
        linked = {(board.parent / target.partition('#')[0]).resolve()
                  for _, target in checker.targets(board, lines, fenced) if target.partition('#')[0]}
        self.assertFalse({PROPOSALS_BOARD.resolve(), PROPOSAL.resolve()} & linked)
        self.assertNotRegex(board.read_text(), r'\b[Pp]roposals\b')

    def test_every_file_naming_the_proposals_board_links_it(self):
        naming = []
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts or path == PROPOSALS_BOARD:
                continue
            lines, fenced, _ = checker.scan(path)
            if not any('proposals board' in line for index, line in enumerate(lines) if not fenced[index]):
                continue
            naming.append(str(path.relative_to(ROOT)))
            linked = {(path.parent / target.partition('#')[0]).resolve()
                      for _, target in checker.targets(path, lines, fenced)}
            with self.subTest(file=naming[-1]):
                self.assertIn(PROPOSALS_BOARD.resolve(), linked)
        self.assertLessEqual({'SKILL.md', 'modes/propose-mode.md', 'modes/sync-mode.md'}, set(naming))

    def test_each_caller_reaches_the_board_operations_in_proposals_board(self):
        for name, operation in (('modes/plan-mode.md', 'select-proposals-board'),
                                ('modes/propose-mode.md', 'select-proposals-board'),
                                ('modes/propose-mode.md', 'create-proposals-board'),
                                ('modes/sync-mode.md', 'create-proposals-board')):
            with self.subTest(file=name, operation=operation):
                self.assertIn(f'(../artifacts/proposals-board.md#{operation})', (ROOT / name).read_text())


DECLARATIONS = ('config/branches', 'config/required-criteria.json')
REMOTE_REVISION = re.compile(r'\borigin/[\w./-]+')
DELIVERY_BRANCHES = ROOT / 'artifacts' / 'delivery-branches.md'


def field(path: Path, title: str) -> str:
    lines, _, headings = checker.scan(path)
    start = next(i for i, level, name in headings if level == 3 and name == title)
    return '\n'.join(lines[start + 1:checker.heading_end(headings, start, 3, len(lines))])


class DeclarationHome(unittest.TestCase):
    """Every config/ declaration is read at the tooling branch, and Tooling Branch alone names its revision."""

    def mentions(self):
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts:
                continue
            for number, line in enumerate(path.read_text().splitlines(), 1):
                if any(declaration in line for declaration in DECLARATIONS):
                    yield f'{path.relative_to(ROOT)}:{number}', line

    def test_every_declaration_is_mentioned(self):
        found = ' '.join(line for _, line in self.mentions())
        for declaration in DECLARATIONS:
            with self.subTest(declaration=declaration):
                self.assertIn(declaration, found)

    def test_every_mention_names_the_tooling_branch_and_no_other_revision(self):
        for where, line in self.mentions():
            with self.subTest(line=where):
                self.assertTrue('tooling branch' in line or line.startswith('- eg '), line)
                self.assertNotIn('--revision', line)
                self.assertNotIn('epic base', line)
                self.assertEqual(REMOTE_REVISION.findall(line), [])

    def test_the_tooling_branch_names_its_one_revision(self):
        revisions = set(REMOTE_REVISION.findall(field(DELIVERY_BRANCHES, 'Tooling Branch')))
        self.assertEqual(revisions, {'origin/workspace'})

    def test_no_other_field_names_the_tooling_branch_remote_head(self):
        holders = [str(path.relative_to(ROOT)) for path in sorted(ROOT.rglob('*.md'))
                   if 'test' not in path.relative_to(ROOT).parts
                   and path != DELIVERY_BRANCHES and 'origin/workspace' in path.read_text()]
        self.assertEqual(holders, [])

    def test_listing_the_branches_takes_no_revision(self):
        section = field(DELIVERY_BRANCHES, 'List Long-Lived Branches')
        self.assertIn('--names', section)
        self.assertNotIn('--revision', section)

    def test_checking_a_body_takes_no_revision(self):
        section = field(ROOT / 'artifacts' / 'issue-body.md', 'Check Body Format')
        self.assertIn('--project', section)
        self.assertNotIn('--revision', section)


INITIATIVE_BODY = ROOT / 'artifacts' / 'initiative-issue-body.md'
INITIATIVE_BRANCH = re.compile(r'(?i)initiative branch')


class EpicStartHome(unittest.TestCase):
    """Epic states when an epic can start, the initiative body its declaration, and Delivery Branches the bases
    an early start carries; each other file naming one links it."""

    EPIC = ROOT / 'artifacts' / 'epic.md'

    def test_the_epic_states_the_rule(self):
        rule = field(self.EPIC, 'Epic Start')
        for part in ('[delivered](#delivered-epic)', '[handed-off](board-queue.md#epic-handoff)',
                     'initiative-issue-body.md#epic-start-declaration', 'agent-review.md#review-record',
                     'Open Questions section is empty', 'delivery-branches.md#merge-target',
                     '- `reviewed` admits', '- `merged` admits', 'agent-review.md#open-finding'):
            self.assertIn(part, rule)

    def test_the_queue_delivery_and_branch_pages_name_it(self):
        artifacts = ROOT / 'artifacts'
        for path, title in ((artifacts / 'delivery-plan.md', 'Report Lines'), (DELIVERY_BRANCHES, 'Epic Bases'),
                            (DELIVERY_BRANCHES, 'Prerequisite Evidence'), (DELIVERY_BRANCHES, 'Prerequisite Heads'),
                            (artifacts / 'pull-request.md', 'Awaited Reviews')):
            with self.subTest(file=path.name, field=title):
                self.assertIn('(epic.md#epic-start)', field(path, title))
        self.assertIn('when an inactive epic can start is [Epic Start](epic.md#epic-start).',
                      (artifacts / 'board-queue.md').read_text())

    def test_no_other_file_states_the_declared_line_or_the_rule(self):
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts or path == INITIATIVE_BODY:
                continue
            with self.subTest(file=str(path.relative_to(ROOT))):
                text = path.read_text()
                self.assertNotRegex(text, 'Epic start: `(?:reviewed|merged)`')
                self.assertNotIn("prerequisite epic that row names is [delivered]", text)

    def test_the_template_carries_the_line(self):
        overview = field(INITIATIVE_BODY, 'Template').split('## Overview', 1)[1].split('## Problem', 1)[0]
        self.assertRegex(overview, r'(?m)^Epic start: `\{\{EPIC_START\}\}`$')


class TaskStartHome(unittest.TestCase):
    """Epic alone states when a task can start; the queue, delivery and branch pages name it."""

    LINK = '(epic.md#task-start)'

    def test_the_epic_states_the_rule(self):
        rule = field(EpicStartHome.EPIC, 'Task Start')
        for part in ('Ready or In Progress', '[Epic Start](#epic-start)', 'Depends on cell',
                     'delivery-branches.md#producer-outputs', 'initiative-issue-body.md#epic-start-declaration',
                     'delivery-branches.md#carried-bases', 'agent-review.md#open-finding'):
            self.assertIn(part, rule)

    def test_the_queue_delivery_and_branch_pages_name_it(self):
        artifacts = ROOT / 'artifacts'
        for path, title in ((artifacts / 'board-queue.md', 'Task Eligibility'),
                            (artifacts / 'delivery-plan.md', 'Report Lines'), (DELIVERY_BRANCHES, 'Producer Outputs'),
                            (DELIVERY_BRANCHES, 'Prerequisite Heads'), (artifacts / 'pull-request.md', 'Awaited Reviews'),
                            (artifacts / 'dependency-graph.md', 'Edges'), (INITIATIVE_BODY, 'Epic Start Declaration')):
            with self.subTest(file=path.name, field=title):
                self.assertIn(self.LINK, field(path, title))

    def test_no_other_file_states_it(self):
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts or path == EpicStartHome.EPIC:
                continue
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertNotRegex(path.read_text(), r'(?:task|row)[^.\n]*(?:is Ready only when[^.\n]*Depends on|starts '
                                                      r'once (?:that|the producing) row is delivered)')


class HeldWorkHome(unittest.TestCase):
    def test_both_readings_of_merged_work_name_one_rule(self):
        for title in ('Producer Outputs', 'Prerequisite Heads'):
            with self.subTest(field=title):
                self.assertIn('(#held-work)', field(DELIVERY_BRANCHES, title))
        self.assertIn('squash merge', field(DELIVERY_BRANCHES, 'Held Work'))


class OpenFindingHome(unittest.TestCase):
    def test_a_finding_on_a_carried_epic_is_published_before_its_fix(self):
        step = field(ROOT / 'artifacts' / 'agent-review.md', 'Produce Agent Review')
        published = step.index('publish the [Open Finding](#open-finding) before its fix')
        for part in ('delivery-branches.md#carried-bases', 'epic.md#task-start', '[Publish Planning Record]',
                     '[Publish Pull Request]'):
            self.assertIn(part, step[published - 120:])
        self.assertLess(published, step.index('Fix every finding on the reviewed branch'))


class InitiativeBranchHome(unittest.TestCase):
    """Delivery Branches defines where the initiative branch lives and the merge target an epic base takes from
    it; the initiative body alone defines its declaration's form and validity; each links the other; and every
    other file naming an initiative branch links its definition."""

    def test_delivery_branches_defines_where_the_branch_lives(self):
        section = field(DELIVERY_BRANCHES, 'Initiative Branches')
        self.assertIn('initiative-issue-body.md#initiative-branch', section)
        self.assertNotIn('`i<initiative-number>/<long-lived branch>`', section)
        self.assertIn('initiative branch', field(DELIVERY_BRANCHES, 'Merge Target'))
        self.assertIn('#merge-target', field(DELIVERY_BRANCHES, 'Epic Bases'))
        self.assertIn('initiative branches', field(DELIVERY_BRANCHES, 'Branches'))

    def test_the_initiative_body_declares_its_form(self):
        template = field(INITIATIVE_BODY, 'Template')
        overview = template.split('## Overview', 1)[1].split('## Problem', 1)[0]
        self.assertRegex(overview, r'(?m)^Branch: `i\{\{NN\}\}/\{\{LONG_LIVED\}\}`$')
        section = field(INITIATIVE_BODY, 'Initiative Branch')
        self.assertIn('`i<initiative-number>/<long-lived branch>`', section)
        self.assertIn('delivery-branches.md#initiative-branches', section)

    def test_no_other_file_states_the_declaration_form(self):
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts or path == INITIATIVE_BODY:
                continue
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertNotIn('i<initiative-number>/<long-lived branch>', path.read_text())

    def test_adoption_is_a_protocol(self):
        """Adopting an initiative branch changes branches and pull requests together, so a protocol owns it
        and Prepare Delivery Bases retargets nothing."""
        self.assertTrue((ROOT / 'protocols' / 'initiative-branch-adoption.md').is_file())
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts:
                continue
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertNotIn('adopt-initiative-branch', path.read_text())
        self.assertNotIn('Retarget', field(DELIVERY_BRANCHES, 'Prepare Delivery Bases'))

    def test_no_other_file_heads_the_definition(self):
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts or path == DELIVERY_BRANCHES:
                continue
            titles = {title for _, _, title in checker.scan(path)[2]}
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertFalse({'Initiative Branches', 'Merge Target'} & titles)

    def test_every_file_naming_an_initiative_branch_links_its_definition(self):
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts or path == DELIVERY_BRANCHES:
                continue
            lines, fenced, _ = checker.scan(path)
            if not any(INITIATIVE_BRANCH.search(line) for index, line in enumerate(lines) if not fenced[index]):
                continue
            linked = {(path.parent / target.partition('#')[0]).resolve()
                      for _, target in checker.targets(path, lines, fenced)}
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertIn(DELIVERY_BRANCHES.resolve(), linked)


# A script's first argument after its path: a subcommand word or the placeholder of the record it reads.
FIRST_ARGUMENT = re.compile(r"""scripts/([\w-]+)\.py["']?\s+(?:'(<[\w-]+>)'|"(<[\w-]+>)"|(<[\w-]+>)|([a-z][\w-]*)\b)""")


def invocation_shapes():
    """Each command specification running a script, by the script and its first argument, as file and title.
    An invocation opening with a flag is told apart by its flags, so it takes no shape here."""
    shapes = {}
    for path in sorted(ROOT.rglob('*.md')):
        if 'test' in path.relative_to(ROOT).parts:
            continue
        lines, _, headings = checker.scan(path)
        for first, block in checker.scan_blocks(lines).spans.items():
            visible = checker.SPAN_ARGUMENT.sub(lambda match: match[1], block)
            match = FIRST_ARGUMENT.search(visible)
            if not match:
                continue
            title = [name for index, _, name in headings if index < first][-1]
            argument = next(group for group in match.groups()[1:] if group)
            shapes.setdefault((match[1], argument), []).append(f'{path.relative_to(ROOT)}#{checker.anchor_of(title)}')
    return shapes


class OneSpecificationPerInvocation(unittest.TestCase):
    """A script run on one record or subcommand has one command specification, which every caller runs."""

    def test_each_invocation_shape_has_one_specification(self):
        shapes = invocation_shapes()
        self.assertIn(('sync', '<epic-json-file>'), shapes)
        self.assertIn(('sync', '<initiative-json-file>'), shapes)
        for shape, homes in sorted(shapes.items()):
            with self.subTest(shape=shape):
                self.assertEqual(len(homes), 1, homes)

    def test_the_epic_sync_is_specified_in_the_epic_body(self):
        self.assertEqual(invocation_shapes()[('sync', '<epic-json-file>')],
                         ['artifacts/epic-issue-body.md#sync-epic'])

    def test_the_shape_reads_a_subcommand_and_a_record(self):
        for text, shape in (("scripts/lane.py\" read 'x'", ('lane', 'read')),
                            ("scripts/sync.py '<epic-json-file>' --fix", ('sync', '<epic-json-file>'))):
            with self.subTest(text=text):
                match = FIRST_ARGUMENT.search(text)
                self.assertEqual((match[1], next(group for group in match.groups()[1:] if group)), shape)
        self.assertIsNone(FIRST_ARGUMENT.search("scripts/deliver.py --epic 'x'"))


def operation_body(path, title):
    """The lines of one level-three section."""
    lines, _, headings = checker.scan(path)
    start = next(index for index, level, name in headings if level == 3 and name == title)
    return '\n'.join(lines[start + 1:checker.heading_end(headings, start, 3, len(lines))])


REVIEW_PULL_REQUEST = '(../protocols/review-pull-request.md)'


class OperationsOwnTheirOutput(unittest.TestCase):
    """Each mode and protocol reaches the output another subject owns through that subject's operation or the
    protocol owning the change, rather than producing it inline."""

    def test_change_overview_applies_the_overview_population(self):
        overview = ROOT / 'artifacts' / 'architecture-overview.md'
        self.assertIn('Populate Architecture Overview', {title for _, level, title in checker.scan(overview)[2]
                                                         if level == 3})
        body = operation_body(overview, 'Populate Architecture Overview')
        self.assertIn('[Template](#template)', body)
        self.assertIn('About two hundred lines', body)
        protocol = (ROOT / 'protocols' / 'change-overview.md').read_text()
        self.assertIn('[Populate Architecture Overview](../artifacts/architecture-overview.md'
                      '#populate-architecture-overview)', protocol)
        for rule in ('architecture-overview.md#template', 'architecture-overview.md#diagrams',
                     'architecture-overview.md#code-references', 'About two hundred lines'):
            with self.subTest(rule=rule):
                self.assertNotIn(rule, protocol)

    def test_sync_mode_follows_issue_delivery_and_review_pull_request(self):
        text = (ROOT / 'modes' / 'sync-mode.md').read_text()
        self.assertIn('Follow [Issue Delivery](../protocols/issue-delivery.md)', text)
        self.assertIn('Follow [Review Pull Request]' + REVIEW_PULL_REQUEST, text)
        self.assertNotIn('#sync-task-issue', text)

    def test_align_mode_follows_review_pull_request(self):
        self.assertIn('Follow [Review Pull Request]' + REVIEW_PULL_REQUEST,
                      (ROOT / 'modes' / 'align-mode.md').read_text())

    def test_every_draft_review_pull_request_is_opened_through_review_pull_request(self):
        for folder in ('modes', 'protocols'):
            for path in sorted((ROOT / folder).glob('*.md')):
                if path.name == 'review-pull-request.md':
                    continue
                lines, fenced, _ = checker.scan(path)
                for index, line in enumerate(lines):
                    if not fenced[index] and re.search(r'(?i)\bdraft review pull request', line):
                        with self.subTest(line=f'{path.relative_to(ROOT)}:{index + 1}'):
                            self.assertIn('review-pull-request.md)', line)

    def test_proposal_population_is_the_proposal_body_operation(self):
        text = (ROOT / 'modes' / 'propose-mode.md').read_text()
        self.assertIn('[Populate Proposal Body](../artifacts/proposal-body.md#populate-proposal-body)', text)
        self.assertNotIn('proposal-body.md#template', text)


class ProtocolShapedOperations(unittest.TestCase):
    """A sequence changing several subjects is a protocol, and an artifact operation changes its own subject."""

    def test_the_hot_fix_review_and_task_merge_are_protocols(self):
        for name in ('hotfix-review.md', 'task-pull-request-merge.md'):
            with self.subTest(protocol=name):
                self.assertTrue((ROOT / 'protocols' / name).is_file())
        merge = (ROOT / 'protocols' / 'task-pull-request-merge.md').read_text()
        self.assertIn('#update-epic-base)', merge)
        self.assertIn('#update-task-branch)', merge)

    def test_no_artifact_holds_them_or_calls_a_protocol(self):
        for path in sorted((ROOT / 'artifacts').glob('*.md')):
            text = path.read_text()
            titles = {title for _, _, title in checker.scan(path)[2]}
            with self.subTest(file=path.name):
                self.assertFalse({'Review Hot-fix Before Merge', 'Merge Task Pull Requests'} & titles)
                self.assertNotIn('Follow [', text)
                self.assertNotRegex(text, r'Hot-[Ff]ix Review|Task Pull Request Merge')

    def test_pull_request_operations_update_no_branch(self):
        text = (ROOT / 'artifacts' / 'pull-request.md').read_text()
        self.assertNotIn('#update-epic-base', text)
        self.assertNotIn('#update-task-branch', text)

    def test_hot_fix_operations_change_only_its_board_item_and_assignee(self):
        for name, body in (('Settle Hot-fix Board Status',
                            operation_body(ROOT / 'artifacts' / 'hotfix.md', 'Settle Hot-fix Board Status')),):
            with self.subTest(operation=name):
                for call in ('#produce-agent-review', '#publish-planning-record', '#mark-review-ready'):
                    self.assertNotIn(call, body)
                self.assertEqual(body.count('#save-tracker-issue'), 1)
                saves = [line for line in body.splitlines() if '#save-tracker-issue' in line]
                self.assertTrue(saves[0].endswith("[Save Tracker Issue](issue.md#save-tracker-issue) with that "
                                                  "login as the issue's [Assignee](issue.md#assignee)."))

    def test_reads_only_read(self):
        for path, title in ((ROOT / 'artifacts' / 'delivery-evidence.md', 'Read Delivery Evidence'),
                            (ROOT / 'artifacts' / 'epic.md', 'Inspect Epic Delivery')):
            body = operation_body(path, title)
            with self.subTest(operation=title):
                self.assertNotIn('#publish-pull-request', body)
                self.assertNotIn('#save-tracker-issue', body)


PLANNING_RECORDS = re.compile(r'(?i)planning-records branch')


class PlanningRecordsBranchHome(unittest.TestCase):
    """Delivery Branches holds the planning-records branch rule beside the other branch rules, and Rules and every
    other file naming the branch link it."""

    def test_delivery_branches_holds_the_rule(self):
        section = field(DELIVERY_BRANCHES, 'Planning-Records Branch')
        self.assertIn('takes direct pushes and is never reviewed', section)
        self.assertIn('opens no pull request', section)

    def test_rules_links_it_without_restating_it(self):
        rules = (ROOT / 'rules.md').read_text()
        self.assertIn('(artifacts/delivery-branches.md#planning-records-branch)', rules)
        self.assertNotIn('takes direct pushes', rules)

    def test_no_file_links_the_rules_for_it(self):
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts:
                continue
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertNotIn('rules.md#rules', path.read_text())

    def test_every_file_naming_the_branch_links_delivery_branches(self):
        naming = []
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts or path == DELIVERY_BRANCHES:
                continue
            lines, fenced, _ = checker.scan(path)
            if not any(PLANNING_RECORDS.search(line) for index, line in enumerate(lines) if not fenced[index]):
                continue
            naming.append(str(path.relative_to(ROOT)))
            linked = {(path.parent / target.partition('#')[0]).resolve()
                      for _, target in checker.targets(path, lines, fenced)}
            with self.subTest(file=naming[-1]):
                self.assertIn(DELIVERY_BRANCHES.resolve(), linked)
        self.assertIn('rules.md', naming)


class SavedRecords(unittest.TestCase):
    """A procedure that saves an epic for its caller provides the Issue Record its last save of the epic provided."""

    PROVIDE = re.compile(r'^(?:- )?Provide\b.*\[Issue Record\]\([^)]*#issue-record\)[^,.]*\bsave provided',
                         re.MULTILINE)

    def test_each_saving_procedure_provides_the_record_its_save_provided(self):
        bodies = {'Plan Gap Task': operation_body(ROOT / 'artifacts' / 'epic-issue-body.md', 'Plan Gap Task')}
        for title, name in (('Issue Delivery', 'issue-delivery.md'), ('Task Merge', 'task-merge.md')):
            bodies[title] = (ROOT / 'protocols' / name).read_text().split('\n## Procedure\n', 1)[1].split('\n## ')[0]
        for title, body in bodies.items():
            with self.subTest(procedure=title):
                self.assertRegex(body, self.PROVIDE)


PRODUCE = re.compile(r'\[Produce Agent Review\]\((?:\.\./artifacts/agent-review\.md|agent-review\.md)?'
                     r'#produce-agent-review\)')


class ReviewInputsAtEachCall(unittest.TestCase):
    """Each call of Produce Agent Review names the checkout and the planning-record folder Review Inputs holds."""

    CALLS = {
        'protocols/hotfix-review.md': (
            "the hot-fix's [unit checkout](../artifacts/delivery-branches.md#unit-checkout)",
            'every criterion it carries',
            "the hot-fix's [record folder](../artifacts/hotfix.md#delivery-unit)"),
        'protocols/review-pull-request.md': (
            "the epic base's checkout for an epic review or the initiative branch's for an initiative review",
            'the delivered criteria',
            "the [planning folder](../artifacts/planning-record.md#planning-folder) of the review pull request's own "
            'record, whose reference is its number: the one holding its architecture overview where one is published, and '
            'otherwise the folder the Populate Planning Record that follows creates.'),
        'artifacts/agent-review.md': ('the same checkout, delivered criteria and planning-record folder',),
    }

    def calls(self):
        """Every line linking the operation, in any mode, protocol or artifact."""
        found = {}
        for folder in ('modes', 'protocols', 'artifacts'):
            for path in sorted((ROOT / folder).glob('*.md')):
                lines = [line for line in path.read_text().splitlines() if PRODUCE.search(line)]
                if lines:
                    found[f'{folder}/{path.name}'] = lines
        return found

    def test_the_callers_are_the_ones_held(self):
        found = self.calls()
        self.assertEqual(set(found), set(self.CALLS))
        for name, lines in found.items():
            with self.subTest(caller=name):
                self.assertEqual(len(lines), 1)

    def test_each_call_names_its_checkout_and_record_folder(self):
        for name, lines in self.calls().items():
            for line in lines:
                for supplied in self.CALLS[name]:
                    with self.subTest(caller=name, supplied=supplied):
                        self.assertIn(supplied, line)

    def test_review_inputs_says_what_each_is_for(self):
        inputs = field(ROOT / 'artifacts' / 'agent-review.md', 'Review Inputs')
        self.assertIn('the checkout of the reviewed branch, where the review reads the change and fixes its '
                      'findings', inputs)
        self.assertIn('the planning-record folder that takes the review record', inputs)

    def test_the_handoff_caller_supplies_review_inputs_without_restating_them(self):
        handoff = next(line for line in (ROOT / 'protocols' / 'epic-integration.md').read_text().splitlines()
                       if line.startswith('- [Review Pull Request](review-pull-request.md) requesting handoff'))
        self.assertIn('the delivered criteria and validation evidence its '
                      '[Review Inputs](../artifacts/agent-review.md#review-inputs) take.', handoff)
        for restated in ('checkout', 'planning destination', 'fresh metadata'):
            with self.subTest(restated=restated):
                self.assertNotIn(restated, handoff)


class LabelDefinitionSource(unittest.TestCase):
    """Repository Labels names where a required label's colour and description come from, and each source it
    cites holds what it is cited for."""

    def setUp(self):
        self.path = ROOT / 'artifacts' / 'repository-labels.md'
        self.identity = field(self.path, 'Label Identity')
        self.description = self.identity.split('- **Description.**\n', 1)[1]

    def test_a_required_definition_and_an_unknown_one_are_told_apart(self):
        self.assertIn('A required definition is a label name its caller supplies that opens with `type:`, `theme:` '
                      'or `priority:`, with the colour and description this field gives it.', self.identity)
        self.assertIn('A supplied name of any other form, such as `tech-debt`, that the repository lacks is an '
                      'unknown definition: this field gives it no description, and it is not created.', self.identity)
        ensure = operation_body(self.path, 'Ensure Repository Labels')
        self.assertIn('Create Label for each absent required definition.', ensure)
        self.assertIn('an unknown definition is a finding to resolve before publication', ensure)

    def test_one_colour_serves_every_created_label(self):
        self.assertRegex(self.identity, r'- \*\*Colour\.\*\*\n  `[0-9a-f]{6}`, a neutral grey, for every label this '
                                        r'operation creates\.')

    def test_a_type_label_is_described_by_its_kinds_registration(self):
        self.assertIn('what [Registration](work-kind.md#registration) says its kind is for a `type:*` label',
                      self.description)
        kinds = registration()
        self.assertTrue(kinds)
        for line in registration_lines().values():
            if lead := re.match(r'- \*\*([^*]+)\*\*  (.*)$', line):
                with self.subTest(kind=lead[1]):
                    self.assertIn(lead[1], kinds)
                    self.assertRegex(lead[2], r'^[A-Z].+\.$')

    def test_a_theme_label_is_described_by_its_row_in_themes(self):
        self.assertIn("the text of the Description its row holds in the project's "
                      '[Themes](../configuration.md#themes) for a `theme:*` label', self.description)
        self.assertNotIn('board.md', self.description)
        themes = field_at(ROOT / 'configuration.md', 2, 'Themes').splitlines()
        table = [[cell.strip() for cell in line.strip('|').split('|')] for line in themes if line.startswith('|')]
        self.assertEqual(table[0], ['Theme', 'Label', 'Description'])
        self.assertTrue(table[2:])
        for theme, label, description in table[2:]:
            with self.subTest(theme=theme):
                self.assertRegex(label, r'^`theme:[a-z-]+`$')
                self.assertTrue(re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', description).strip())

    def test_a_priority_label_is_described_by_its_rank(self):
        self.assertIn('the rank [Priority Label](work-priority.md#priority-label) gives its number for a priority '
                      'label', self.description)
        priority = field(ROOT / 'artifacts' / 'work-priority.md', 'Priority Label')
        self.assertIn('`priority:` and a positive integer', priority)
        self.assertIn('- A larger number is higher, with no maximum.', priority)


def field_at(path: Path, level: int, title: str) -> str:
    lines, _, headings = checker.scan(path)
    start = next(i for i, depth, name in headings if depth == level and name == title)
    return '\n'.join(lines[start + 1:checker.heading_end(headings, start, level, len(lines))])


def section(path: Path, title: str) -> str:
    """The section under the first heading of that title at any level, or an empty string where the file has none."""
    lines, _, headings = checker.scan(path)
    found = next(((index, depth) for index, depth, name in headings if name == title), None)
    if found is None:
        return ''
    start, level = found
    return '\n'.join(lines[start + 1:checker.heading_end(headings, start, level, len(lines))])


ALIGN_MODE = ROOT / 'modes' / 'align-mode.md'
SYNC_MODE = ROOT / 'modes' / 'sync-mode.md'
COMMON = 'Settle Common Findings'
COMMON_ANCHOR = 'settle-common-findings'
LABEL = re.compile(r'( *)- \*\*([^*]+)\.\*\*')
LINK_TARGET = re.compile(r'\]\(([^)#\s]*)#([\w-]+)\)')


def labels(text: str) -> set[str]:
    """Each finding a bold branch label names with a sub-item beneath it, a label naming several split into each."""
    lines = text.splitlines()
    found = set()
    for index, line in enumerate(lines):
        label = LABEL.fullmatch(line)
        below = lines[index + 1] if index + 1 < len(lines) else ''
        if label and re.match(rf' {{{len(label[1]) + 1},}}- ', below):
            found |= set(re.split(r', | and ', label[2]))
    return found


def links_operation(path: Path, text: str, wanted: str) -> bool:
    """Whether the text, read from the file at path, links Sync mode's operation of that anchor."""
    return any((path.parent / (file or path.name)).resolve() == SYNC_MODE.resolve() and anchor == wanted
               for file, anchor in LINK_TARGET.findall(text))


class AlignFindings(unittest.TestCase):
    """Align mode settles each delivery finding Sync Epic reports, each disposition stated once."""

    def test_align_states_or_links_a_disposition_for_each_delivery_finding(self):
        table = field_at(ROOT / 'artifacts' / 'epic.md', 3, 'Delivery Findings').splitlines()
        findings = {row.split('|')[1].strip() for row in table if row.startswith('| ')}
        findings -= {'Line', '---'}
        self.assertIn('Unchanged', findings)
        procedure = section(ALIGN_MODE, 'Procedure')
        own = labels(procedure)
        linked = labels(section(SYNC_MODE, COMMON)) if links_operation(ALIGN_MODE, procedure, COMMON_ANCHOR) else set()
        self.assertEqual(sorted(findings - own - linked), [])
        self.assertEqual(sorted(own & linked), [])

    def test_sync_links_the_common_dispositions_it_states_once(self):
        common = section(SYNC_MODE, COMMON)
        procedure = section(SYNC_MODE, 'Procedure')
        self.assertTrue(common and common in procedure, f'{COMMON} in Sync mode\'s Procedure')
        self.assertTrue(links_operation(SYNC_MODE, procedure.replace(common, ''), COMMON_ANCHOR), f'{COMMON} linked')
        self.assertTrue(labels(common))
        self.assertEqual(sorted(labels(procedure.replace(common, '')) & labels(common)), [])

    def test_each_mode_settles_early_ticks_immediately_before_its_save(self):
        """An untick settled ahead of a later derivation or match could clear a criterion that has come to hold."""
        settle = section(SYNC_MODE, 'Settle Early Ticks')
        self.assertTrue(settle)
        for path in (ALIGN_MODE, SYNC_MODE):
            with self.subTest(mode=path.name):
                items = [line for line in section(path, 'Procedure').replace(settle, '').splitlines() if line.strip()]
                calls = [index for index, line in enumerate(items)
                         if links_operation(path, line, 'settle-early-ticks')]
                self.assertEqual(len(calls), 1)
                self.assertIn('issue.md#save-tracker-issue)', items[calls[0] + 1])

    def test_an_untick_is_followed_by_a_sync_of_the_corrected_body(self):
        settle = section(SYNC_MODE, 'Settle Early Ticks')
        self.assertIn('#apply-body-corrections)', settle)
        self.assertIn('epic-issue-body.md#sync-epic)', settle.split('#apply-body-corrections)')[1])

    def test_each_call_rebuilding_an_epic_links_its_delivery_matches(self):
        """A rebuild from the saved record drops a match held in the output body alone, and a refused match would
        block every later call."""
        operation = section(ROOT / 'artifacts' / 'epic-issue-body.md', 'Sync Epic')
        self.assertIn('links all its [Delivery Matches](#delivery-matches)', operation)
        self.assertRegex(operation, r'refuses leaves the Delivery Matches\. .*repeat the call without it')
        for path in (ALIGN_MODE, SYNC_MODE):
            calls = [line for line in section(path, 'Procedure').splitlines()
                     if re.match(r' *- .*epic-issue-body\.md#sync-epic\)', line)]
            self.assertTrue(calls)
            for line in calls:
                with self.subTest(mode=path.name, call=line.strip()[:80]):
                    self.assertIn('](../artifacts/epic-issue-body.md#delivery-matches)', line)


EPIC_BODY = ROOT / 'artifacts' / 'epic-issue-body.md'
SYNC_EPIC = (EPIC_BODY, 'sync-epic')
EVIDENCE = (EPIC_BODY, 'pull-request-evidence')
MATCHES = (EPIC_BODY, 'delivery-matches')
READ_ISSUE = (ROOT / 'artifacts' / 'issue.md', 'read-tracker-issue')
PUBLISH, PULLS, ISSUE_LINKS = ((ROOT / 'artifacts' / 'pull-request.md', anchor) for anchor in (
    'publish-pull-request', 'read-initiative-pull-requests', 'fetch-pull-request-issue-links'))
EPIC = ROOT / 'artifacts' / 'epic.md'
REVIEW, INTEGRATION, DELIVERY, MERGE = ((ROOT / 'protocols' / f'{name}.md', '') for name in (
    'review-pull-request', 'epic-integration', 'issue-delivery', 'task-merge'))
# Each procedure that takes the evidence from its caller and hands it on to a Sync Epic call.
TAKES_EVIDENCE = {(EPIC_BODY, 'plan-gap-task'), (EPIC_BODY, 'tick-epic-criteria'),
                  (ROOT / 'artifacts' / 'acceptance-criteria.md', 'tick-verified-criteria'),
                  (EPIC, 'inspect-epic-delivery'), (EPIC, 'check-epic-readiness'),
                  (SYNC_MODE, 'settle-early-ticks'), REVIEW, INTEGRATION, DELIVERY}
# A tick or review of an initiative, and Issue Delivery for a hot-fix, reach no Sync Epic call.
NO_EPIC = re.compile(r'\bthe (?:current )?initiative JSON\b|\) for the hot-fix\b')


def linked(path: Path, text: str) -> list[tuple[Path, str]]:
    """The file and anchor each link in the text reaches, in order."""
    found = []
    for target in checker.LINK.findall(text):
        file, _, anchor = target.partition('#')
        found.append(((path.parent / file).resolve() if file else path, anchor))
    return found


# A link that names an operation: the one a text says states or provides something, or a call spoken of and not made.
MENTION = re.compile(r'(?P<made>\b(?:[Mm]ake|[Rr]un|[Rr]epeat) (?:the|a|another) )?\[[^]]*\]\([^)]*\)'
                     r'(?: (?P<call>call)\b| (?:states?|provides?|reports?|reads?|names?|defines?|requires?|takes?)\b)')


def called(path: Path, text: str) -> list[tuple[Path, str]]:
    """The links of the text, less each that only names an operation."""
    return linked(path, MENTION.sub(lambda found: found[0] if found['made'] and found['call'] else '', text))


def before(path: Path, text: str, target: tuple[Path, str], watched: set) -> list[list[tuple[Path, str]]]:
    """For each call of the target in the text, the watched operations called before it, in order."""
    found, seen = [], []
    for line in text.splitlines():
        for link in called(path, line):
            if link == target:
                found.append(list(seen))
            if link in watched:
                seen.append(link)
    return found


def names_evidence(path: Path, line: str) -> bool:
    """Whether the line links the Pull Request Evidence field, or both input fields its own file defines."""
    links = linked(path, line)
    return EVIDENCE in links or {(path, 'pull-request-records'), (path, 'issue-links')} <= set(links)


class SyncEvidence(unittest.TestCase):
    """Each procedure that syncs an epic names the pull request records and issue-link snapshot the sync
    requires, found by the link of each call."""

    def lines(self, targets):
        """Each line of the skill's documents calling one of the targets."""
        found = []
        for path in sorted(ROOT.rglob('*.md')):
            if 'test' in path.relative_to(ROOT).parts:
                continue
            lines, fenced, _ = checker.scan(path)
            found += [(path, index + 1, line) for index, line in enumerate(lines)
                      if not fenced[index] and targets & set(called(path, line))]
        return found

    def test_sync_epic_states_that_both_inputs_are_required(self):
        operation = section(EPIC_BODY, 'Sync Epic')
        self.assertRegex(operation, r'(?m)^- `--prs` and `--links` are required, .*#pull-request-evidence\): a call without either is refused\.$')
        stale = [line for line in operation.splitlines() if ' is stale: ' in line]
        self.assertEqual([linked(EPIC_BODY, line) for line in stale], [[PULLS, ISSUE_LINKS], [ISSUE_LINKS]])
        self.assertIn('was opened, changed or merged is stale', stale[0])
        self.assertIn('linked to an issue in its Development field, or unlinked from one, is stale', stale[1])
        self.assertEqual(linked(EPIC_BODY, section(EPIC_BODY, 'Pull Request Evidence')),
                         [(EPIC_BODY, 'pull-request-records'), (EPIC_BODY, 'issue-links')])

    def test_each_sync_epic_call_names_its_evidence(self):
        found = self.lines({SYNC_EPIC})
        self.assertIn(ROOT / 'protocols' / 'review-pull-request.md', {path for path, _, _ in found})
        for path, number, line in found:
            with self.subTest(call=f'{path.relative_to(ROOT)}:{number}'):
                self.assertTrue(names_evidence(path, line), line)

    def test_each_procedure_taking_the_evidence_is_given_it(self):
        registered = set(registration_lines())
        found = [(path, number, line) for path, number, line in self.lines(TAKES_EVIDENCE)
                 if not NO_EPIC.search(line) and not (path == KIND and number in registered)]
        self.assertEqual({target for path, _, line in found for target in called(path, line)} & TAKES_EVIDENCE,
                         TAKES_EVIDENCE)
        for path, number, line in found:
            with self.subTest(call=f'{path.relative_to(ROOT)}:{number}'):
                self.assertTrue(names_evidence(path, line), line)

    def test_each_procedure_syncing_an_epic_reads_the_evidence_or_takes_it(self):
        for (file, anchor), (path, body) in callables().items():
            text = '\n'.join(line for _, line in body)
            if [] in before(path, text, SYNC_EPIC, {PULLS, ISSUE_LINKS}):
                with self.subTest(procedure=f'{file}#{anchor}'):
                    self.assertIn((path, anchor), TAKES_EVIDENCE)

    def test_a_procedure_another_party_may_have_overtaken_reads_the_evidence_again(self):
        """The two reads stand together before the call: after the user's merges, after a branch update, and after
        the review a protocol publishes."""
        reads = {PULLS, ISSUE_LINKS}
        for path, step, target in ((MERGE[0], '5. Close the Epic', SYNC_EPIC), (SYNC_MODE, '10. Close', SYNC_EPIC),
                                   (INTEGRATION[0], '2. Refresh and Validate', (EPIC, 'check-epic-readiness'))):
            with self.subTest(step=f'{path.name} {step}'):
                self.assertEqual(before(path, section(path, step), target, reads)[:1], [[PULLS, ISSUE_LINKS]])
        path = REVIEW[0]
        self.assertEqual(before(path, path.read_text(), SYNC_EPIC, reads | {PUBLISH}), [[PUBLISH, PULLS, ISSUE_LINKS]])
        self.assertIn(EVIDENCE, linked(path, next((line for line in section(path, '4. Confirm').splitlines()
                                                   if re.match(r' *- Provide .* to the caller\.$', line)), '')))

    def test_a_review_that_publishes_nothing_reads_nothing(self):
        """The reads stand under the condition the publication stands under."""
        path = REVIEW[0]
        publish = [line for line in section(path, '3. Publish').splitlines() if line.strip()]
        self.assertTrue(publish[0].startswith('- When '), publish[0])
        self.assertEqual([line for line in publish[1:] if not line.startswith('  ')], [])
        reads = {PUBLISH, PULLS, ISSUE_LINKS}
        self.assertEqual([link for link in called(path, '\n'.join(publish)) if link in reads], [PUBLISH, PULLS, ISSUE_LINKS])
        self.assertEqual([link for link in called(path, path.read_text()) if link in reads - {PUBLISH}], [PULLS, ISSUE_LINKS])

    def test_a_failed_fetch_stops_the_read_of_an_initiative(self):
        """An empty collection is accepted as one holding no pull request, which a failed fetch also leaves."""
        path = PULLS[0]
        operation = section(path, 'Read Initiative Pull Requests')
        for anchor in ('fetch-initiative-pull-requests', 'fetch-linked-pull-requests'):
            with self.subTest(fetch=anchor):
                after = operation.split(f'](#{anchor})')[1].splitlines()[1]
                self.assertTrue(after.startswith('- Stop on failure'), after)
        self.assertRegex(operation, r'\[Failure\]\(#failure\) naming each failed fetch\b')

    def test_a_mention_of_the_operation_is_not_a_call(self):
        mode = ROOT / 'modes' / 'sync-mode.md'
        link = '[Sync Epic](../artifacts/epic-issue-body.md#sync-epic)'
        self.assertEqual(called(mode, f'Settles each finding a {link} call provides.'), [])
        self.assertEqual(called(mode, f'When {link} reports a base unmerged.'), [])
        self.assertEqual(called(mode, f'- Keep each delivery, as {link} states.'), [])
        self.assertEqual(called(mode, f'- Report each finding {link} provides.'), [])
        self.assertEqual(called(mode, f'- Make the {link} call for the epic.'), [SYNC_EPIC])
        self.assertEqual(called(mode, f'  - After these findings, close with {link} again.'), [SYNC_EPIC])
        self.assertFalse(names_evidence(mode, f'- {link} with the pull request records and issue-link snapshot.'))

    def session_calls(self):
        """Each step of Run Delivery Session that syncs the epic, by whether it publishes a pull request."""
        mode = ROOT / 'modes' / 'deliver-mode.md'
        steps = [step for step in section(mode, 'Run Delivery Session').split('\n#### ') if SYNC_EPIC in called(mode, step)]
        found = {PUBLISH in called(mode, step): step for step in steps}
        self.assertEqual((len(steps), set(found)), (2, {True, False}))
        return mode, found

    def test_a_delivery_session_reads_the_evidence_before_each_call(self):
        """Within the call's own step, after the pull request the step opens, with the snapshot captured last."""
        mode, found = self.session_calls()
        reads = [READ_ISSUE, PULLS, ISSUE_LINKS]
        for publishes, step in found.items():
            with self.subTest(publishes=publishes):
                self.assertEqual(before(mode, step, SYNC_EPIC, {PUBLISH, *reads}), [[PUBLISH] * publishes + reads])

    def test_a_delivery_session_names_the_delivery_each_row_links(self):
        mode, found = self.session_calls()
        for publishes, step in found.items():
            line = next(line for line in step.splitlines() if SYNC_EPIC in called(mode, line))
            delivery = 'every pull request the unit opened' if publishes else 'the pushed commit'
            with self.subTest(publishes=publishes):
                self.assertIn(f'linking {delivery} to each row', line)
                self.assertIn(MATCHES, linked(mode, line))

    def test_issue_delivery_links_the_delivery_matches(self):
        protocol = DELIVERY[0]
        found = [line for line in protocol.read_text().splitlines() if SYNC_EPIC in called(protocol, line)]
        self.assertTrue(found)
        for line in found:
            with self.subTest(call=line.strip()[:80]):
                self.assertIn(MATCHES, linked(protocol, line))
        self.assertNotIn('task-to-pull-request', protocol.read_text())
        for path, number, line in self.lines({(protocol, '')}):
            if not NO_EPIC.search(line):
                with self.subTest(caller=f'{path.relative_to(ROOT)}:{number}'):
                    self.assertIn(MATCHES, linked(path, line))
