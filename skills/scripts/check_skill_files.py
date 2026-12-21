"""Check a skill's markdown against the shared skill guidelines.

Resolution and layout are checked together because a reader meets them
together: a link that resolves to nothing and a bullet that swallowed its
code fence both cost the reader the content they were promised.

Fenced specimens are opaque to headings and links. A declared standalone
command span holds executable text whose argument links reference Fields.
HTML invocations also hold executable text and use bold argument links.
A template's `{{...}}` stands for text the author supplies.

A command specification is written in the procedure step that runs it, or
stands as an operation of its own that several steps apply. A
specification is a heading whose own text, ahead of its first sub-heading,
holds a flush invocation in the format declared by the file's entry: a
standalone code span, an HTML invocation, or a shell block. A heading carrying
numbered steps is a procedure instead. A file's top-level Commands section
is a second home for those specifications, so one is reported in every file
but a skill's guide, whose Commands rules state how specifications are
written. In a heading model an invocation stands inside the declared
procedure section, in a step or in an operation, and a step writing its
command keeps the step layout. A skill's entry point holds no
specification, and an operation specification nothing cites has no reader.
The selected model identifies execution steps: numbered list items in the
shared model, or numbered headings under a declared procedure section. The
step is the author stating what the reader performs and in which order.

A file is a caller where a procedure of it carries the citation. Reach is a
second relation over the same citations. A citation is required where the
reader must load its target to carry on: a procedure's step, an operation
specification's own text, a command argument, a linked operation contract,
and a prerequisite, whether a canonical prerequisite sentence or a file's
Prerequisites section. Reach decides what a scenario reads, which a
retrieval walk measures.

The top-level sections of a file carrying a procedure are the set its skill's
structure declares, in that order, so the reader knows what the file carries
before opening it. A skill's entry point takes the entry its structure names
for it, or the shared guideline set when it has none. Any other file carrying
no procedure keeps its own shape.

A skill that adds directories of its own declares what they carry in the
Sections table of its guide, the one table its guide's Sections section
holds, read by authors and by this check alike. Each column is a file
selector: an exact file name, a directory name or a `*suffix` its filenames
end with. Each row is an option, and a blank cell leaves it undeclared for
that selector. A list cell is comma-separated, a flag is yes or no, and
calls pairs each target directory with its verb. An explicit file-name entry selects that
file before its directory or suffix entry. A directory key covers every file
beneath that directory within the skill. Each entry may declare its
section_level; an absent level means two. An entry states the sections those
files may take, in order, and which of them are required. The `*` entry is
the set for any other file carrying a procedure; a file carrying one that no
entry covers is reported. Heading-based entries declare `steps` headings and
their `procedures` section. `commands` selects standalone code spans or
HTML invocations in those procedures' command specifications.
`contracts` Fields selects command input/output
links whose targets are third-level Fields contracts. Procedures route calls
and results; each command specification owns its complete contextual I/O
contract. `link_roles` yes checks the ○ and ● link titles.
`preamble` lists required intro link targets; `calls` maps target directory
names to Apply or Follow. Malformed and unknown options fail declaration
validation before a partial model can run.
The parser preserves invocation payloads and reads their argument links as
required contract citations.

A prerequisite citation is recognised by the canonical form the guidelines
state, `Read [Name](target) first.`, which separates it from a selection
link naming the next operation. A selection link points wherever its target
sits; a prerequisite citation names a section the reader must already hold,
so its target belongs in another file.

A declared contract section holds values. A numbered step, a numbered
heading or a call verb on a link to an operation in it executes, and is reported.

The skill-wide checks read what a skill declares rather than guessing from
its prose. A mode's shell block stands in a procedure, where the step running
it holds it; HTML command payloads sit within their specifications. A skill's `vocabulary.json`
names the terms its concepts retire, and each retired term is reported. A
skill's guide repeating a shared rule's label in a section of the same title
states one convention twice. A specification sending GraphQL states its REST
gap, and Projects (classic) is reported wherever it stands. Each labelled
rule of a guide names, in the `rules.json` beside it, the finding kinds or
the review that decide it, and the kinds are those this check registers.

A skill's SKILL.md is its compilation entry. A link to it from a file it
reaches forms a cycle that pulls the entry into its own bundle, so a link from
any other markdown file of the skill to that SKILL.md is reported; a plain
mention or a code span is no link.

Sibling sections whose titles end in one word state one kind of thing, so
they open in one mood, judged from the first words of each opening sentence.

A move is judged between two revisions rather than in one tree, so
`--compare <base> <head>` reads the named skill folders from git at each and
compares the own text of every section at the third level or deeper with
its counterpart, reporting each one that differs other than by a link
target.

A run names one skill or more, read together, so a citation crossing from
one into another resolves against the tree it lands in; a skill not named is
not read. The vendored gitnexus skills keep their upstream's shape, as
skills/guidelines.md states, so a run leaves them out.

    python3 skills/scripts/check_skill_files.py skills/work-planner
    python3 skills/scripts/check_skill_files.py --compare <base> <head> skills/work-planner
"""

import argparse
from collections import Counter
import difflib
import html
import json
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

FENCE = re.compile(r'^\s*(`{3,}|~{3,})')
RULE = re.compile(r'^\s*(-{3,}|\*{3,}|_{3,})\s*$')
HEADING = re.compile(r'^(#{1,6})\s+(.*)$')
LINK_DESTINATION = r'([^)]+?)(?:\s+"(?:\\.|[^"\\])*")?'
LINK = re.compile(r'\[[^\]]*\]\(' + LINK_DESTINATION + r'\)')
ACTION_PREFIX = re.compile(r'(?:^\s*(?:-\s+)?|[,:;.!?]\s+|\b(?:then|and|or)\s+)$')
RESULT_PHRASE = re.compile(r'(?:^\s*(?:-\s+)?|\*\*\s+|[,.;:]\s+|\b(?:and|then)\s+)'
                           r'(?:provide|return|print|save|write)\s+(?:[^\[.!?;]*?\s+)?(?=\[)', re.I)
ROLE_TITLES = {'○': 'input', '●': 'output'}
CODE_SPAN = re.compile(r'`[^`]*`')
STANDALONE_SPAN = re.compile(r'^\s*`([^`\n]+)`\s*$')
PLACEHOLDER = re.compile(r'\{\{.*\}\}|\{[a-z_]+\}|^[.…\s]*$')
PREREQUISITE = re.compile(r'Read ((?:\[[^\]]+\]\([^)]+\)(?:,\s*)?)+) first\.')
STEP_HEADING = re.compile(r'^(\d+)\.\s+(.*)$')
STEP_NUMBER = re.compile(r'\b[Ss]teps? (\d+)')
STEP_NAME = re.compile(r'\b[Tt]he (?:[\w-]+ ){0,3}?([\w-]+) steps?\b')
ORDERED = re.compile(r'^\s{0,3}\d+[.)]\s')
BULLET = re.compile(r'^(\s*)-(\s*)(.*)$')
BOLD_LEAD = re.compile(r'^\s*-\s+\*\*')
BARE_LEAD = re.compile(r'^\s*-\s+\*\*(?:`[^`]*`|[^*])+\*\*\s*$')
INDENTED = re.compile(r'^\s+\S')
DESCRIPTION = re.compile(r'^description:\s*(.*?)\s*$')
BLOCK_SCALARS = ('>', '>-', '>+', '|', '|-', '|+')
MODE = re.compile(r'^[-*]\s+(\*\*)?\[([^\]]+)\]\([^)]+\)(?(1)\*\*)')
BLOCK_START = re.compile(r'^\s*([-*+]\s|\d+[.)]\s|#|\||>|<|`{3,}|~{3,})')
BARE_LABEL = re.compile(r'^\s*(?:[-*+]\s+|\d+[.)]\s+)?\*\*(?:`[^`]*`|[^*])+\*\*\s*$')
PROSE_LIMIT = 8
LEAD_WIDTH = 100
ENTRY_SECTIONS = ('Modes', 'Rules', 'Conventions', 'Dependencies')
# A skill's guide declares its file structure under this heading's anchor.
SECTIONS_TABLE = 'sections'
TABLE_RULE = re.compile(r'\|?[\s|:-]+\|?')
LIST_OPTIONS = ('sections', 'required', 'preamble', 'scoped_children')
BOOLEAN_OPTIONS = ('link_roles',)
VOCABULARY = 'vocabulary.json'
# The folder of the vendored skills, under skills/, that skills/guidelines.md
# leaves outside the check.
VENDORED = ('skills', 'gitnexus')


def vendored(path):
    """Whether a file lies in the vendored skills' folder, wherever a run is rooted."""
    parts = path.resolve().parts
    return any(parts[index:index + len(VENDORED)] == VENDORED for index in range(len(parts)))
RULES = 'rules.json'
GUIDE = 'guidelines.md'
SHELL = ('', 'bash', 'sh', 'shell', 'zsh', 'console')
RULE_LABEL = re.compile(r'^- \*\*(.+?)\*\*')
SCRIPT = re.compile(r'(?<![\w./-])((?:[\w.-]+/)*scripts/[\w.-]+\.(?:py|sh|js|mjs|ts))')
SCRIPT_SUFFIXES = ('.py', '.sh', '.js', '.mjs', '.ts')
GRAPHQL = re.compile(r'\bapi\s+graphql\b|([\'"])graphql\1')
REST_GAP = re.compile(r'^\s*(?:[-*+]\s+)?\*\*REST gap:\*\*')
# A gh field flag that sends its value as text carrying an @path value, which
# only -F reads as the file's content: -f or --raw-field, joined or spaced, then key=@.
TEXT_FILE_VALUE = re.compile(r'(?<![\w-])(?:-f\s*|--raw-field[=\s]\s*)[\'"]?[\w\[\]-]+=@')
# Projects (classic) in every form: its card and column types, each of its
# mutations, its card and column connection fields, its REST routes rooted at
# projects/ or under a repository, organization, user or the authenticated
# user, whether relative or under an API base URL, its GraphQL project field
# called with arguments, and its projects field with or without them. A path
# segment beneath another, such as a board's web link or a local folder, names
# no route, and the V2 names carry their suffix.
API_BASE = r'(?<=api\.github\.com/)|(?<=/api/v3/)'
CLASSIC = re.compile(r'\bProject(?:Card|Column)s?\b'
                     r'|\b(?:(?:add|move|delete|update)Project(?:Card|Column)|(?:create|update|delete|clone)Project'
                     r'|convertProjectCard(?:NoteToIssue)|(?:link|unlink)Repository(?:To|From)Project)\b'
                     r'|\bproject(?:Card|Column)s\b'
                     rf'|(?:{API_BASE}|(?<![\w./}}>-])/?)(?:projects/(?:\d|columns\b|cards\b|[{{<:])|user/(?:projects)\b)'
                     rf'|(?:{API_BASE}|(?<!github\.com/))'
                     r'\b(?:repos/[^/\s]+/[^/\s]+|orgs/[^/\s]+|users/[^/\s]+)/projects\b'
                     r'|\bprojects?\s*\(\s*(?:first|last|after|before|number|orderBy|search|states)\s*:'
                     r'|\bprojects\s*\{')
