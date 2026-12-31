"""The sections, prose, Work Breakdown table, acceptance criteria and labelled Overview lines of an issue or
pull request body, and its rendered lines and links: the one home of reading and writing them, for every
script that reads a body. Its predicates, criteria_met and open_questions, answer whether every acceptance
criterion is ticked and whether open questions remain.
"""
import re

FENCE = re.compile(r'^ {0,3}(?:```|~~~)')


def split_sections(text: str) -> tuple[list[str], list[list]]:
    """Return the lines before the first H2, and [heading, lines] for each H2 section."""
    preamble, sections, fence = [], [], False
    for line in text.split('\n'):
        if FENCE.match(line):
            fence = not fence
        m = None if fence else re.match(r'^## (.+?)\s*$', line)
        if m:
            sections.append([m[1], []])
        elif sections:
            sections[-1][1].append(line)
        else:
            preamble.append(line)
    return preamble, sections


def prose(lines: list[str]) -> list[str]:
    """A section's lines outside fenced code, a fence opening and closing as split_sections reads it."""
    kept, fence = [], False
    for line in lines:
        if FENCE.match(line):
            fence = not fence
        elif not fence:
            kept.append(line)
    return kept


def rendered_markdown_lines(body):
    """The body outside comments and code blocks, with empty lines at block boundaries."""
    fence = None
    body = re.sub(r'<!--.*?-->', '', body or '', flags=re.S)
    for line in body.splitlines():
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            yield ''
        elif marker:
            fence = marker[1]
            yield ''
        elif line.startswith(('    ', '\t')):
            yield ''
        else:
            yield line


def links_to(body, url):
    """Whether the body links the URL in rendered Markdown, outside fenced and inline code."""
    for line in rendered_markdown_lines(body):
        line = re.sub(r'(`+).*?\1', '', line)
        if re.search(r'(?<!!)\[[^]\n]+\]\(' + re.escape(url) + r'\)', line):
            return True
    return False


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip('|').split('|')]


def cell(header: list[str], r: list[str], column: str) -> str:
    """A table row's cell in the named column, empty where the table has none."""
    at = header.index(column) if column in header else None
    return r[at] if at is not None and at < len(r) else ''


def id_cell(header: list[str], r: list[str]) -> str:
    """A row's id cell: the Task column, or the Epic column where the table has no Task."""
    name = 'Task' if 'Task' in header else 'Epic' if 'Epic' in header else ''
    return cell(header, r, name) if name else (r[0] if r else '')


def work_table(body: str) -> tuple[list[str], list[str]]:
    """An issue body's Work Breakdown header and its data rows."""
    _, sections = split_sections(body.replace('\r\n', '\n'))
    lines = next((l for h, l in sections if h == 'Work Breakdown'), [])
    table = [l for l in lines if l.startswith('|')]
    return (cells(table[0]), table[2:]) if len(table) >= 2 else ([], [])


def overview_lines(body: str) -> list[str]:
    """The lines of the body's Overview outside fenced code."""
    _, sections = split_sections((body or '').replace('\r\n', '\n'))
    return prose(next((lines for heading, lines in sections if heading == 'Overview'), []))


def label_field(label: str, any_case: bool = False) -> re.Pattern:
    """A line opening with label and a colon: plain, indented, bulleted or bold, and capitalised as declared,
    or in any case where any_case holds, as the field's own definition states its case."""
    return re.compile(rf'^\s*(?:[-*+]\s+)?(?:\*\*|__)?{re.escape(label)}:', re.I if any_case else 0)


def label_lines(body: str, label: str, any_case: bool = False) -> tuple[list[str], list[str]]:
    """The value each `<label>: `<value>`` line of the body's Overview names, in order, outside fenced code,
    and each other Overview line opening with the label, which declares nothing, as label_field finds it."""
    declared = re.compile(rf'^{re.escape(label)}: `([^`\s]+)`\s*$')
    field = label_field(label, any_case)
    values, malformed = [], []
    for line in overview_lines(body):
        if found := declared.match(line):
            values.append(found[1])
        elif field.match(line):
            malformed.append(line)
    return values, malformed


def malformed_label(line: str, label: str, noun: str, form: str) -> str:
    """The fault of a line opening with label that declares nothing, quoted as written."""
    return f'{line!r} declares no {noun}; it reads {label}: `{form}` at the start of a line'