# Every kind of finding the check reports. A rule's `rules.json` entry names
# the kinds that decide it, or `review` where the read against the guidelines
# does, so a kind outside this set names no operation.
KINDS = (
    'duplicate anchor', 'heading jump', 'Commands section',
    'command specification in the entry point', 'command specification nothing cites',
    'command specification with one caller',
    'section outside the set', 'sections out of order', 'section missing',
    'procedure file with no structure entry',
    'unresolved link', 'unresolved anchor',
    'empty bullet', 'bullet without a space', 'bullet holding a code fence', 'bullet holding a bullet',
    'inline bold lead too wide', 'prerequisite citation inside one file', 'unlinked step reference',
    'prose over eight lines', 'trailing blank line',
    'parallel section in another mood', 'heading without content', 'heading without a blank line above',
    'command spelled out in a mode', 'retired term', 'convention in both guides',
    'GraphQL without a REST gap', 'Projects classic interface', 'file value sent as text',
    'house rule no operation decides', 'ambiguous house rule', 'declared rule absent',
    'mode without a trigger phrase', 'hard-wrapped line',
    'list step in heading model', 'indented detail in heading model',
    'heading step sequence', 'procedure without heading steps', 'procedure preamble missing',
    'command contract links', 'fenced invocation in HTML model', 'malformed HTML invocation',
    'invocation outside a procedure', 'invocation outside command specification', 'invocation argument contract', 'unescaped HTML in invocation', 'operation call verb',
    'unwrapped shell invocation', 'duplicate command parameter prose', 'repeated procedure title',
    'executable step in Fields',
    'command span required', 'command link title', 'uncited command argument',
    'link to the entry point',
)
OPERATIONS = KINDS + ('review',)


def anchor_of(text):
    """GitHub's slug for a heading, which is what a fragment link must match."""
    return re.sub(r'[\s_]+', '-', re.sub(r'[^\w\s-]', '', text.strip().lower()))


def named(path, root):
    """A path as a finding names it: relative to the root given where it lies
    under it, and whole otherwise, since the roots checked together may have
    different parents and a citation may cross between them."""
    return path.relative_to(root) if path.is_relative_to(root) else path


def scan(path):
    """Each line with the fence state it sits in, and the file's headings."""
    return parse(path.read_text())


@dataclass(frozen=True)
class BlockSpans:
    """The lexical contexts shared by structural, citation and invocation checks."""
    fenced: list[bool]
    invocations: list[tuple[int, int]]
    errors: list[tuple[int, str]]
    openings: list[tuple[int, str]]
    spans: dict[int, str]

    @property
    def html_lines(self):
        return {index for start, end in self.invocations for index in range(start, end + 1)}


def scan_blocks(lines):
    """Fence and HTML boundaries from one lexical state, preserving every input line."""
    fenced, invocations, errors, openings = [], [], [], []
    spans = {}
    fence = None
    invocation = None
    for index, line in enumerate(lines):
        if fence:
            fenced.append(True)
            if re.fullmatch(r'\s*' + re.escape(fence[0]) + '{' + str(len(fence)) + r',}\s*', line):
                fence = None
            continue
        opening = re.match(r'^\s*<big><pre>', line)
        closing = re.search(r'</pre></big>\s*$', line)
        if invocation is not None:
            fenced.append(False)
            if opening:
                errors.append((index, 'nested invocation wrapper'))
            if closing:
                invocations.append((invocation, index))
                invocation = None
            continue
        if match := FENCE.match(line):
            fenced.append(True)
            fence = match[1]
            words = line.strip()[len(fence):].split()
            openings.append((index, words[0].lower() if words else ''))
            continue
        fenced.append(False)
        if opening:
            if closing:
                invocations.append((index, index))
            else:
                invocation = index
        elif closing:
            errors.append((index, 'closing invocation wrapper has no opening'))
        elif re.match(r'^\s*<(?:big|pre)(?:\s[^>]*)?>', line, re.I):
            errors.append((index, 'expected <big><pre>'))
        elif match := STANDALONE_SPAN.fullmatch(line):
            spans[index] = match[1]
    if invocation is not None:
        errors.append((invocation, 'invocation wrapper is not closed'))
        invocations.append((invocation, len(lines) - 1))
    return BlockSpans(fenced, invocations, errors, openings, spans)


def parse(text):
    """Unchanged text lines, Markdown-fence state and headings outside command payload."""
    lines = text.splitlines()
    blocks = scan_blocks(lines)
    commands = blocks.html_lines
    headings = [(index, len(match.group(1)), match.group(2))
                for index, line in enumerate(lines)
                if not blocks.fenced[index] and index not in commands and (match := HEADING.match(line))]
    return lines, blocks.fenced, headings


def frontmatter(lines):
    """Line indices of a leading YAML block, whose delimiters are not rules."""
    if not lines or lines[0].strip() != '---':
        return set()
    for index, line in enumerate(lines[1:], 1):
        if line.strip() == '---':
            return set(range(index + 1))
    return set()


def targets(path, lines, fenced):
    """Markdown links and argument bindings, with their source lines."""
    blocks = scan_blocks(lines)
    commands = blocks.html_lines
    for index, line in enumerate(lines):
        if fenced[index]:
            continue
        if index in commands:
            found = [match[2] for match in ARGUMENT_LINK.finditer(line)]
        elif index in blocks.spans:
            found = [match[2] for match in SPAN_ARGUMENT.finditer(blocks.spans[index])]
        else:
            found = LINK.findall(CODE_SPAN.sub('', line))
        for target in found:
            if '://' in target or target.startswith('mailto:') or PLACEHOLDER.search(target):
                continue
            yield index, target


def structure_at(directory, cache):
    """The structure governing a directory, from the nearest guide at or above
    it whose Sections section declares one, so a skill's contract reaches its
    files whether the check is given the skill, the tree holding it, or one
    directory of it. A tree with none gives an empty structure."""
    if directory not in cache:
        if guide := declaring_guide(directory):
            cache[directory] = section_table(guide)
        elif directory.parent == directory:
            cache[directory] = {}
        else:
            cache[directory] = structure_at(directory.parent, cache)
    return cache[directory]


def declaring_guide(directory):
    """The guide in a directory, or in its references/, holding a Sections
    section: the one place a skill declares its file structure."""
    return next((path for path in (directory / GUIDE, directory / 'references' / GUIDE)
                 if path.is_file() and any(anchor_of(title) == SECTIONS_TABLE for _, _, title in scan(path)[2])), None)


def section_table(guide):
    """The structure a guide's Sections table declares: one column per file
    selector and one row per option, each cell that option's value for that
    selector and a blank cell leaving it undeclared. Refused whole where the
    section holds no table or a row is malformed, and each entry where it
    states no sections, since a contract that names none would pass every file
    it covers."""
    lines, fenced, headings = parse(guide.read_text())
    start, level = next((index, level) for index, level, title in headings if anchor_of(title) == SECTIONS_TABLE)
    end = next((index for index, depth, _ in headings if index > start and depth <= level), len(lines))
    rows = [table_cells(line) for index, line in enumerate(lines[start + 1:end], start + 1)
            if not fenced[index] and line.lstrip().startswith('|') and not TABLE_RULE.fullmatch(line.strip())]
    if len(rows) < 2 or rows[0][0] != 'Option':
        raise ValueError(f'{guide}: Sections holds no table headed Option')
    selectors = rows[0][1:]
    structure = {selector: {} for selector in selectors}
    seen = set()
    for row in rows[1:]:
        option = row[0]
        if len(row) != len(rows[0]):
            raise ValueError(f'{guide}: Sections row {option!r} has {len(row)} cells, not {len(rows[0])}')
        if option in seen:
            raise ValueError(f'{guide}: Sections states {option!r} twice')
        seen.add(option)
        for selector, cell in zip(selectors, row[1:]):
            if cell:
                structure[selector][option] = option_value(guide, option, cell)
    for key, entry in structure.items():
        validate_structure_entry(guide, key, entry)
    return structure


def table_cells(line):
    """A table row's cells, stripped, with code-span backticks removed."""
    return [cell.strip().replace('`', '') for cell in line.strip().strip('|').split('|')]


def option_value(guide, option, cell):
    """One Sections cell read as its option's type: a comma-separated list, a
    level, yes or no, a map of `name: Verb` pairs, or a single word."""
    if option in LIST_OPTIONS:
        return [value.strip() for value in cell.split(',')]
    if option == 'section_level':
        if not cell.isdigit():
            raise ValueError(f'{guide}: section_level must be an integer from 1 to 6')
        return int(cell)
    if option in BOOLEAN_OPTIONS:
        if cell not in ('yes', 'no'):
            raise ValueError(f'{guide}: {option} must be yes or no')
        return cell == 'yes'
    if option == 'calls':
        pairs = [pair.split(':') for pair in cell.split(',')]
        if not all(len(pair) == 2 for pair in pairs):
            raise ValueError(f'{guide}: calls must map target directories to Apply or Follow')
        return {name.strip(): verb.strip() for name, verb in pairs}
    return cell


def validate_structure_entry(path, key, entry):
    """A complete typed file contract, refused before any selected file is checked."""
    if not isinstance(entry, dict) or not entry.get('sections'):
        raise ValueError(f'{path}: {key} states no sections')
    allowed = {'sections', 'required', 'procedures', 'steps', 'commands', 'contracts',
               'preamble', 'calls', 'link_roles', 'section_level', 'scoped_children'}
    unknown = set(entry) - allowed
    if unknown:
        raise ValueError(f'{path}: {key} has unknown options: {", ".join(sorted(unknown))}')
    if not key or '*' in key[1:] or '/' in key or key in {'.', '..'}:
        raise ValueError(f'{path}: invalid file selector {key!r}')
    level = entry.get('section_level', 2)
    if type(level) is not int or not 1 <= level <= 6:
        raise ValueError(f'{path}: {key} section_level must be an integer from 1 to 6')
    for field in ('sections', 'required', 'preamble', 'scoped_children'):
        if field not in entry:
            continue
        values = entry[field]
        if (not isinstance(values, list) or not all(isinstance(v, str) and v.strip() for v in values)
                or len(set(values)) != len(values) or (field == 'preamble' and not values)):
            raise ValueError(f'{path}: {key} {field} must be distinct nonempty strings')
    sections = entry['sections']
    if any(value not in sections for value in entry.get('required', ())):
        raise ValueError(f'{path}: {key} requires an undeclared section')
    for field in ('procedures', 'contracts'):
        if field in entry and (not isinstance(entry[field], str) or entry[field] not in sections):
            raise ValueError(f'{path}: {key} {field} must name a declared section')
    if 'link_roles' in entry and not isinstance(entry['link_roles'], bool):
        raise ValueError(f'{path}: {key} link_roles must be boolean')
    if 'steps' in entry and entry['steps'] != 'headings':
        raise ValueError(f'{path}: {key} steps must be headings')
    if 'commands' in entry and entry['commands'] not in ('html', 'span'):
        raise ValueError(f'{path}: {key} commands must be html or span')
    if entry.get('steps') == 'headings' and not entry.get('procedures'):
        raise ValueError(f'{path}: {key} heading steps need a procedure section')
    if any(field in entry for field in ('commands', 'contracts', 'preamble', 'calls')) and entry.get('steps') != 'headings':
        raise ValueError(f'{path}: {key} procedure options need heading steps')
    if 'calls' in entry:
        calls = entry['calls']
        if (not isinstance(calls, dict) or not calls or not all(
                isinstance(name, str) and name and '/' not in name and verb in ('Apply', 'Follow')
                for name, verb in calls.items())):
            raise ValueError(f'{path}: {key} calls must map target directories to Apply or Follow')


def contract(path, cache):
    """The entry covering this file: the one named for the file itself, the one
    named for the nearest directory holding it, up to the skill's own, or the
    one whose `*suffix` its name ends with. A file no entry covers has none."""
    structure = structure_at(path.parent, cache)
    if entry := structure.get(path.name):
        return entry
    for directory in path.parents:
        if entry := structure.get(directory.name):
            return entry
        if declaring_guide(directory):
            break
    return next((entry for key, entry in structure.items()
                 if len(key) > 1 and key.startswith('*') and path.name.endswith(key[1:])), None)


def specifications(lines, headings, entry=None):
    """Each command specification: a heading whose own text, ahead of its
    first sub-heading, holds a flush invocation in the file's declared
    format. An invocation indented into a list item belongs to that item.
    A numbered step holding
    its command is one: the step that runs the command writes it. A heading
    carrying numbered steps, as numbered headings beneath it or a numbered
    list in its own text, is a procedure, so an invocation it holds directly
    names no specification; below a file's sections, numbered detail after
    the invocation is the specification's own."""
    blocks = scan_blocks(lines)
    fenced = blocks.fenced
    if (entry or {}).get('commands') == 'html':
        starts = [start for start, _ in blocks.invocations]
    elif (entry or {}).get('commands') == 'span':
        starts = list(blocks.spans)
    else:
        starts = [index for index, language in blocks.openings if language in SHELL]
    starts = [start for start in starts if lines[start] == lines[start].lstrip()]
    commands = blocks.html_lines
    for position, (index, level, title) in enumerate(headings):
        following = headings[position + 1][0] if position + 1 < len(headings) else len(lines)
        if not any(index < start < following for start in starts):
            continue
        end = heading_end(headings, index, level, len(lines))
        if any(HEADING_STEP.match(name) for start, _, name in headings[position + 1:] if start < end):
            continue
        # A section carries its steps anywhere in its text; a sub-section's
        # numbered lines after its command are that command's detail.
        first = min(start for start in starts if index < start < following)
        last = following if level <= (entry or {}).get('section_level', 2) else first
        if any(ORDERED.match(lines[line]) for line in range(index + 1, last)
               if not fenced[line] and line not in commands):
            continue
        yield index, level, title


def in_step(headings, index):
    """Whether a heading is a numbered step or stands beneath one."""
    chain = []
    for start, level, title in headings:
        if start > index:
            break
        chain = [(depth, name) for depth, name in chain if depth < level] + [(level, title)]
    return any(HEADING_STEP.match(name) for _, name in chain)


def operation_specifications(lines, headings, entry=None):
    """Each specification standing as an operation of its own rather than
    written in a step, with the line indices it holds: its text states one
    command and sequences nothing, so the step layout governing a
    procedure's steps leaves it to the specification rules."""
    return {start: (title, set(range(start, heading_end(headings, start, level, len(lines)))))
            for start, level, title in specifications(lines, headings, entry)
            if not in_step(headings, start)}


def operation_lines(lines, headings, entry=None):
    """Line indices held by the specifications standing as operations."""
    return {index for _, held in operation_specifications(lines, headings, entry).values() for index in held}


def specification_spans(lines, headings, entry=None):
    """Line indices held by the file's command specifications, each running
    to the next heading of its own level or above."""
    spans = set()
    for start, level, _ in specifications(lines, headings, entry):
        spans.update(range(start, heading_end(headings, start, level, len(lines))))
    return spans


def procedure_spans(lines, fenced, headings, entry=None):
    """Execution regions selected by the file model. Heading models use the
    numbered step sections. List models use sections at the declared level
    carrying numbered steps, each running until the next heading of its own
    level or above, so the steps under a sub-heading belong to it. A declared
    procedure section also
    holds single-step procedures."""
    if (entry or {}).get('steps') == 'headings':
        return {index for start, level, title, end in procedure_headings(lines, headings, entry)
                if HEADING_STEP.match(title) for index in range(start, end)}
    section_level = (entry or {}).get('section_level', 2)
    commands = scan_blocks(lines).html_lines
    tops = [index for index, level, _ in headings if level <= section_level]
    spans = set()
    for position, start in enumerate(tops):
        end = tops[position + 1] if position + 1 < len(tops) else len(lines)
        body = range(start, end)
        named = (entry or {}).get('procedures')
        if (named and lines[start] == '#' * section_level + f' {named}') or any(
                ORDERED.match(lines[index]) and not fenced[index] and index not in commands for index in body):
            spans.update(body)
    return spans


def citations(paths, structures=None):
    """Which files cite each fragment of each file, and which of them run it.
    A file is a caller where a procedure of it carries the citation, and the
    same question is asked of every citing file."""
    structures = {} if structures is None else structures
    cited = {}
    called = {}
    for path in paths:
        entry = contract(path, structures) or structure_at(path.parent, structures).get('*')
        for _, target, kind in citation_kinds(path, entry):
            name, _, fragment = target.partition('#')
            if not fragment:
                continue
            destination = (path.parent / name).resolve() if name else path
            anchor = anchor_of(fragment)
            cited.setdefault(destination, {}).setdefault(anchor, set()).add(path)
            if kind == STEP:
                called.setdefault(destination, {}).setdefault(anchor, set()).add(path)
    return cited, called


HEADING_STEP = re.compile(r'^(\d+)\.\s+\S')
ARGUMENT_LINK = re.compile(r'\[\*\*([^*\]\n]+)\*\*\]\(' + LINK_DESTINATION + r'\)')
SPAN_ARGUMENT = re.compile(r'\[(<[^>\]\n]+>)\]\(' + LINK_DESTINATION + r'\)')
SPAN_PLACEHOLDER = re.compile(r'<[a-z][a-z0-9_-]*(?: [a-z0-9_-]+)*>')


def heading_end(headings, start, level, total):
    """The boundary before the next sibling or ancestor heading."""
    return next((index for index, depth, _ in headings if index > start and depth <= level), total)


def declared_command_sections(headings, total, entry):
    """Command catalog sections selected by a file's declared section set."""
    entry = entry or {}
    if entry.get('commands') or 'Commands' not in entry.get('sections', ()):
        return []
    return [(start, heading_end(headings, start, level, total))
            for start, level, title in headings
            if level == entry.get('section_level', 2) and title == 'Commands']


def procedure_headings(lines, headings, entry):
    """Headings inside the declared procedure section, with their boundaries."""
    section = entry.get('procedures')
    for start, level, title in headings:
        if level != 2 or title != section:
            continue
        end = heading_end(headings, start, level, len(lines))
        for index, depth, name in headings:
            if start < index < end:
                yield index, depth, name, heading_end(headings, index, depth, end)


def field_contract(path, target, section):
    """Whether a local heading link names a third-level field contract."""
    name, _, fragment = target.partition('#')
    if not fragment or '://' in name or name.startswith('mailto:'):
        return False
    destination = (path.parent / name).resolve() if name else path
    if not destination.is_file():
        return False
    current = ''
    for _, level, title in scan(destination)[2]:
        if level == 2:
            current = title
        if level == 3 and current == section and anchor_of(title) == anchor_of(fragment):
            return True
    return False


def link_role(match):
    """The semantic role identified by one Markdown link's symbol title."""
    title = re.search(r'\s+"((?:\\.|[^"\\])*)"\)$', match[0])
    return ROLE_TITLES.get(title[1], '') if title else ''


def role_links(lines, fenced):
    """Explicit role links in prose and bold invocation annotations, outside specimens."""
    commands = scan_blocks(lines).html_lines
    for index, line in enumerate(lines):
        if fenced[index]:
            continue
        matches = (ARGUMENT_LINK.finditer(line) if index in commands
                   else LINK.finditer(CODE_SPAN.sub('', line)))
        for match in matches:
            target = match[2] if index in commands else match[1]
            yield index, target, link_role(match), match[0]


def logical_command_lines(payload):
    """Unfold the invocation model’s token-boundary shell continuations."""
    return re.sub(r'\\\n[ \t]*', '', html.unescape(payload)).splitlines()


def command_target(path, target):
    """Whether a heading link names a declared command specification."""
    name, _, fragment = target.partition('#')
    if not fragment or '://' in name or name.startswith('mailto:'):
        return False
    destination = (path.parent / name).resolve() if name else path
    if not destination.is_file() or destination.suffix != '.md':
        return False
    entry = contract(destination, {}) or {}
    lines, _, headings = scan(destination)
    return any(anchor_of(title) == anchor_of(fragment)
               for _, _, title in specifications(lines, headings, entry))


def operation_target(path, target):
    """Whether a link selects a callable entry point or named procedure."""
    name, _, fragment = target.partition('#')
    if '://' in name or name.startswith('mailto:'):
        return False
    destination = (path.parent / name).resolve() if name else path
    if not destination.is_file() or destination.suffix != '.md':
        return False
    entry = contract(destination, {}) or {}
    if command_target(path, target):
        return True
    if not fragment:
        return entry.get('procedures') == 'Procedure' and entry.get('steps') == 'headings'
    lines, _, headings = scan(destination)
    for start, depth, title, end in procedure_headings(lines, headings, entry):
        if (depth == 3 and not HEADING_STEP.match(title)
                and anchor_of(title) == anchor_of(fragment)):
            return True
    return fragment == 'procedure' and entry.get('procedures') == 'Procedure'


def step_command(path, target):
    """Whether a heading link names a specification a step writes as its own
    text, which no other step runs."""
    name, _, fragment = target.partition('#')
    if not fragment or '://' in name or name.startswith('mailto:'):
        return False
    destination = (path.parent / name).resolve() if name else path
    if not destination.is_file() or destination.suffix != '.md':
        return False
    lines, _, headings = scan(destination)
    entry = contract(destination, {}) or {}
    return any(anchor_of(title) == anchor_of(fragment) and in_step(headings, start)
               for start, _, title in specifications(lines, headings, entry))