# A reference to an issue or pull request, by URL or number, or to an initiative, epic or task by its id.
REFERENCE = re.compile(r'github\.com/[^)\s]*/(?:issues|pull)/\d+|#\d+\b|\bI\d\d(?:[: ]E\d\d(?:[: ]W\d\d)?)?\b|'
                       r'(?<![\w:])E\d\d(?:[: ]W\d\d)?\b|(?<![\w:])W\d\d\b')
# A Markdown link, its text and its target.
LINK = re.compile(r'\[([^\]]*)\]\(([^)]*)\)')
# The Done cell's tick, and the checkbox forms a Done cell takes it from.
TICK = '✓'
CHECKBOX = {'[ ]': '', '[x]': TICK, '[X]': TICK}
# An acceptance criterion's line, labelled **ACn.**, and one that is ticked.
AC = re.compile(r'^- \[[ xX]\] \*\*AC(\d+)\.\*\*')
TICKED = re.compile(r'^- \[[xX]\] ')


class Unreadable(ValueError):
    """A body whose Work Breakdown the scripts cannot read."""


def join_sections(preamble: list[str], sections: list[list]) -> str:
    """The body split_sections read, written back."""
    parts = ['\n'.join(preamble).strip('\n')] if '\n'.join(preamble).strip() else []
    for heading, lines in sections:
        content = '\n'.join(lines).strip('\n')
        parts.append(f'## {heading}\n\n{content}' if content else f'## {heading}')
    return '\n\n'.join(parts) + '\n'


def row(values: list[str]) -> str:
    """A table row holding the cells."""
    return '|' + '|'.join(f' {v} ' if v else ' ' for v in values) + '|'


def phrase(text: str) -> str:
    """A Description cell's phrase, without the criteria it cites."""
    return text.split(' →', 1)[0].strip()


def description(line: str, header: list[str]) -> str:
    """A row's Description phrase, without the criteria it cites."""
    return phrase(cell(header, cells(line), 'Description'))


def cited(text: str) -> list[int]:
    """The acceptance criteria a Coverage cell names."""
    return [int(n) for n in re.findall(r'\bAC(\d+)', text)]


def done_mark(value: str) -> str | None:
    """The Done cell as the table writes it: empty, or a tick. None when the cell is something else."""
    if value in ('', TICK):
        return value
    return CHECKBOX.get(value)


def row_id(text: str) -> str:
    """The id a cell names: the text of its first link, or the cell itself where it has none."""
    found = LINK.search(text)
    return found[1] if found else text.strip()


def hrefs(ident: str) -> list[str]:
    """The targets an id cell links."""
    return [found[2] for found in LINK.finditer(ident)]


def reservation(ident: str) -> str | None:
    """The planning folder the id links, which holds the work. A file in a record is not one."""
    return next((href for href in hrefs(ident)
                 if '/artifacts/planning/' in href and not href.endswith('.md')), None)


def table(sections):
    """The Work Breakdown's lines, the index of its table's first and past-last line, and the table as
    rows of cells; four Nones where the body has no Work Breakdown. A Work Breakdown holding no table,
    and a task row whose links name several ids or repeat a delivery, are Unreadable."""
    lines = next((l for h, l in sections if h == 'Work Breakdown'), None)
    if lines is None:
        return None, None, None, None
    start = next((i for i, l in enumerate(lines) if l.startswith('|')), None)
    if start is None:
        raise Unreadable('Work Breakdown has no table')
    end = start
    while end < len(lines) and lines[end].startswith('|'):
        end += 1
    grid = [cells(l) for l in lines[start:end]]
    if 'Task' in grid[0]:
        for r in grid[2:]:
            ident = id_cell(grid[0], r)
            found = LINK.findall(ident)
            if len({text for text, _ in found}) > 1:
                raise Unreadable(f'{row_id(ident)}: every link on a task row names that row; resolve the others')
            if len({href for _, href in found}) < len(found):
                raise Unreadable(f'{row_id(ident)}: a task row links each delivery once; resolve the repeated links')
    return lines, start, end, grid


def issue_sections(issue: dict) -> list[list]:
    """The issue body's sections in their written order."""
    _, sections = split_sections((issue.get('body') or '').replace('\r\n', '\n'))
    return sections


def criteria_met(issue: dict) -> bool:
    """Whether the issue has acceptance criteria and every one is ticked."""
    criteria = next((lines for heading, lines in issue_sections(issue) if heading == 'Acceptance Criteria'), [])
    found = [TICKED.match(line) for line in criteria if AC.match(line)]
    return bool(found) and all(found)


def open_questions(issue: dict) -> bool:
    """Whether any Open Questions section holds text."""
    return any(line.strip() for heading, lines in issue_sections(issue)
               if heading == 'Open Questions' for line in lines)