def link_roles(path, lines, fenced, entry):
    """Role titles select Field contracts."""
    if not entry or entry.get('commands') == 'span' or not (entry.get('link_roles') or entry.get('contracts')):
        return
    for index, target, role, source in role_links(lines, fenced):
        if role in ('input', 'output') and not field_contract(path, target, entry.get('contracts', 'Fields')):
            yield index, 'command contract links', source


def nested_item(lines, index):
    """Whether the line is a list item nested beneath the item that introduces it: indented by two
    spaces per level, in an unbroken run of list items whose nearest shallower item sits one level up."""
    match = BULLET.match(lines[index])
    depth = len(match[1]) if match and match[2] == ' ' else -1
    if depth < 2 or depth % 2:
        return False
    for above in range(index - 1, -1, -1):
        item = BULLET.match(lines[above])
        if not lines[above].strip() or not item or item[2] != ' ':
            return False
        if len(item[1]) < depth:
            return len(item[1]) == depth - 2
    return False


def heading_model(path, lines, fenced, headings, entry):
    """Findings selected by a heading-based procedure declaration."""
    if not entry or entry.get('steps') != 'headings':
        return
    inside = {index for start, level, title in headings
              if level == 2 and title == entry['procedures']
              for index in range(start, heading_end(headings, start, level, len(lines)))}
    commands = scan_blocks(lines).html_lines
    held = specification_spans(lines, headings, entry)
    operations = operation_lines(lines, headings, entry)
    scopes = list(procedure_headings(lines, headings, entry))
    steps = [(index, level, title, end) for index, level, title, end in scopes
             if HEADING_STEP.match(title)]
    for index, line in enumerate(lines):
        if index not in inside or fenced[index] or index in commands or index in operations:
            continue
        if ORDERED.match(line):
            yield index, 'list step in heading model', line.strip()
        if INDENTED.match(line) and not nested_item(lines, index):
            yield index, 'indented detail in heading model', line.strip()
    parents, groups = {}, {}
    for index, level, title in headings:
        if index in inside and HEADING_STEP.match(title):
            parent = parents.get(level - 1)
            groups.setdefault(parent, []).append((index, title))
            if parent is not None and re.sub(r'^\d+\.\s+', '', title) == lines[parent].lstrip('# '):
                yield index, 'repeated procedure title', title
        parents[level] = index
        for depth in [depth for depth in parents if depth > level]:
            del parents[depth]
    for group in groups.values():
        for expected, (index, title) in enumerate(group, 1):
            if int(HEADING_STEP.match(title)[1]) != expected:
                yield index, 'heading step sequence', f'expected {expected}. in this procedure'
    roots = [(index, level, title) for index, level, title in headings
             if level == 2 and title == entry['procedures']]
    # An operation several steps run may be one command specification, which
    # is its one action and takes no step heading.
    for index, level, title in roots:
        end = heading_end(headings, index, level, len(lines))
        if not any(index < start < end for start, _, _, _ in steps) and not any(
                index < start < end for start in operations):
            yield index, 'procedure without heading steps', title
    for index, level, title, end in scopes:
        if level == 3 and not HEADING_STEP.match(title) and index not in operations and not any(
                index < start < end for start, _, _, _ in steps):
            yield index, 'procedure without heading steps', title
    if required := entry.get('preamble'):
        title = next((index for index, level, _ in headings if level == 1), -1)
        end = next((index for index, level, _ in headings if index > title and level <= 2), len(lines))
        candidates = [index for index in range(title + 1, end)
                      if not fenced[index] and all(target in LINK.findall(lines[index]) for target in required)]
        if len(candidates) != 1:
            yield max(title, 0), 'procedure preamble missing', 'one intro line linking ' + ', '.join(required)
    if entry.get('commands') == 'html':
        for index, target, role, source in role_links(lines, fenced):
            if index in inside and index not in held and role in ('input', 'output'):
                yield index, 'command contract links', 'I/O roles belong to command specifications'
        specs = [(index, title, heading_end(headings, index, level, len(lines)))
                 for index, level, title in specifications(lines, headings, entry)]
        if entry.get('contracts'):
            invocations = scan_blocks(lines).invocations
            links = [(index, role) for index, _, role, _ in role_links(lines, fenced)
                     if not HEADING.match(lines[index])]
            for start, title, end in specs:
                # Each command holds the links of its own text, so a step writing
                # several carries every command's contract.
                held = [(first, last) for first, last in invocations if start < first and last < end]
                # A step writing several commands opens each with its bold title.
                labels = [index for index in range(start + 1, end)
                          if re.match(r'\*\*[^*]+\.\*\*  ', lines[index]) and not fenced[index]]
                if len(held) > 1 and len(labels) == len(held):
                    bounds, ends = [label - 1 for label in labels], labels[1:] + [end]
                else:
                    bounds = [start] + [last for _, last in held[:-1]]
                    ends = [first for first, _ in held[1:]] + [end]
                for number, (low, high) in enumerate(zip(bounds, ends) if held else [(start, end)], 1):
                    roles = {role for index, role in links if low < index < high}
                    label = title if len(held) < 2 else f'{title}, command {number}'
                    for role in ('input', 'output'):
                        if role not in roles:
                            yield start, 'command contract links', f'{label}: contextual {role} link required'
        yield from html_commands(path, lines, fenced, headings, entry, specs, inside)
    elif entry.get('commands') == 'span':
        yield from span_commands(path, lines, fenced, headings, entry, inside)
    if entry.get('calls') or entry.get('commands') == 'span':
        yield from operation_calls(path, lines, fenced, headings, entry,
                                   procedure_spans(lines, fenced, headings, entry))


def span_commands(path, lines, fenced, headings, entry, inside):
    """Standalone commands bind arguments through ordinary field links."""
    blocks = scan_blocks(lines)
    html_lines = blocks.html_lines
    for index, language in blocks.openings:
        if language in SHELL or language == 'tool':
            yield index, 'command span required', 'write the command between single backticks on one line'
    for index in sorted({start for start, _ in blocks.invocations} | {start for start, _ in blocks.errors}):
        yield index, 'command span required', 'write the command between single backticks on one line'
    for index, line in enumerate(lines):
        if fenced[index] or index in html_lines:
            continue
        if re.fullmatch(r'\s*`[^`]*', line):
            yield index, 'command span required', 'close the command on the same line'
        if any(link_role(match) for match in LINK.finditer(line)):
            yield index, 'command link title', 'link the field or operation without a role title'
    specs = [(start, heading_end(headings, start, level, len(lines)))
             for start, level, _ in specifications(lines, headings, entry)]
    for index in blocks.spans:
        if index not in inside:
            yield index, 'invocation outside a procedure', 'place the specification in the step that runs it'
        elif not any(start < index < end for start, end in specs):
            yield index, 'invocation outside command specification', 'write the command in the step that runs it'
    for start, end in specs:
        commands = [index for index in blocks.spans if start < index < end]
        if not in_step(headings, start) and len(commands) != 1:
            yield start, 'command span required', 'an operation owns one command'
        prose = {index: CODE_SPAN.sub('', lines[index]) for index in range(start + 1, end)
                 if not fenced[index] and index not in blocks.spans}
        references = {target for line in prose.values() for target in LINK.findall(line)}
        fields = entry.get('contracts', 'Fields')
        previous = start
        for index in commands:
            if entry.get('contracts'):
                results = (link[1] for position, line in prose.items() if previous < position < index
                           for phrase in RESULT_PHRASE.finditer(line)
                           if (link := LINK.match(line, phrase.end())))
                if not any(target.partition('#')[2] != 'failure' and field_contract(path, target, fields)
                           for target in results):
                    yield index, 'command contract links', 'name the linked result before the command'
            previous = index
            command = blocks.spans[index]
            unbound = SPAN_ARGUMENT.sub('', command)
            for match in SPAN_PLACEHOLDER.finditer(unbound):
                yield index, 'invocation argument contract', f'{match[0]} needs a Markdown link to its field'
            for match in SPAN_ARGUMENT.finditer(command):
                if not field_contract(path, match[2], fields):
                    yield index, 'invocation argument contract', match[2]
                if match[2] not in references:
                    yield index, 'uncited command argument', match[2]


def html_commands(path, lines, fenced, headings, entry, specs, inside):
    """Invocation syntax and contracts within named command specifications,
    each standing in the procedure that runs it."""
    lexical = scan_blocks(lines)
    blocks, errors = lexical.invocations, lexical.errors
    for index, detail in errors:
        yield index, 'malformed HTML invocation', detail
    for index, language in fence_openings(lines):
        if language in SHELL or language == 'tool':
            yield index, 'fenced invocation in HTML model', language or 'unlabelled'
    # An operation states one command; a step may run several, each its own invocation.
    for first, title, _ in specs:
        own = next((index for index, _, _ in headings if index > first), len(lines))
        if not in_step(headings, first) and sum(first < start <= end < own for start, end in blocks) != 1:
            yield first, 'malformed HTML invocation', title + ': exactly one invocation required'
    for start, end in blocks:
        if start not in inside:
            yield start, 'invocation outside a procedure', 'place the specification in the step that runs it'
        elif not any(index < start <= end < stop for index, _, stop in specs):
            yield start, 'invocation outside command specification', 'write the command in the step that runs it'
        if lines[start] != lines[start].lstrip():
            yield start, 'indented detail in heading model', 'invocation wrapper must be flush'
        payload = '\n'.join(lines[start:end + 1]).strip()
        payload = payload.removeprefix('<big><pre>').removesuffix('</pre></big>')
        if not payload.strip():
            yield start, 'malformed HTML invocation', 'invocation is empty'
        for index in range(start, end + 1):
            literal = lines[index]
            if index == start:
                literal = literal.removeprefix('<big><pre>')
            if index == end:
                literal = literal.removesuffix('</pre></big>')
            if re.search(r'[<>]', literal):
                yield index, 'unescaped HTML in invocation', 'encode literal angle brackets as &lt; and &gt;'
            for match in ARGUMENT_LINK.finditer(lines[index]):
                role = link_role(match)
                if not field_contract(path, match[2], entry.get('contracts', 'Fields')):
                    yield index, 'invocation argument contract', match[2]
                if entry.get('link_roles') and role not in ('input', 'output'):
                    yield index, 'invocation argument contract', 'argument links identify their input/output role'
            visible = html.unescape(ARGUMENT_LINK.sub(lambda match: match[1], lines[index])).strip()
            if entry.get('link_roles') and len(visible) > 120 and not visible.endswith('\\'):
                try:
                    words = shlex.split(visible)
                except ValueError:
                    words = []
                if sum(word.startswith('--') or (word.startswith('-') and len(word) == 2) for word in words) >= 2:
                    yield index, 'unwrapped shell invocation', 'split option/value groups with shell continuations'
            ordinary = ARGUMENT_LINK.sub('', lines[index])
            for match in LINK.finditer(ordinary):
                if field_contract(path, match[1], entry.get('contracts', 'Fields')):
                    yield index, 'invocation argument contract', 'contract-backed arguments use bold links'

    if entry.get('link_roles'):
        for start, _, end in specs:
            parameters = {match[2] for first, last in blocks if start < first <= last < end
                          for index in range(first, last + 1) for match in ARGUMENT_LINK.finditer(lines[index])}
            for index in range(start + 1, end):
                if fenced[index] or index in lexical.html_lines:
                    continue
                matches = list(LINK.finditer(lines[index]))
                bare = LINK.sub('', lines[index])
                if len(matches) >= 2 and all(match[1] in parameters for match in matches) and re.fullmatch(
                        r'(?:- )?Run (?:the following|the|this) command using[\s,.]*(?:and[\s,.]*)*', bare):
                    yield index, 'duplicate command parameter prose', 'command annotations already bind these parameters'


def operation_calls(path, lines, fenced, headings, entry, inside):
    """Check actual calls in steps, allowing command-span operations to supply the action."""
    commands = scan_blocks(lines).html_lines
    held = operation_lines(lines, headings, entry)
    for index, line in enumerate(lines):
        if index not in inside or index in commands or index in held or fenced[index]:
            continue
        text = CODE_SPAN.sub('', line)
        for match in LINK.finditer(text):
            before = text[:match.start()]
            if entry.get('commands') == 'span':
                if ((ACTION_PREFIX.search(before) or re.search(r'\b(?:Apply|Follow|Run)\s+$', before))
                        and step_command(path, match[1])):
                    yield index, 'operation call verb', f'{match[0]} names a step command; give shared commands an operation'
                    continue
                if not entry.get('calls'):
                    continue
            name, _, fragment = match[1].partition('#')
            destination = (path.parent / name).resolve() if name else path
            command = command_target(path, match[1])
            verb = 'Apply' if command else entry['calls'].get(destination.parent.name)
            if not verb or not destination.is_file():
                continue
            if operation_target(path, match[1]) and not re.search(r'\b' + re.escape(verb) + r'\s+$', before):
                yield index, 'operation call verb', f'{verb} {match[0]}'


def command_interfaces(path, root, lines, fenced, headings, entry):
    """Interface evidence belongs to the specification containing an invocation."""
    if not entry or entry.get('commands') not in ('html', 'span'):
        return []
    blocks = scan_blocks(lines)
    spans = ([(index, index) for index in blocks.spans] if entry['commands'] == 'span' else blocks.invocations)
    specs = [(start, title, heading_end(headings, start, level, len(lines)))
             for start, level, title in specifications(lines, headings, entry)]
    found = []
    for start, title, end in specs:
        command_lines = [index for first, last in spans if start < first and last < end
                         for index in range(first, last + 1)]
        graphql = any(GRAPHQL.search(lines[index]) or any(
            GRAPHQL.search(script.read_text()) for script in script_of(path, lines[index]))
                      for index in command_lines)
        if graphql and not any(not fenced[index] and index not in command_lines
                               and REST_GAP.match(lines[index]) for index in range(start + 1, end)):
            found.append(finding(path, root, start, 'GraphQL without a REST gap', title))
    return found



def check(path, root, cache, structures=None, cited=None, called=None):
    lines, fenced, headings = scan(path)
    skip = frontmatter(lines)
    blocks = scan_blocks(lines)
    commands = blocks.html_lines | blocks.spans.keys()
    specimens = [fenced[index] or index in commands for index in range(len(lines))]
    found = []

    def report(index, kind, detail=''):
        found.append(finding(path, root, index, kind, detail))

    def anchors(target):
        if target not in cache:
            counts = Counter(anchor_of(title) for _, _, title in scan(target)[2])
            cache[target] = {slug for slug, count in counts.items() if count == 1}
        return cache[target]

    skill = skill_of(path)
    entry_point = (skill / 'SKILL.md').resolve() if skill else None

    previous = 0
    for index, level, title in headings:
        if previous and level > previous + 1:
            report(index, 'heading jump', f'h{previous} to h{level}')
        previous = level

    # A specification stands in the step that runs it, so a Commands section
    # is a second home for it. A skill's guide states how specifications are
    # written, under a Commands section of its rules.
    structures = {} if structures is None else structures
    entry = contract(path, structures)
    fallback = structure_at(path.parent, structures).get('*')
    effective = entry or fallback
    catalog = declared_command_sections(headings, len(lines), effective)
    if path.name != GUIDE:
        level = (effective or {}).get('section_level', 2) if path.name != 'SKILL.md' else 2
        for index, depth, title in headings:
            if depth == level and anchor_of(title) == 'commands' and (path.name == 'SKILL.md' or not catalog):
                report(index, 'Commands section', 'place each specification in the step that runs it')
    # A skill's entry point holds no command, so a specification there is
    # reported whatever cites it. Elsewhere, in a file its skill declares a
    # structure for, an operation specification nothing cites has no reader;
    # a step's own command is read with its step.
    if path.name == 'SKILL.md':
        for index, language in fence_openings(lines):
            if language in SHELL:
                report(index, 'command specification in the entry point', lines[index].strip())
        for start, _ in scan_blocks(lines).invocations:
            report(start, 'command specification in the entry point', lines[start].strip())
        for index in blocks.spans:
            report(index, 'command specification in the entry point', lines[index].strip())
    for index, _, title in specifications(lines, headings, effective):
        if path.name == 'SKILL.md':
            continue
        if (effective and cited is not None and not in_step(headings, index)
              and not cited.get(path, {}).get(anchor_of(title))):
            report(index, 'command specification nothing cites', title)
        callers = (called or {}).get(path, {}).get(anchor_of(title), ())
        if any(start < index < end for start, end in catalog) and len(callers) == 1 and path not in callers:
            report(index, 'command specification with one caller', f'{title}, cited from {named(next(iter(callers)), root)}')

    # The top-level sections of a file carrying a procedure are a named set in
    # a named order, and its procedure is the one named Procedure, so the reader
    # knows what the file holds before opening it. What the file carries selects
    # it: a catalog, a context file and a contract file state what a procedure
    # consults, and nothing about them is a sequence. A skill's entry point
    # takes its declared entry set or the shared guideline set. Where the skill
    # declares a contract for the file, that contract is the set, and the file
    # takes it whether or not it carries a step. Any other file carrying a step
    # takes the skill's `*` entry, and a skill declaring none has named no set
    # for it.
    measured = ()
    if path.name == 'SKILL.md':
        declared = structure_at(path.parent, structures)
        entry_set = declared.get(path.name) or declared.get('*SKILL.md')
        measured = sections_against(headings, tuple(entry_set['sections']) if entry_set else ENTRY_SECTIONS,
                                    tuple(entry_set.get('required', ())) if entry_set else (),
                                    entry_set.get('section_level', 2) if entry_set else 2)
    elif entry:
        measured = sections_against(headings, tuple(entry['sections']),
                                    tuple(entry.get('required', ())), entry.get('section_level', 2))
    elif procedure_spans(lines, fenced, headings, fallback):
        if fallback:
            measured = sections_against(headings, tuple(fallback['sections']),
                                        tuple(fallback.get('required', ())), fallback.get('section_level', 2))
        else:
            report(0, 'procedure file with no structure entry', "declare its sections in its skill guide's Sections table")
    for index, kind, detail in measured:
        report(index, kind, detail)

    for index, target in targets(path, lines, fenced):
        name, _, fragment = target.partition('#')
        destination = (path.parent / name).resolve() if name else path
        if not destination.is_file():
            report(index, 'unresolved link', target)
        elif fragment and destination.suffix == '.md' and anchor_of(fragment) not in anchors(destination):
            report(index, 'unresolved anchor', target)
        # The entry point is the skill's compilation entry: a link to it from a
        # file it reaches forms a cycle that pulls the entry into its own bundle.
        if destination != path and destination == entry_point:
            report(index, 'link to the entry point', target)

    for index, line in enumerate(lines):
        if specimens[index] or index in skip or RULE.match(line):
            continue
        if match := BULLET.match(line):
            gap, rest = match.group(2), match.group(3)
            if not rest.strip():
                report(index, 'empty bullet')
            elif not gap:
                report(index, 'bullet without a space', line.strip()[:60])
            elif FENCE.match(rest):
                report(index, 'bullet holding a code fence', line.strip()[:60])
            elif BULLET.match(rest):
                report(index, 'bullet holding a bullet', line.strip()[:60])
        if (BOLD_LEAD.match(line) and not BARE_LEAD.match(line)
                and '{{' not in line and len(line) > LEAD_WIDTH):
            report(index, 'inline bold lead too wide', f'{len(line)} characters, limit {LEAD_WIDTH}')

        # A prerequisite citation asserts the reader already holds a section.
        # Within one file position carries that, so the citation states an
        # order the reader has passed and the section it names must be elsewhere.
        for sentence in PREREQUISITE.findall(CODE_SPAN.sub('', line)):
            for target in LINK.findall(sentence):
                name, _, fragment = target.partition('#')
                if not fragment or PLACEHOLDER.search(target):
                    continue
                destination = (path.parent / name).resolve() if name else path
                if destination == path:
                    report(index, 'prerequisite citation inside one file', target)

    for index, reference in unlinked_steps(lines, specimens, headings, skip):
        report(index, 'unlinked step reference', reference)

    # Bounded prose: the prose lines of one run, lists and tables excluded
    # because each is one structure and is not split to meet the limit. Each
    # paragraph is one line, so the blank line between two continues the run.
    run = 0
    start = 0
    for index, line in enumerate(lines):
        if not line.strip() and not specimens[index]:
            continue
        structural = (specimens[index] or index in skip
                      or line.lstrip().startswith(('-', '|', '>', '#', '*'))
                      or INDENTED.match(line))
        if structural:
            run = 0
            continue
        start = index if run == 0 else start
        run += 1
        if run == PROSE_LIMIT + 1:
            report(start, 'prose over eight lines', 'split into named sub-sections')

    # A heading flush against the line above it can be read into that line's
    # list item or paragraph, losing its section and anchor to a strict reader.
    # The file's first line and the close of its frontmatter have nothing
    # above them to absorb it.
    for index, _, title in headings:
        if index in skip:
            continue
        if index and lines[index - 1].strip() and index - 1 not in skip:
            report(index, 'heading without a blank line above', title)

    for index, detail in mixed_moods(lines, specimens, headings, effective):
        report(index, 'parallel section in another mood', detail)

    if lines and not lines[-1].strip():
        report(len(lines) - 1, 'trailing blank line')

    for index, title in empty_sections(lines, headings):
        report(index, 'heading without content', title)

    for index, slug, first in duplicate_anchors(headings, effective):
        report(index, 'duplicate anchor', f'{slug}, also at line {first + 1}')

    if path.name == 'SKILL.md':
        for index, name in untriggered_modes(lines, headings, skip):
            report(index, 'mode without a trigger phrase', name)
    for index, text in hard_wraps(lines, specimens, headings, skip):
        report(index, 'hard-wrapped line', text)
    for index, kind, detail in link_roles(path, lines, fenced, entry):
        report(index, kind, detail)

    for index, kind, detail in heading_model(path, lines, fenced, headings, entry):
        report(index, kind, detail)
    for index, detail in fields_steps(path, lines, fenced, headings, entry):
        report(index, 'executable step in Fields', detail)
    return found


def unlinked_steps(lines, specimens, headings, skip):
    """Step references outside a link whose step has a numbered heading in
    the file: a number that heads a step, or a name whose last word is in a
    step title. A reference to a step without a heading names nothing to link."""
    numbers, words = set(), set()
    for _, _, title in headings:
        if match := STEP_HEADING.match(title):
            numbers.add(match.group(1))
            words.update(match.group(2).lower().replace('-', ' ').split())
    for index, line in enumerate(lines):
        if specimens[index] or index in skip or HEADING.match(line):
            continue
        text = LINK.sub('', CODE_SPAN.sub('', line))
        for match in STEP_NUMBER.finditer(text):
            if match.group(1) in numbers:
                yield index, match.group(0)
        for match in STEP_NAME.finditer(text):
            if set(match.group(1).lower().split('-')) <= words:
                yield index, match.group(0)


def finding(path, root, index, kind, detail=''):
    """One finding, of a kind the check registers, so every rule a
    `rules.json` names a kind for reaches a check that reports it."""
    if kind not in KINDS:
        raise KeyError(f'unregistered finding kind: {kind}')
    return (str(named(path, root)), index + 1, kind, detail)


def fence_openings(lines):
    """Each Markdown fence opening and language outside HTML command payload."""
    yield from scan_blocks(lines).openings


def mode_commands(path, root, structures):
    """Commands check: a mode's command stands in the step that runs it, or in
    an operation of its procedure those steps run, so a shell or unlabelled
    block in a mode file anywhere else, its procedure's preamble included, is
    a command spelled out where no step runs it. A mode file is named
    `<mode>-mode.md`, as the guidelines name it."""
    if not path.name.endswith('-mode.md'):
        return []
    entry = contract(path, structures)
    if (entry or {}).get('commands') == 'html':
        return []
    lines, fenced, headings = scan(path)
    entry = entry or structure_at(path.parent, structures).get('*')
    catalog = declared_command_sections(headings, len(lines), entry)
    specifications_in_catalog = specification_spans(lines, headings, entry) if catalog else set()
    steps = procedure_spans(lines, fenced, headings, entry)
    level = (entry or {}).get('section_level', 2)

    def held(index):
        # In a step's list item, or in an operation under the procedure.
        enclosing = max(((start, depth) for start, depth, _ in headings if start < index),
                        default=(None, 0))
        return lines[index] != lines[index].lstrip() or enclosing[1] > level

    return [finding(path, root, index, 'command spelled out in a mode', lines[index].strip())
            for index, language in fence_openings(lines)
            if language in SHELL and (index not in steps or not held(index))
            and not (index in specifications_in_catalog and any(start < index < end for start, end in catalog))]


def declaration_at(directory, name, cache, read):
    """The nearest declaration file of a name at or above a directory, read
    once, empty where none stands."""
    key = (directory, name)
    if key not in cache:
        path = directory / name
        if path.is_file():
            cache[key] = read(path)
        elif directory.parent == directory:
            cache[key] = {}
        else:
            cache[key] = declaration_at(directory.parent, name, cache, read)
    return cache[key]


def vocabulary(path):
    """One skill's vocabulary: each concept's term mapped to the terms it
    retires, refused whole where it is not that shape."""
    try:
        terms = json.loads(path.read_text())
    except json.JSONDecodeError as error:
        raise ValueError(f'{path}: {error}') from error
    if not isinstance(terms, dict) or not all(
            isinstance(retired, list) and all(isinstance(term, str) for term in retired)
            for retired in terms.values()):
        raise ValueError(f'{path}: maps no term to a list of retired terms')
    return {term: [(old, re.compile(r'(?<![\w-])' + re.escape(old) + r'(?![\w-])')) for old in retired]
            for term, retired in terms.items()}


def retired_terms(path, root, cache):
    """Vocabulary check: a concept carries the one term its skill's
    `vocabulary.json` names, so a retired term is reported in the skill's
    markdown outside code, and anywhere in a script, identifiers included."""
    terms = declaration_at(path.parent, VOCABULARY, cache, vocabulary)
    if not terms:
        return []
    if path.suffix == '.md':
        lines, fenced, _ = scan(path)
        commands = scan_blocks(lines).html_lines
        lines = ['' if fenced[index] or index in commands else CODE_SPAN.sub('', line)
                 for index, line in enumerate(lines)]
    else:
        lines = path.read_text().splitlines()
    return [finding(path, root, index, 'retired term', f'{old} for {term}')
            for index, line in enumerate(lines)
            for term, retired in terms.items()
            for old, pattern in retired if pattern.search(line)]


def labelled_rules(path):
    """A guide's house rules: each top-level bullet opening with a bold label,
    keyed by the anchors of its section and its label, with its line."""
    lines, fenced, _ = scan(path)
    section = ''
    commands = scan_blocks(lines).html_lines
    for index, line in enumerate(lines):
        if fenced[index] or index in commands:
            continue
        if line.startswith('## '):
            section = anchor_of(line[3:])
        elif match := RULE_LABEL.match(line):
            yield f'{section}/{anchor_of(match[1])}', index


def skill_of(path):
    """The folder holding the skill a file belongs to: the nearest one at or
    above it carrying a SKILL.md."""
    return next((folder for folder in path.parents if (folder / 'SKILL.md').is_file()), None)


def shared_guide(path):
    """The shared guide binding the skill a file belongs to, in the folder
    holding that skill, where it stands."""
    skill = skill_of(path)
    guide = skill.parent / GUIDE if skill else None
    return guide if guide and guide.is_file() else None


def doubled_conventions(path, root):
    """Guides check: a convention has one home, so a rule a skill's guide
    states under the label and section title of a shared rule is reported."""
    shared = shared_guide(path)
    if path.name != GUIDE or not shared or shared == path:
        return []
    homes = {key: index for key, index in labelled_rules(shared)}
    return [finding(path, root, index, 'convention in both guides',
                    f'{key}, stated in {named(shared, root)}:{homes[key] + 1}')
            for key, index in labelled_rules(path) if key in homes]


def script_of(path, line):
    """Each skill script a command line runs, resolved against the folders
    above the file holding it."""
    for name in SCRIPT.findall(line):
        script = next((folder / name for folder in path.parents if (folder / name).is_file()), None)
        if script:
            yield script


def interfaces(path, root, structures):
    """GitHub commands carry REST-gap evidence in their governing specification
    or execution step when they send GraphQL, including through a script.
    Every trace of Projects (classic) is reported, and so is a command block
    sending an @path value under a flag that sends it as text."""
    lines, fenced, headings = scan(path) if path.suffix == '.md' else (
        path.read_text().splitlines(), [], [])
    found = [finding(path, root, index, 'Projects classic interface', match[0])
             for index, line in enumerate(lines) if (match := CLASSIC.search(line))]
    if path.suffix != '.md':
        return found
    blocks = scan_blocks(lines)
    entry = contract(path, structures)
    commands = blocks.html_lines | (blocks.spans.keys() if (entry or {}).get('commands') == 'span' else set())
    found += [finding(path, root, index, 'file value sent as text', match[0].strip())
              for index, line in enumerate(lines)
              if (fenced[index] or index in commands) and (match := TEXT_FILE_VALUE.search(line))]
    found += command_interfaces(path, root, lines, fenced, headings, entry)
    total = len(lines)
    entry = entry or structure_at(path.parent, structures).get('*')
    if (entry or {}).get('commands') in ('html', 'span'):
        return found
    for start, level, title in specifications(lines, headings, entry):
        span = range(start, heading_end(headings, start, level, total))
        graphql = any(fenced[index] and (GRAPHQL.search(lines[index]) or any(
            GRAPHQL.search(script.read_text()) for script in script_of(path, lines[index])))
            for index in span)
        if graphql and not any(REST_GAP.match(lines[index]) for index in span):
            found.append(finding(path, root, start, 'GraphQL without a REST gap', title))
    held = specification_spans(lines, headings, entry)
    for index, language in fence_openings(lines):
        if language not in SHELL or index in held or lines[index] != lines[index].lstrip():
            continue
        start = max((heading for heading, _, _ in headings if heading < index), default=-1)
        stop = next((heading for heading, _, _ in headings if heading > index), total)
        end = next((later for later in range(index + 1, total) if not fenced[later]), total)
        graphql = any(GRAPHQL.search(lines[line]) or any(
            GRAPHQL.search(script.read_text()) for script in script_of(path, lines[line]))
            for line in range(index, end))
        if graphql and not any(REST_GAP.match(lines[line]) for line in range(start + 1, stop)):
            found.append(finding(path, root, index, 'GraphQL without a REST gap', lines[index].strip()))
    for first, last in list_item_blocks(lines, fenced):
        graphql = any(GRAPHQL.search(lines[index]) or any(
            GRAPHQL.search(script.read_text()) for script in script_of(path, lines[index]))
            for index in range(first, last))
        item = list_item(lines, fenced, first)
        if graphql and item and not any(REST_GAP.match(lines[index]) for index in range(*item)):
            found.append(finding(path, root, item[0], 'GraphQL without a REST gap', lines[item[0]].strip()[:60]))
    return found


def list_item_blocks(lines, fenced):
    """Each indented shell block, a specification nested in a list item, as
    its opening and closing line indices."""
    for index, language in fence_openings(lines):
        if language in SHELL and lines[index] != lines[index].lstrip():
            end = next((later for later in range(index + 1, len(lines)) if not fenced[later]), len(lines))
            yield index, end


def list_item(lines, fenced, index):
    """The span of the list item a nested line belongs to: the nearest item
    above it opening shallower than the line, up to the next line opening at
    that depth or shallower."""
    depth = len(lines[index]) - len(lines[index].lstrip())
    for above in range(index - 1, -1, -1):
        line = lines[above]
        if fenced[above] or not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        if HEADING.match(line):
            return None
        if indent < depth and (BULLET.match(line) or ORDERED.match(line.lstrip())):
            end = next((later for later in range(index + 1, len(lines))
                        if lines[later].strip() and not fenced[later]
                        and len(lines[later]) - len(lines[later].lstrip()) <= indent), len(lines))
            return above, end
    return None


def rule_operations(path):
    """A guide's `rules.json`: each rule key mapped to the operations that
    decide it, refused whole where it is not that shape."""
    try:
        rules = json.loads(path.read_text())
    except json.JSONDecodeError as error:
        raise ValueError(f'{path}: {error}') from error
    if not isinstance(rules, dict) or not all(
            isinstance(operations, list) and operations for operations in rules.values()):
        raise ValueError(f'{path}: maps no rule to a list of operations')
    return rules


def undecided_rules(guide, root):
    """Rules check: each house rule a guide states names, in the `rules.json`
    beside it, the operations that decide it: the kinds this check reports,
    or the review against the guidelines. Prose that is no labelled rule
    states no rule, so it names nothing."""
    declared = guide.parent / RULES
    operations = rule_operations(declared) if declared.is_file() else {}
    found = []
    seen = {}
    for key, index in labelled_rules(guide):
        if key in seen:
            found.append(finding(guide, root, index, 'ambiguous house rule', f'{key}, also at line {seen[key] + 1}'))
            continue
        seen[key] = index
        unknown = [name for name in operations.get(key, ()) if name not in OPERATIONS]
        if key not in operations or unknown:
            found.append(finding(guide, root, index, 'house rule no operation decides',
                                 key + (f', naming {", ".join(unknown)}' if unknown else '')))
    found += [finding(declared, root, 0, 'declared rule absent', key)
              for key in operations if key not in seen]
    return found


def sections_against(headings, allowed, required=(), section_level=2):
    """Each departure of a file's top-level sections from a named set: a
    section outside it, one standing ahead of a section the set places before
    it, and a required one the file lacks, each with the line index it stands
    on, its kind and its detail."""
    sections = [(index, title.strip()) for index, level, title in headings if level == section_level]
    rank = -1
    for index, title in sections:
        if title not in allowed:
            yield index, 'section outside the set', title
            continue
        place = allowed.index(title)
        if place < rank:
            yield index, 'sections out of order', f'{allowed[place]} after {allowed[rank]}'
        rank = max(rank, place)
    carried = {title for _, title in sections}
    for title in required:
        if title not in carried:
            yield 0, 'section missing', title


def empty_sections(lines, headings):
    """Each heading whose section holds nothing but blank lines. A section runs
    to the next heading of its own level or above, so one whose body is its
    sub-sections has content, and a fenced example under a heading is content
    like any other line."""
    for position, (start, level, title) in enumerate(headings):
        end = next((index for index, depth, _ in headings[position + 1:]
                    if depth <= level), len(lines))
        if not any(line.strip() for line in lines[start + 1:end]):
            yield start, title


def description(lines, skip):
    """The frontmatter's description as one string, a folded or literal block
    joined at its line breaks, since YAML reads it as one value."""
    text = []
    inside = False
    for index in sorted(skip)[1:-1]:
        line = lines[index]
        if match := DESCRIPTION.match(line):
            inside = True
            if match[1] not in BLOCK_SCALARS:
                text.append(match[1].strip('\'"'))
        elif inside and line[:1].isspace():
            text.append(line.strip())
        else:
            inside = False
    return ' '.join(text)


def modes(lines, headings):
    """Each mode an entry point lists: a top-level bullet under its Modes
    section whose name, bold or plain, links the mode's file, with the line it
    stands on."""
    start = next((index for index, level, title in headings
                  if level == 2 and anchor_of(title) == 'modes'), None)
    if start is None:
        return
    end = next((index for index, level, _ in headings if index > start and level <= 2), len(lines))
    for index in range(start, end):
        if match := MODE.match(lines[index]):
            yield index, match[2]


def untriggered_modes(lines, headings, skip):
    """Each mode the description carries no trigger phrase for. The description
    alone decides whether the skill loads, so a request reaches a mode only
    through a phrase there naming it by its own word: "audit workflow X"
    reaches Audit. A word carries the mode where it opens with the mode's name,
    a final "e" dropped, so "revising" carries Revise."""
    words = description(lines, skip).lower()
    for index, name in modes(lines, headings):
        stems = [word.lower().removesuffix('e') for word in re.findall(r'\w+', name)]
        if not re.search(r'\b' + r'\w*\W+'.join(map(re.escape, stems)) + r'\w*', words):
            yield index, name


def hard_wraps(lines, fenced, headings, skip):
    """Each paragraph or list item carried past its first line. Every item is
    one line and the editor wraps, so a line that a following line continues,
    rather than a new block opening, is hard-wrapped. A bold label standing
    alone takes its body on the next line, which is the one continuation the
    layout gives a line."""
    titled = {index for index, _, _ in headings}
    wrapped = False
    for index in range(len(lines) - 1):
        line, following = lines[index], lines[index + 1]
        continues = not (
            fenced[index] or fenced[index + 1] or index in skip or index + 1 in skip
            or index in titled or not line.strip() or not following.strip()
            or RULE.match(line) or RULE.match(following) or line.lstrip().startswith(('|', '<'))
            or BLOCK_START.match(following) or BARE_LABEL.match(line))
        if continues and not wrapped:
            yield index, line.strip()[:60]
        wrapped = continues


INSTRUCTIONS = {'Use', 'Select', 'Apply', 'Follow', 'Read', 'Run', 'Check', 'Include',
                'Inspect', 'Trace', 'Call', 'Record', 'Keep', 'Add', 'Write', 'See'}
SUBJECTS = {'The', 'A', 'An', 'Each', 'Every', 'This', 'These', 'That', 'Those', 'Its',
            'Their', 'No', 'Any', 'All', 'One', 'It', 'They', 'Both', 'Neither', 'Either'}
ADVERBIALS = {'For', 'When', 'Where', 'If', 'Once', 'After', 'Before', 'In', 'On', 'With',
              'Unless', 'While', 'Within', 'Under', 'Without', 'At'}
PREPOSITIONS = {'for', 'with', 'from', 'to', 'on', 'in', 'over', 'against', 'under', 'at',
                'by', 'across', 'into', 'through', 'then'}
LINK_RUN = re.compile(r'^\x00(?:\s*(?:,\s*(?:and\s+|or\s+)?|and\s+|or\s+)\x00)*\s*(\w*)')


def mood(sentence, verbs):
    """The mood a section's opening sentence is stated in: 'directs' where it
    tells the reader what to do, 'states' where it says what holds, and None
    where its first words decide neither. A leading adverbial phrase sets a
    condition rather than the mood, so the clause after it is read. A run of
    links opening the sentence is its subject where a verb follows, and is a
    command used as the verb where a preposition follows."""
    text = LINK.sub('\x00', CODE_SPAN.sub('\x01', sentence)).strip()
    words = text.split()
    if words and words[0] in ADVERBIALS and ',' in text:
        text = text.split(',', 1)[1].strip()
    if text.startswith('\x00'):
        follower = LINK_RUN.match(text).group(1)
        if not follower:
            return None
        return 'directs' if follower in PREPOSITIONS else 'states'
    first = text.split(' ', 1)[0].strip('*_')
    if first in verbs:
        return 'directs'
    if first in SUBJECTS:
        return 'states'
    return None


def mixed_moods(lines, fenced, headings, entry=None):
    """Each section stated in another mood than its parallel siblings. Sibling
    headings whose titles end in the same word, such as Main Coverage and
    Docker Coverage, state the same kind of thing, so they open in one mood:
    each says what holds, or each directs the reader. The first sibling whose
    mood its opening sentence decides sets the mood the others follow. A
    command specification's title opens with the verb it performs, so those
    verbs read as instructions alongside the common ones. A specification
    states one command and an operation sequences several, so the two are
    different kinds of section whatever their titles share."""
    held = {index: title for index, _, title in specifications(lines, headings, entry)}
    verbs = INSTRUCTIONS | {re.sub(r'^\d+\.\s+', '', title).split()[0].strip('*_')
                            for title in held.values()}
    groups = {}
    parent = {}
    for position, (index, level, title) in enumerate(headings):
        parent[level] = index
        for deeper in [key for key in parent if key > level]:
            del parent[deeper]
        words = re.sub(r'[*_`]', '', title).split()
        if len(words) < 2:
            continue
        end = next((later for later, _, _ in headings[position + 1:]), len(lines))
        opening = next((lines[line] for line in range(index + 1, end)
                        if not fenced[line] and lines[line].strip()), '')
        if opening.lstrip().startswith(('-', '|', '>', '#', '*')) or ORDERED.match(opening):
            continue
        found = mood(opening, verbs)
        if found:
            role = bool(HEADING_STEP.match(title)) if (entry or {}).get('steps') == 'headings' else None
            key = (parent.get(level - 1), level, words[-1].lower(), role, index in held)
            groups.setdefault(key, []).append((index, title.strip(), found))
    for members in groups.values():
        _, first_title, first_mood = members[0]
        for index, title, found in members[1:]:
            if found != first_mood:
                yield index, f'{title} {found}, {first_title} {first_mood}'


@dataclass(frozen=True)
class SectionBody:
    file: str
    title: str
    parents: tuple[str, ...]
    step_position: int | None
    text: list[str]


def bodies(texts):
    """Each section's own text and enclosing headings, in file order."""
    found = []
    for name in sorted(texts):
        lines, _, headings = parse(texts[name])
        parents = []
        positions = Counter()
        for position, (start, level, title) in enumerate(headings):
            while parents and parents[-1][0] >= level:
                parents.pop()
            ancestry = tuple(heading for depth, _, heading in parents if depth > 1)
            parent = parents[-1][1] if parents else -1
            step_position = None
            if HEADING_STEP.match(title):
                positions[parent] += 1
                step_position = positions[parent]
            parents.append((level, start, title.strip()))
            if level < 3:
                continue
            end = headings[position + 1][0] if position + 1 < len(headings) else len(lines)
            body = [LINK.sub(retarget, line) for line in lines[start + 1:end]]
            while body and not body[0].strip():
                body.pop(0)
            while body and not body[-1].strip():
                body.pop()
            found.append(SectionBody(name, title.strip(), ancestry, step_position, body))
    return found


def retarget(match):
    """A link with its target reduced to its fragment. An absolute URL is kept
    whole, since no move within a repository changes it."""
    target = match[1]
    if '://' in target or target.startswith('mailto:'):
        return match[0]
    _, hash_, fragment = target.partition('#')
    return match[0][:match.start(1) - match.start(0)] + hash_ + fragment + ')'


def compare(before, after):
    """Each section of two revisions paired with its counterpart and judged.
    Pair by full location, then by title within the same file, then across
    files. A numbered step's file, ancestry and position determine where it
    runs, including its own subsections. A same-file move also reports
    ancestry changes. Unchanged text
    can otherwise move between files. Returns (kind, base file, head file,
    heading, diff)."""
    left = bodies(before)
    right = bodies(after)
    unpaired = list(range(len(right)))
    pairs = []
    pending = list(range(len(left)))
    for identity in (lambda section: (section.file, section.parents, section.title),
                     lambda section: (section.file, section.title), lambda section: section.title):
        remaining = []
        for index in pending:
            key = identity(left[index])
            match = next((other for other in unpaired if identity(right[other]) == key), None)
            if match is None:
                remaining.append(index)
            else:
                unpaired.remove(match)
                pairs.append((index, match))
        pending = remaining

    results = []
    for index, other in sorted(pairs):
        source, destination = left[index], right[other]
        same_file = source.file == destination.file
        step_owned = source.step_position is not None or any(HEADING_STEP.match(parent) for parent in source.parents)
        changed_parent = source.parents != destination.parents if same_file else step_owned
        changed_position = source.step_position != destination.step_position
        if changed_parent or changed_position or source.text != destination.text:
            diff = list(difflib.unified_diff(source.text, destination.text, source.file, destination.file, lineterm=''))
            if changed_parent:
                source_path = ' / '.join(source.parents)
                destination_path = ' / '.join(destination.parents)
                if not same_file:
                    source_path = f'{source.file} / {source_path}'
                    destination_path = f'{destination.file} / {destination_path}'
                diff.insert(0, f'enclosing headings: {source_path} -> {destination_path}')
            if changed_position:
                diff.insert(0, f'position in procedure: {source.step_position} -> {destination.step_position}')
            results.append(('differing', source.file, destination.file, source.title, diff))
        else:
            results.append(('identical' if same_file else 'moved', source.file, destination.file, source.title, []))
    results += [('removed', left[index].file, None, left[index].title, []) for index in pending]
    results += [('added', None, right[other].file, right[other].title, []) for other in unpaired]
    return results, len(left), len(right)


def tree_at(revision, roots):
    """The text of each markdown file under the roots at a revision, keyed by
    its path relative to the working directory."""
    listed = subprocess.run(['git', 'ls-tree', '-r', '--name-only', revision, '--', *roots],
                            capture_output=True, text=True, check=True).stdout.split('\n')
    return {name: subprocess.run(['git', 'show', f'{revision}:./{name}'],
                                 capture_output=True, text=True, check=True).stdout
            for name in listed if name.endswith('.md')}


def compare_revisions(base, head, roots, quiet=False):
    """The comparison as the review's evidence: each section's judgement, a
    diff for each differing body, and the section count at each revision.
    Exit 1 where any section is added, removed or differing."""
    try:
        results, counted_base, counted_head = compare(tree_at(base, roots), tree_at(head, roots))
    except subprocess.CalledProcessError as error:
        print(f'unreadable revision — {error.stderr.strip()}')
        return 1
    for kind, name, moved_to, title, diff in results:
        if quiet:
            continue
        where = f'{name} -> {moved_to}' if name and moved_to and name != moved_to else name or moved_to
        print(f'{kind}: {where} ### {title}')
        for line in diff:
            print(f'  {line}')
    changed = sum(kind in ('added', 'removed', 'differing') for kind, *_ in results)
    print(f'{counted_base} sections at {base}, {counted_head} sections at {head}, '
          f'{changed} added, removed or differing')
    return 1 if changed else 0


STEP = 'step'
SPECIFICATION = 'specification'
PREREQUISITE_READ = 'prerequisite'
DESCRIPTIVE = 'descriptive'
REQUIRED = (STEP, SPECIFICATION, PREREQUISITE_READ)


def citation_kinds(path, entry=None):
    """Each link target of a file with the kind of citation it stands in.

    A step runs its target, so it alone makes a caller. A command
    specification standing outside any step, an HTML argument and a linked
    operation contract state required evidence without calling its target,
    and a prerequisite
    names what the reader must already hold, so each is required reach
    without running anything. Any other link is descriptive: the reader may
    follow it and need not."""
    lines, fenced, headings = scan(path)
    section_level = (entry or {}).get('section_level', 2)
    steps = procedure_spans(lines, fenced, headings, entry)
    blocks = scan_blocks(lines)
    commands = blocks.html_lines | blocks.spans.keys()
    held = specification_spans(lines, headings, entry)
    stepped = (entry or {}).get('steps') == 'headings'
    listed = set()
    tops = [index for index, level, _ in headings if level <= section_level]
    for position, start in enumerate(tops):
        if lines[start].strip() == '#' * section_level + ' Prerequisites':
            end = tops[position + 1] if position + 1 < len(tops) else len(lines)
            listed.update(range(start, end))
    kinds = []
    for index, target in targets(path, lines, fenced):
        sentences = PREREQUISITE.findall(CODE_SPAN.sub('', lines[index]))
        contextual_contract = any(match[1] == target and link_role(match) in ('input', 'output')
                                  for match in LINK.finditer(CODE_SPAN.sub('', lines[index])))
        if index in commands or contextual_contract:
            kind = SPECIFICATION
        elif index in held and not (stepped and index in steps):
            kind = SPECIFICATION
        elif index in steps:
            kind = STEP
        elif index in listed or any(target in LINK.findall(sentence) for sentence in sentences):
            kind = PREREQUISITE_READ
        else:
            kind = DESCRIPTIVE
        kinds.append((index, target, kind))
    return kinds


def reach(paths, structures=None):
    """Which files require each fragment of each file, and by which kind of
    citation. A whole-file citation reaches the file under the empty
    fragment. Callers are the step citations of this relation; the rest of it
    loads content without running it."""
    structures = {} if structures is None else structures
    reached = {}
    for path in paths:
        entry = contract(path, structures) or structure_at(path.parent, structures).get('*')
        for _, target, kind in citation_kinds(path, entry):
            if kind not in REQUIRED:
                continue
            name, _, fragment = target.partition('#')
            destination = (path.parent / name).resolve() if name else path
            anchor = anchor_of(fragment) if fragment else ''
            reached.setdefault(destination, {}).setdefault(anchor, set()).add((path, kind))
    return reached


def duplicate_anchors(headings, entry=None):
    """Repeated flat anchors, excluding declared local roles in distinct procedures.

    A local role is read within its enclosing operation. It has no unambiguous
    file fragment; link resolution accepts only headings unique in that file.
    """
    entry = entry or {}
    level = entry.get('section_level', 2)
    roles = entry.get('scoped_children', ())
    parents, seen = {}, {}
    for index, depth, title in headings:
        parents = {d: row for d, row in parents.items() if d < depth}
        scope = None
        if (title in roles and depth == level + 2
                and parents.get(level, (None, None))[1] == entry.get('procedures')
                and level + 1 in parents):
            scope = parents[level + 1][0]
        slug = anchor_of(title)
        for first, previous_scope in seen.get(slug, ()):
            if scope is None or previous_scope is None or scope == previous_scope:
                yield index, slug, first
                break
        seen.setdefault(slug, []).append((index, scope))
        parents[depth] = (index, title)


def contract_sections(lines, headings, entry):
    """The span of each declared contract section, after its heading."""
    section = (entry or {}).get('contracts')
    for start, level, title in headings:
        if section and level == 2 and title.strip() == section:
            yield start, heading_end(headings, start, level, len(lines))


def fields_steps(path, lines, fenced, headings, entry):
    """Execution inside a declared contract section: a numbered step, a numbered
    heading, or a call verb on an operation or command link. A field states a
    value, and a specimen in it states none, so fenced and invocation text is
    left to the checks that own it."""
    commands = scan_blocks(lines).html_lines
    verbs = sorted({'Run', *((entry or {}).get('calls') or {}).values()})
    call = re.compile(r'\b(' + '|'.join(map(re.escape, verbs)) + r')\s+$')
    direct = (entry or {}).get('commands') == 'span'
    for start, end in contract_sections(lines, headings, entry):
        for index in range(start + 1, end):
            if fenced[index] or index in commands:
                continue
            line = lines[index]
            if match := HEADING.match(line):
                if HEADING_STEP.match(match[2]):
                    yield index, f'numbered heading: {match[2].strip()}'
                continue
            if ORDERED.match(line):
                yield index, f'numbered step: {line.strip()[:60]}'
            text = CODE_SPAN.sub('', line)
            for match in LINK.finditer(text):
                before = text[:match.start()]
                verb = call.search(before)
                following = text[match.end():].strip()
                prefix = ACTION_PREFIX.search(before) if direct else None
                link_list = prefix and prefix[0].strip() == ',' and not LINK.sub('', before[:prefix.start()]).strip(' \t-,')
                action = prefix and not link_list and (
                    not following or following.startswith(('.', ';', ':'))
                    or following.split()[0] in PREPOSITIONS | {'before', 'after', 'again', 'once', 'using'}
                    or mood(text[match.start():], INSTRUCTIONS) == 'directs')
                if (verb or action) and operation_target(path, match[1]):
                    yield index, 'call: ' + (verb[1] + ' ' if verb else '') + match[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('roots', nargs='+', help='skill folders to check')
    parser.add_argument('--quiet', action='store_true', help='print the counts alone')
    parser.add_argument('--compare', nargs=2, metavar=('BASE', 'HEAD'),
                        help='compare section bodies between two revisions')
    options = parser.parse_args(argv)
    if options.compare:
        return compare_revisions(*options.compare, options.roots, options.quiet)

    # A fixture tree holds test inputs in the format its suite reads, which is
    # specimen text rather than a skill file, so the guidelines do not reach it,
    # and a vendored skill keeps its upstream's shape.
    roots = [Path(name).resolve() for name in options.roots]
    files = []
    scripts = []
    for root in roots:
        files += [(path, root.parent) for path in sorted(root.rglob('*.md'))
                  if 'fixtures' not in path.relative_to(root).parts and not vendored(path)]
        scripts += [(path, root.parent) for path in sorted(root.rglob('*'))
                    if path.suffix in SCRIPT_SUFFIXES and 'scripts' in path.relative_to(root.parent).parts
                    and not vendored(path)]

    declared = {}
    cache = {}
    findings = []
    try:
        cited, called = citations([path for path, _ in files], declared)
        for path, root in files:
            findings += check(path, root, cache, declared, cited, called)
    except ValueError as error:
        print(f'unreadable structure — {error}')
        return 1

    guides = {path: root for path, root in files if path.name == GUIDE}
    for path, root in files:
        if (shared := shared_guide(path)):
            guides.setdefault(shared, root)
    terms = {}
    try:
        for path, root in files:
            findings += mode_commands(path, root, declared)
            findings += doubled_conventions(path, root)
            findings += interfaces(path, root, declared)
        for path, root in files + scripts:
            findings += retired_terms(path, root, terms)
        for path, root in scripts:
            findings += interfaces(path, root, declared)
        for guide, root in guides.items():
            findings += undecided_rules(guide, root)
    except ValueError as error:
        print(f'unreadable declaration — {error}')
        return 1

    if not options.quiet:
        for where, line, kind, detail in findings:
            print(f'{where}:{line}: {kind}' + (f' — {detail}' if detail else ''))
    print(f'{len(files)} files checked, {len(findings)} findings')
    return 1 if findings else 0


if __name__ == '__main__':
    sys.exit(main())
