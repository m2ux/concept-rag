"""Check a proposal, initiative, epic, task, standalone issue or delivery-unit kind against its agent-engineering
template, and fix what is mechanical.

Usage:
  python3 format.py issue-943.json [--initiative issue-936.json] [--fix fixed-943.md]
  python3 format.py issue-936.json --epic issue-943.json --epic issue-937.json … [--fix fixed-936.md]
  python3 format.py issue-943.json --prs prs.json --files 950=changed-950.txt … --project <checkout>

An epic checked with --project is held to the criteria its project requires. They are the ones
config/required-criteria.json declares at the tooling branch's remote head, origin/workspace, in the
repository --project locates, whatever branch the epic's work reaches. Which worktree --project is, and
what its working files hold, choose nothing. The run prints the declaration path, the resolved commit
and the repository as its source. A missing or empty declaration, or an empty array, requires no
criterion. A tooling branch resolving to no commit, unreadable JSON, a value other than an array, or
an entry lacking a field leaves the required criteria unevaluable: the run reports that and names the fault, and reports no criterion
as lacking. Each declared criterion is required of an epic one of whose pull requests, from
--prs, reaches its branch through an epic base or initiative branch and changes a file at or under one
of its paths. --files gives each pull request's changed files, the path list the tracker returns for
it. A pull request reaching a declared branch without its changed files leaves that criterion
unevaluable, unless another one is known to change a declared path. An epic carries a criterion when
one of its acceptance criteria holds its phrase, in any case.

issue-943.json is the issue as `gh api repos/{owner}/{repo}/issues/943` returns it. Its kind is the one
the script registry, kinds.py, selects, each kind's module holding its selection, title, label, body and
table rules, which this script reaches through the kind's interface: [P00] proposal, [I07] initiative,
[I07:E00] epic, [I07:E00:W01] task, or the tag of a delivery-unit kind the registry holds. A proposal
also carries type:proposal; a delivery-unit kind's tag alone selects that kind, which also carries
type:<kind>, a theme:* label and the labels its interface names. A type:task issue is a task whatever
its prefix depth, so one whose prefix has no task id is checked as a task and reported as missing it. No
prefix, no registered tag and no type:proposal is a standalone issue, which belongs to no initiative. A
standalone issue and a delivery-unit kind take artifacts/standalone-body.md. The format is read from the
Markdown template under Fields in each body artifact: its sections and their order, the sections it
marks optional ("delete the section", in any case), and its Work Breakdown columns.

Fixed in the body written to --fix, keeping the issue's wording:
  - template sections put in template order, each extra section moving with the one before it
  - Work Breakdown columns put in template order, and missing ones added empty, when every column
    present is a template column. A checkbox in Done is set to ✓ or cleared
  - table rows padded to the header's width
  - Work Breakdown references given colons (E01 W02 to E01:W02, I05 E00 to I05:E00), and each
    reference to an epic of the same initiative linked to that epic's issue. The epic issues come
    from the row-id links of the initiative's table: the issue's own, or --initiative's when the
    issue is an epic
  - an initiative row's Description set to its epic's title name, the part before the colon,
    for each epic given with --epic
  - prose Non-Goals made a bulleted list, one sentence per bullet
  - a Problem or Proposal item that opens with a bold statement given its body on the next line,
    indented under the bullet, except a bulleted item with sub-bullets, whose line introducing
    them stays on, or rejoins, its bold statement's line
  - acceptance criteria made checkboxes, labelled **ACn.** when none is labelled; references
    labelled **Rn.** when none is; plain ACn. or Rn. labels made bold in place, keeping their numbers
Printed as fixes to apply to the issue itself:
  - a title prefix that separates levels with spaces, with its colon form
  - a type:* label that does not match the issue's kind, a theme:* label on a proposal, any type:* label on
    a standalone issue, or a delivery-unit kind lacking a label its interface names or carrying another
    label of that label's scope, the text up to its first colon
  - an epic checked with --initiative whose row there does not carry the epic's title name
Left to decide, since each needs new content or a judgement:
  - a type:task issue whose title prefix has no task id, which its row in its epic's Work Breakdown supplies
  - a delivery-unit kind's type:* label on a title without that kind's tag, which is retitled or loses the label
  - each condition of a delivery-unit kind's body that no other kind carries, as its interface's faults
    reads it, prefixed with the kind's name
  - a body that follows another kind's template
  - a required section missing, an extra section, or text before the first section
  - prose in the Work Breakdown outside its table
  - an epic's task delivering more than three criteria, a candidate for splitting, and a criterion
    more than one task cites, which is imprecise and is split so each task covers at least one
    acceptance criterion
  - wording that narrates how the plan changed (moved to, was W06, renumbered, formerly,
    previously, no longer, discharged, superseded, subsumed, used to)
  - a Problem or Proposal that names an epic, task, or acceptance criterion of its own initiative
  - an initiative's acceptance criterion that may state several invariants (a colon or semicolon in
    its statement), that names an initiative, epic, task or issue, or that carries a count (a figure
    or a number word) that is not its own target
  - any other acceptance criterion that may state several invariants (a semicolon in its statement)
  - a Depends on cell holding anything but references, or, in an initiative, anything but epics
  - a populated Lane cell holding anything but a bare decimal index
  - a non-goal of more than one sentence, or one naming an initiative, epic, task or issue; a
    Non-Goals section in an epic or task, since non-goals belong to the initiative, or in a
    standalone issue or delivery-unit kind, whose Proposal states its boundary
  - a Work Breakdown column the template lacks, a Done cell that is neither empty nor a tick, or a row id of
    the wrong form
  - a Coverage cell that does not name the criteria the row delivers (AC2, AC5), complete or open,
    or cites one that does not exist, and a criterion no row delivers. An empty cell stands only on
    a complete row another row depends on, the further task that adopted its criteria
  - a Description cell over eight words or holding a semicolon, whose detail belongs in criteria
  - acceptance criteria partly labelled, or labels that repeat or descend (labels ascending with a
    gap stand), and references partly labelled or not numbered from R1 without a gap, whether the
    labels are bold or plain
  - a References section that links issues or pull requests on the same board
  - no theme:* label on an initiative, epic or delivery-unit kind, a title without "Name: Subtitle" (after the prefix,
    or whole for a standalone issue), or a title whose name is not two or three words or whose
    subtitle runs past ten
  - an issue several row ids link, which backs several tasks and so belongs under References
  - an unfilled {{...}} field or #E00 placeholder
  - an initiative Overview's Branch: label, plain, indented, bulleted or bold, on a line that does not
    read Branch: `i<its number>/<long-lived branch>` from its start, or one naming a long-lived branch
    another names; given a --project checkout of each repository holding an epic of the initiative, one
    naming a long-lived branch none of their config/branches declares, as initiative_branch.faults checks them;
    the check unchecked, naming each such repository without a readable checkout; and a checkout of
    another repository named and set aside
  - an initiative Overview's Epic start: label on a line that does not read Epic start: with one of the
    values epic_start.STARTS holds, or on a second line, as epic_start.faults checks them
  - a Work Breakdown reference to an epic that cannot be linked: one of another initiative, one the
    initiative's table does not list, or any at all when an epic is checked without --initiative
  - an epic lacking a criterion its project requires, and required criteria that are unevaluable

With --fix, a diff of the body changes is printed. Exit status 1 when anything is left to decide.
"""
import argparse
import difflib
import json
import re
import sys
from pathlib import Path

from body_text import (AC, LINK, REFERENCE, TICK, cell, cells, description, done_mark, id_cell, join_sections, prose, row,
                       row_id, split_sections, work_table)
import epic_start
import initiative_branch
from issue_records import label_names, records
from kinds import KINDS, interface, select
from templates import Template
from title_tags import WRITTEN, title_name
from tooling import Required, origin_repository, read_branches, required_criteria

MAX_DESCRIPTION = 8
TITLE_NAME = (2, 3)
MAX_SUBTITLE = 10
HISTORY = re.compile(r'\bmoved to\b|\(was [EW]?\d|\bwas W\d\d|\brenumbered\b|\bformerly\b|\bpreviously\b|'
                     r'\bno longer\b|\bdischarged\b|\bsuperseded\b|\bsubsumed\b|\bused to\b', re.I)
PLAN_ID = re.compile(r'(?<![\w:])E\d\d(?:[: ]W\d\d)?\b|(?<![\w:])W\d\d\b|\bAC\d+\b')
REF = re.compile(r'^- \*\*R(\d+)\.\*\*')
LEAD = re.compile(r'^(\s*)(- )?(\*\*[^*]+?[.:!?]\*\*)[ \t]+(\S.*)$')
LEAD_ALONE = re.compile(r'^(\s*)- \*\*[^*]+?[.:!?]\*\*$')
BULLET = re.compile(r'^(\s*)[-*] ')
SENTENCE = re.compile(r'(?<=[.!?])\s+(?=[A-Z\[`#])')
OUTCOMES = re.compile(r'→ (AC\d+(?:, AC\d+)*)')
COVERAGE = re.compile(r'AC\d+(?:, AC\d+)*')
TASK_RANGE = re.compile(r'W(\d\d)[–-]W(\d\d)')
EPIC_REF = re.compile(r'(?<![\w:])(?:I(\d\d):)?E(\d\d)(?::W\d\d)?(?![\w:])')


def epic_issues(body: str) -> dict[str, int]:
    """Map each epic number in an initiative's Work Breakdown to the issue its row id links."""
    header, rows = work_table(body)
    found = {}
    for line in rows:
        epic = re.fullmatch(r'\[E(\d\d)\]\([^)]*/issues/(\d+)\)', id_cell(header, cells(line)))
        if epic:
            found[epic[1]] = int(epic[2])
    return found


def initiative_rows(body: str) -> list[str]:
    """The rows of an initiative's Work Breakdown table."""
    return work_table(body)[1]


def id_form(text: str) -> str:
    """The id a cell names once its links are read, where every link names that same id."""
    bare = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)
    parts = [p.strip() for p in bare.split(',') if p.strip()]
    return parts[0] if parts and all(p == parts[0] for p in parts) else bare


def depended_on(header: list[str], rows: list[list[str]]) -> set[str]:
    """The row ids of this table that another row's Depends on names, singly or within a range."""
    named: set[str] = set()
    for r in rows:
        for item in cell(header, r, 'Depends on').split(','):
            text = LINK.sub(r'\1', item).strip()
            if span := TASK_RANGE.fullmatch(text):
                named |= {f'W{n:02d}' for n in range(int(span[1]), int(span[2]) + 1)}
            elif re.fullmatch(r'W\d\d', text):
                named.add(text)
    return named


def colon_refs(text: str) -> str:
    text = re.sub(r'\bI(\d\d) E(\d\d)(?: W(\d\d))?\b',
                  lambda m: f'I{m[1]}:E{m[2]}' + (f':W{m[3]}' if m[3] else ''), text)
    return re.sub(r'\bE(\d\d) W(\d\d)\b', r'E\1:W\2', text)


def names(paths: list[str], changed: str) -> bool:
    """A changed file is one of the declared paths, or lies under one."""
    return any(changed == p.strip('/') or changed.startswith(p.strip('/') + '/') for p in paths)


def refs(numbers: list[int]) -> str:
    return ', '.join(f'#{n}' for n in numbers)


class Review:
    def __init__(self, issue: dict, initiative: dict | None = None, epics: list[dict] | None = None,
                 prs: list[dict] | None = None, required: Required | None = None,
                 files: dict[int, list[str]] | None = None, branches: list | None = None,
                 projects: list[str] | None = None):
        self.issue = issue
        self.initiative = initiative
        self.epics = {e['number']: title_name(e['title']) for e in epics or []}
        self.prs = prs or []
        self.required = required
        # For each --project checkout, the long-lived branches its config/branches declares, as
        # tooling.read_branches reads them, and the repository its origin names; None without --project.
        self.branches = branches
        # The --project checkouts, read for the declaration the issue's kind checks: required criteria for
        # an epic, from the one checkout, and config/branches for an initiative, from each.
        self.projects = projects or []
        # The source of each declaration read, as the run prints it.
        self.sources: list[str] = []
        self.files = files or {}
        self.fixed: list[str] = []
        self.apply: list[str] = []
        self.decide: list[str] = []

    def run(self) -> str | None:
        title = self.issue['title']
        kind = select(self.issue)
        if kind is None:
            self.decide.append(f'title prefix has too many levels: {WRITTEN.match(title)[0]}')
            return None
        self.kind, self.work = kind, interface(kind)
        self.decide.extend(self.work.title_faults(self.issue))
        rest = self.work.title_rest(title)
        if rest is None:
            m = WRITTEN.match(title)
            parts = re.findall(r'[EW]\d\d', m[2])
            self.number = m[1][1:]
            if len(parts) != self.work.level():
                self.decide.append(f'title prefix {m[0]} has no task id; a task is titled '
                                   '[I07:E00:W01] Name: Subtitle, from its row in its epic')
            self.check_title(m, parts)
        else:
            self.number = None
            rest = rest.strip()
            if ': ' not in rest:
                self.decide.append('title has no "Name: Subtitle"')
            else:
                name, _, subtitle = rest.partition(': ')
                self.check_title_shape(name, subtitle)
        self.check_labels()
        fixed = self.check_body()
        self.decide.extend(f'{kind}: {fault}' for fault in self.work.faults(self.issue))
        return fixed

    def check_title(self, m: re.Match, parts: list[str]) -> None:
        title = self.issue['title']
        if ' ' in m[2]:
            fixed = '[' + ':'.join([m[1], *parts]) + ']' + title[m.end():]
            self.apply.append(f'title: {fixed}')
        name = title_name(title)
        if ': ' not in title[m.end():]:
            self.decide.append('title has no "Name: Subtitle" after the prefix')
        else:
            self.check_title_shape(name, WRITTEN.sub('', title).partition(': ')[2])
        # The initiative's Work Breakdown lists each issue one level below it.
        if self.initiative and self.work.level() == 1:
            header, rows = work_table(self.initiative['body'] or '')
            for line in rows:
                epic = re.fullmatch(r'\[(E\d\d)\]\([^)]*/issues/(\d+)\)', id_cell(header, cells(line)))
                if epic and int(epic[2]) == self.issue.get('number') and description(line, header) != name:
                    self.apply.append(f"initiative row {epic[1]}: Description {name}, the epic's title name")

    def check_title_shape(self, name: str, subtitle: str) -> None:
        """A title's name is two or three words, and its subtitle a succinct summary."""
        if not TITLE_NAME[0] <= len(name.split()) <= TITLE_NAME[1]:
            self.decide.append(f'title name runs to {len(name.split())} words; a name is '
                               f'{TITLE_NAME[0]} or {TITLE_NAME[1]}')
        if len(subtitle.split()) > MAX_SUBTITLE:
            self.decide.append(f'title subtitle runs to {len(subtitle.split())} words; it is a succinct summary '
                               f'of at most {MAX_SUBTITLE}')

    def labels(self) -> list[str]:
        return label_names(self.issue)

    def check_labels(self) -> None:
        labels = self.labels()
        named = self.work.labels(self.issue)
        typed = self.work.type_label()
        wanted = ([typed] if typed else []) + named
        # A kind carrying no type label is retitled, not relabelled, when it carries a delivery unit's.
        retitle = {} if typed else {f'type:{k}': k for k in KINDS if interface(k).unit()}
        themes = [l for l in labels if l.startswith('theme:')]
        wrong = [l for l in labels if l.startswith('type:') and l not in wanted and l not in retitle]
        if self.work.themed() is False:
            wrong += themes
        scopes = {n.partition(':')[0] + ':' for n in named}
        wrong += [l for l in labels if l.partition(':')[0] + ':' in scopes and l not in wanted]
        missing = [l for l in wanted if l not in labels]
        if wrong or missing:
            self.apply.append('labels: ' + ', '.join([f'remove {l}' for l in wrong] +
                                                      [f'add {l}' for l in missing]))
        for label in labels:
            if label in retitle:
                self.decide.append(f'{label} on a title without the {retitle[label]} tag: retitle it as a '
                                   f'{retitle[label]}, or remove the label')
        if self.work.themed() and not themes:
            self.decide.append('no theme:* label')

    def check_body(self) -> str:
        body = (self.issue.get('body') or '').replace('\r\n', '\n')
        preamble, sections = split_sections(body)
        template = Template(self.kind)
        names = [h for h, _ in sections]
        own = sum(h in template.headings for h in names)
        planned = self.work.plan_body()
        levelled = sorted((k for k in KINDS if interface(k).level() is not None), key=lambda k: interface(k).level())
        for other in (k for k in levelled if planned and k != self.kind):
            if sum(h in Template(other).headings for h in names) > own:
                self.decide.append(f'body follows the {other} template, not the {self.kind} one')
                return body

        if '\n'.join(preamble).strip():
            self.decide.append('text before the first section')
        for h in template.headings:
            if h not in names and h not in template.optional:
                self.decide.append(f'required section missing: {h}')
        for h in names:
            if h == 'Non-Goals' and self.work.non_goals():
                self.decide.append(self.work.non_goals())
            elif h not in template.headings:
                self.decide.append(f'extra section: {h}')

        sections = self.reorder(sections, template)
        for section in sections:
            h = section[0]
            if h == 'Work Breakdown' and template.columns:
                self.check_prose(section[1])
                section[1] = self.fix_table(section[1], template.columns)
                self.decide.extend(self.work.table_faults('\n'.join(section[1])))
                section[1] = self.fix_names(self.fix_references(section[1]))
                self.check_dependencies(section[1])
                self.check_shared(section[1])
            elif h in ('Problem', 'Proposal'):
                section[1] = self.fix_leads(section[1], h)
            elif h == 'Non-Goals':
                section[1] = self.fix_bullets(section[1], h)
                self.check_non_goals(section[1])
            elif h == 'Acceptance Criteria':
                section[1] = self.fix_list(section[1], 'AC', checkbox=True)
                faults = self.work.criteria_faults(section[1])
                if faults is None:
                    self.check_criteria(section[1])
                else:
                    self.decide.extend(faults)
            elif h == 'References':
                section[1] = self.fix_list(section[1], 'R', checkbox=False)
                self.check_references(section[1])

        self.check_outcomes(sections)
        if self.work.project_reads() == 'branches':
            self.check_branches()
        if self.work.project_reads() == 'criteria':
            self.check_required({h: lines for h, lines in sections}.get('Acceptance Criteria', []))
        self.check_history(sections)
        self.check_plan_ids(sections)
        fixed = join_sections(preamble, sections) if self.fixed else body
        if '{{' in fixed:
            self.decide.append('unfilled {{…}} field')
        if re.search(r'#E\d\d\b', fixed):
            self.decide.append('unreplaced #Exx placeholder')
        return fixed

    def check_branches(self) -> None:
        """The Initiative Branch and Epic Start Declaration fields' validity: each fault initiative_branch.faults finds
        in the Branch: lines, against the --project checkouts, and epic_start.faults in the Epic start: lines."""
        if self.branches is None and self.projects:
            self.branches = [(read_branches(project), origin_repository(project)) for project in self.projects]
            self.sources.extend(names.source for names, _ in self.branches)
        self.decide.extend(initiative_branch.faults(self.issue, self.branches))
        self.decide.extend(epic_start.faults(self.issue))

    def check_references(self, lines: list[str]) -> None:
        """The References section does not link issues or pull requests on the same board."""
        if self.work.level() is None or not self.number:
            return
        same_nums: set[str] = set()
        if self.issue.get('number'):
            same_nums.add(str(self.issue['number']))
        if self.initiative:
            if self.initiative.get('number'):
                same_nums.add(str(self.initiative['number']))
            same_nums.update(str(n) for n in epic_issues(self.initiative.get('body') or '').values())
        elif self.work.rows() == 'epics':
            same_nums.update(str(n) for n in epic_issues(self.issue.get('body') or '').values())
        same_nums.update(str(n) for n in self.epics)

        own_ref = re.compile(rf'\bI{self.number}(?:[: ]E\d\d(?:[: ]W\d\d)?)?\b|'
                             r'(?<![\w:])E\d\d(?:[: ]W\d\d)?\b|(?<![\w:])W\d\d\b')
        issue_or_pr = re.compile(r'github\.com/[^)\s]*/(?:issues|pull)/(\d+)|#(\d+)\b')
        repository = (self.issue.get('repository_url') or '').split('/repos/', 1)
        home = repository[1] if len(repository) == 2 else ''

        found: list[str] = []
        for line in lines:
            if not line.startswith('- '):
                continue
            text_without_urls = LINK.sub(r'\1', line)
            for m in own_ref.finditer(text_without_urls):
                found.append(m.group(0))
            for m in LINK.finditer(line):
                url = m.group(2)
                pr_m = re.search(r'github\.com/([^)\s]+/[^)\s]+)/pull/(\d+)', url)
                if pr_m and pr_m.group(1) == home:
                    found.append(f'#{pr_m.group(2)}')
                iss_m = re.search(r'github\.com/[^)\s]*/issues/(\d+)', url)
                if iss_m and iss_m.group(1) in same_nums:
                    found.append(f'#{iss_m.group(1)}')
            for m in issue_or_pr.finditer(text_without_urls):
                num = m.group(1) or m.group(2)
                if num in same_nums:
                    found.append(f'#{num}')

        if found:
            names = ', '.join(dict.fromkeys(found))
            self.decide.append(f'References: names {names}; the References section does not link issues or '
                               'pull requests on the same board')

    def check_plan_ids(self, sections: list[list]) -> None:
        """A Problem or Proposal names no epic, task, or acceptance criterion of its own initiative."""
        own = re.compile(rf'\bI{self.number}[: ]E\d\d(?:[: ]W\d\d)?\b') if self.number else None
        for heading, lines in sections:
            if heading not in ('Problem', 'Proposal'):
                continue
            found: list[str] = []
            for line in lines:
                text = LINK.sub(r'\1', line)
                found += PLAN_ID.findall(text)
                if own:
                    found += own.findall(text)
            if found:
                names = ', '.join(dict.fromkeys(found))
                self.decide.append(f'{heading}: names {names}; a Problem or Proposal names no epic, task, or '
                                   'acceptance criterion of its own initiative')

    def check_history(self, sections: list[list]) -> None:
        """A body states the plan as it is: report wording that narrates how it changed."""
        for heading, lines in sections:
            for line in lines:
                text = LINK.sub(r'\1', line)
                hit = HISTORY.search(text)
                if hit:
                    start = max(0, hit.start() - 40)
                    self.decide.append(f'{heading}: change narrative "{text[start:hit.end() + 30].strip()}"; '
                                       'state the plan as it is')

    def check_criteria(self, lines: list[str]) -> None:
        """Each acceptance criterion states one invariant."""
        for line in lines:
            criterion = AC.match(line)
            if criterion and ';' in LINK.sub(r'\1', line[criterion.end():]):
                self.decide.append(f'AC{criterion[1]} may state several invariants; state one per criterion')

    def check_outcomes(self, sections: list[list]) -> None:
        by_name = {h: lines for h, lines in sections}
        table = [l for l in by_name.get('Work Breakdown', []) if l.startswith('|')]
        if len(table) < 3 or 'Coverage' not in cells(table[0]):
            return
        header = cells(table[0])
        described = header.index('Description') if 'Description' in header else None
        covered = header.index('Coverage')
        wanted = {int(m[1]) for l in by_name.get('Acceptance Criteria', []) if (m := AC.match(l))}
        delivered: set[int] = set()
        cited: list[tuple[str, set[int]]] = []
        adopted = depended_on(header, [cells(line) for line in table[2:]])
        for line in table[2:]:
            r = cells(line)
            name = row_id(id_cell(header, r))
            if described is not None:
                phrase = LINK.sub(r'\1', r[described] if described < len(r) else '').strip()
                if len(phrase.split()) > MAX_DESCRIPTION or ';' in phrase:
                    self.decide.append(f'{name}: Description runs to {len(phrase.split())} words; shorten it to a '
                                       f'phrase of at most {MAX_DESCRIPTION}, and state its detail as criteria of '
                                       'one invariant each')
            listed = (r[covered] if covered < len(r) else '').strip()
            done_at = header.index('Done') if 'Done' in header else None
            done = r[done_at].strip() if done_at is not None and done_at < len(r) else ''
            if listed == '' and done == TICK and name in adopted:
                continue
            if not COVERAGE.fullmatch(listed):
                self.decide.append(f'{name}: Coverage does not name the criteria it delivers')
                continue
            numbers = {int(n) for n in re.findall(r'\bAC(\d+)', listed)}
            for n in sorted(numbers - wanted):
                self.decide.append(f'{name}: Coverage cites AC{n}, which is not a criterion')
            delivered |= numbers
            cited.append((name, numbers))
        self.decide.extend(self.work.coverage_faults(cited))
        for n in sorted(wanted - delivered):
            self.decide.append(f'AC{n} is delivered by no Work Breakdown row')

    def check_required(self, criteria: list[str]) -> None:
        """An epic whose pull requests change a required criterion's paths on its branch carries it.

        Unevaluable required criteria are reported, and then no criterion is reported as lacking. The
        reach is measured from the pull requests naming this epic; without them nothing is lacking. A
        pull request reaching the branch whose changed files are unknown leaves the criterion
        unevaluable while no other is known to change a declared path."""
        if self.required is None and self.projects:
            self.required = required_criteria(self.projects[0])
            self.sources.append(self.required.source)
        if self.required is None:
            return
        if self.required.unevaluable:
            self.decide.append(f'required criteria unevaluable: {self.required.unevaluable}')
            return
        found = WRITTEN.match(self.issue['title'])
        parts = re.findall(r'[EW]\d\d', found[2]) if found else []
        if not found or len(parts) != 1:
            return
        prefix = f'[{found[1]}:{parts[0]}]'
        reached: dict[str, list[int]] = {}
        for pr in self.prs:
            if not (pr.get('title') or '').startswith(prefix):
                continue
            ref = (pr.get('base') or {}).get('ref') or ''
            reached.setdefault(initiative_branch.landing(ref), []).append(pr['number'])
        text = '\n'.join(criteria).casefold()
        for entry in self.required.criteria:
            if entry['phrase'].casefold() in text:
                continue
            numbers = reached.get(entry['branch'], [])
            changing = [n for n in numbers if any(names(entry['paths'], f) for f in self.files.get(n, ()))]
            unknown = [n for n in numbers if n not in self.files]
            if changing:
                self.decide.append(f'{refs(changing)} change {", ".join(entry["paths"])} on {entry["branch"]} and '
                                   f'no criterion carries "{entry["phrase"]}"; add "{entry["criterion"]}" '
                                   f'with the task row "{entry["row"]}"')
            elif unknown:
                self.decide.append(f'required criteria unevaluable: no changed files for {refs(unknown)}, '
                                   f'reaching {entry["branch"]}')

    def reorder(self, sections: list[list], template: Template) -> list[list]:
        groups: list[list[list]] = []
        for section in sections:
            if section[0] in template.headings or not groups:
                groups.append([section])
            else:
                groups[-1].append(section)

        def rank(group: list[list]) -> int:
            h = group[0][0]
            return template.headings.index(h) if h in template.headings else -1

        ordered = sorted(groups, key=rank)
        if ordered != groups:
            self.fixed.append('sections put in template order')
        return [s for g in ordered for s in g]

    def fix_table(self, lines: list[str], columns: list[str]) -> list[str]:
        """Rewrite the table, or leave it whole and report no table fix when a finding stops it."""
        mark = len(self.fixed)
        out = self.rewrite_table(lines, columns)
        if out is lines:
            del self.fixed[mark:]
        return out

    def rewrite_table(self, lines: list[str], columns: list[str]) -> list[str]:
        start = next((i for i, l in enumerate(lines) if l.startswith('|')), None)
        if start is None:
            self.decide.append('Work Breakdown has no table')
            return lines
        end = start
        while end < len(lines) and lines[end].startswith('|'):
            end += 1
        header, rows = cells(lines[start]), [cells(l) for l in lines[start + 2:end]]
        unknown = [c for c in header if c not in columns]
        if unknown:
            self.decide.append(f'Work Breakdown column not in the template: {", ".join(unknown)}')
            return lines
        if 'Task' in header:
            for r in rows:
                ident = id_cell(header, r)
                found = LINK.findall(ident)
                if len({text for text, _ in found}) > 1:
                    self.decide.append(
                        f'{row_id(ident)}: every link on a task row names that row; resolve the others')
                if len({href for _, href in found}) < len(found):
                    self.decide.append(
                        f'{row_id(ident)}: a task row links each delivery once; resolve the repeated links')
        if 'Done' in header:
            at = header.index('Done')
            for r in rows:
                value = r[at] if at < len(r) else ''
                if done_mark(value) is None:
                    self.decide.append(f'{row_id(id_cell(header, r))}: Done holds more than a tick: {value}')
                    return lines

        width = len(header)
        for r in rows:
            if len(r) > width:
                self.decide.append(f'Work Breakdown row wider than its header: {row_id(id_cell(header, r))}')
                return lines
        padded = [r + [''] * (width - len(r)) for r in rows]
        if padded != rows:
            self.fixed.append('Work Breakdown rows padded to the header width')
        if header != columns:
            missing = [c for c in columns if c not in header]
            if missing:
                self.fixed.append('Work Breakdown columns added: ' + ', '.join(missing))
            if [c for c in columns if c in header] != header:
                self.fixed.append('Work Breakdown columns put in template order')
            padded = [[r[header.index(c)] if c in header else '' for c in columns] for r in padded]
        if 'Done' in columns:
            at = columns.index('Done')
            ticks = cleared = False
            for r in padded:
                mark = done_mark(r[at])
                if mark is None or mark == r[at]:
                    continue
                r[at] = mark
                ticks = ticks or mark == TICK
                cleared = cleared or mark == ''
            if ticks:
                self.fixed.append('Done set to a tick')
            if cleared:
                self.fixed.append('Done cleared')
        if 'Coverage' in columns and 'Description' in columns:
            desc_at = columns.index('Description')
            covered = columns.index('Coverage')
            for r in padded:
                text = r[desc_at] if desc_at < len(r) else ''
                found = OUTCOMES.search(text)
                if found and r[covered] and r[covered] != found[1]:
                    self.decide.append(f'{row_id(id_cell(columns, r))}: Description and Coverage '
                                       'name different criteria')
                    return lines
            moved = False
            for r in padded:
                text = r[desc_at] if desc_at < len(r) else ''
                found = OUTCOMES.search(text)
                if not found:
                    continue
                r[covered] = found[1]
                phrase = text[:found.start()].strip()
                rest = text[found.end():].strip()
                r[desc_at] = f'{phrase} {rest}'.strip() if rest else phrase
                moved = True
            if moved:
                self.fixed.append('Coverage filled from the Description')
        pattern = self.work.row_form()
        for r in padded:
            ident = id_cell(columns, r)
            if not pattern.fullmatch(id_form(ident)):
                self.decide.append(f'Work Breakdown row id not of the form {pattern.pattern}: {row_id(ident)}')
        table = [row(columns), row(['---'] * len(columns))] + [row(r) for r in padded]
        if header == columns and padded == rows:
            return lines
        return lines[:start] + table + lines[end:]

    def check_prose(self, lines: list[str]) -> None:
        """The Work Breakdown holds its table and nothing else."""
        other = [l.strip()[:60] for l in lines if l.strip() and not l.startswith('|')]
        if other:
            self.decide.append('Work Breakdown holds prose outside its table: ' + ' / '.join(other))

    def check_dependencies(self, lines: list[str]) -> None:
        table = [l for l in lines if l.startswith('|')]
        if len(table) < 3 or 'Depends on' not in cells(table[0]):
            return
        header = cells(table[0])
        at = header.index('Depends on')
        for line in table[2:]:
            r = cells(line)
            items = [LINK.sub(r'\1', x).strip() for x in (r[at] if at < len(r) else '').split(',')]
            prose = [x for x in items if x and not self.work.dependency_form().fullmatch(x)]
            if prose:
                what = 'epics' if self.work.rows() == 'epics' else 'references'
                self.decide.append(f'{row_id(id_cell(header, r))}: Depends on holds more than '
                                   f'{what}: {", ".join(prose)}')

    def fix_names(self, lines: list[str]) -> list[str]:
        """Give each initiative row whose epic was given the Description its epic's title names."""
        if self.work.rows() != 'epics' or not self.epics:
            return lines
        out, named = list(lines), []
        table = [i for i, l in enumerate(lines) if l.startswith('|')]
        if len(table) < 3:
            return lines
        header = cells(lines[table[0]])
        id_at = header.index('Epic') if 'Epic' in header else 0
        desc_at = header.index('Description') if 'Description' in header else 1
        for i in table[2:]:
            r = cells(lines[i])
            epic = re.fullmatch(r'\[(E\d\d)\]\([^)]*/issues/(\d+)\)', r[id_at] if id_at < len(r) else '')
            name = self.epics.get(int(epic[2])) if epic else None
            if name is None or description(lines[i], header) == name:
                continue
            while len(r) <= desc_at:
                r.append('')
            r[desc_at] = name
            out[i] = row(r)
            named.append(epic[1])
        if named:
            self.fixed.append("Description set to the epic's title name: " + ', '.join(named))
        return out

    def check_shared(self, lines: list[str]) -> None:
        """An issue several row ids link backs several tasks, so it is a reference, not a task's own."""
        table = [l for l in lines if l.startswith('|')]
        if len(table) < 3:
            return
        header = cells(table[0])
        linked: dict[str, list[str]] = {}
        for line in table[2:]:
            m = re.fullmatch(r'\[([EW]\d\d)\]\([^)]*/issues/(\d+)\)', id_cell(header, cells(line)))
            if m:
                linked.setdefault(m[2], []).append(m[1])
        for issue, rows in linked.items():
            if len(rows) > 1:
                self.decide.append(f'{", ".join(rows)} all link #{issue}: an issue backing several tasks is a '
                                   'reference, cited under References with the ids unlinked')

    def fix_references(self, lines: list[str]) -> list[str]:
        """Give table references colons, and link each epic reference to its issue."""
        if self.work.rows() == 'epics':
            issues = epic_issues('\n'.join(['## Work Breakdown', *lines]))
        else:
            issues = epic_issues(self.initiative['body'] or '') if self.initiative else None
        base = self.issue.get('html_url', '').rsplit('/issues/', 1)[0]
        colons, linked, unlinked = False, [], []

        def link(m: re.Match) -> str:
            same = m[1] is None or m[1] == self.number
            if not same or issues is None or m[2] not in issues:
                unlinked.append(m[0])
                return m[0]
            linked.append(m[0])
            return f'[{m[0]}]({base}/issues/{issues[m[2]]})'

        out = list(lines)
        rows = [i for i, l in enumerate(lines) if l.startswith('|')][2:]
        for i in rows:
            parts = re.split(r'(\[[^\]]*\]\([^)]*\))', lines[i])
            for j, part in enumerate(parts):
                converted = colon_refs(part) if not LINK.fullmatch(part) else \
                    LINK.sub(lambda m: f'[{colon_refs(m[1])}]({m[2]})', part)
                colons |= converted != part
                parts[j] = converted if LINK.fullmatch(part) else EPIC_REF.sub(link, converted)
            out[i] = ''.join(parts)
        if colons:
            self.fixed.append('Work Breakdown references given colons')
        if linked:
            self.fixed.append('Work Breakdown epic references linked: ' + ', '.join(dict.fromkeys(linked)))
        if unlinked:
            why = 'give --initiative to link them' if issues is None else \
                'another initiative, or not in the initiative table'
            self.decide.append(f'Work Breakdown epic references unlinked ({why}): ' +
                               ', '.join(dict.fromkeys(unlinked)))
        return out

    def fix_leads(self, lines: list[str], heading: str) -> list[str]:
        """Put the body of each item that opens with a bold statement on the line after it, except
        a bulleted item's line introducing its sub-bullets, which stays on the bold statement's."""
        out, fence, split, joined = [], False, 0, 0
        for i, line in enumerate(lines):
            if line.lstrip().startswith('```'):
                fence = not fence
            m = None if fence else LEAD.match(line)
            alone = None if fence or not i else LEAD_ALONE.match(lines[i - 1])
            if m and not (m.group(2) and self.opens_sub_bullets(lines, i, m.group(1))):
                indent, bullet, lead, rest = m.groups()
                out += [f'{indent}{bullet or ""}{lead}', f'{indent}{"  " if bullet else ""}{rest}']
                split += 1
            elif (alone and line.startswith(f'{alone.group(1)}  ') and not BULLET.match(line)
                  and self.opens_sub_bullets(lines, i, alone.group(1))):
                out[-1] += f' {line.strip()}'
                joined += 1
            else:
                out.append(line)
        if split:
            self.fixed.append(f'{heading}: {split} bold leads given their body on the next line')
        if joined:
            self.fixed.append(f'{heading}: {joined} bold leads given back the line introducing their sub-bullets')
        return out

    @staticmethod
    def opens_sub_bullets(lines: list[str], i: int, indent: str) -> bool:
        """Whether the line after lines[i] is a bullet nested deeper than indent."""
        m = BULLET.match(lines[i + 1]) if i + 1 < len(lines) else None
        return bool(m) and len(m.group(1)) > len(indent)

    def fix_bullets(self, lines: list[str], heading: str) -> list[str]:
        """Make a prose section a bulleted list, one sentence per bullet."""
        prose = ' '.join(l.strip() for l in lines if l.strip() and not l.startswith('- '))
        if not prose:
            return lines
        bullets = [l for l in lines if l.startswith('- ')]
        bullets += [f'- {s}' for s in SENTENCE.split(prose)]
        self.fixed.append(f'{heading} made a bulleted list, one sentence per bullet')
        return bullets

    def check_non_goals(self, lines: list[str]) -> None:
        """Each non-goal is one sentence and names no initiative, epic, task or issue."""
        for line in lines:
            if not line.startswith('- '):
                continue
            text = LINK.sub(r'\1', line[2:])
            words = ' '.join(text.split()[:6])
            if len(SENTENCE.split(text.strip())) > 1:
                self.decide.append(f'Non-Goals: not one sentence: "{words}…"')
            named = sorted(set(REFERENCE.findall(line)))
            if named:
                self.decide.append(f'Non-Goals: names {", ".join(named)}; a non-goal names no initiative, epic, '
                                   f'task or issue: "{words}…"')

    def fix_list(self, lines: list[str], tag: str, checkbox: bool) -> list[str]:
        """Checkbox and label a list's items; tag is AC or R."""
        items = [i for i, l in enumerate(lines) if l.startswith('- ')]
        if not items:
            return lines
        lines = list(lines)
        if checkbox:
            plain = [i for i in items if not re.match(r'^- \[[ xX]\] ', lines[i])]
            for i in plain:
                lines[i] = '- [ ] ' + lines[i][2:]
            if plain:
                self.fixed.append(f'{len(plain)} {tag} items made checkboxes')
        box = 6 if checkbox else 2
        label = {'AC': AC, 'R': REF}[tag]
        numbers = [label.match(lines[i]) for i in items]
        if not any(numbers):
            bare = re.compile(rf'{tag}(\d+)\. ')
            numbers = [bare.match(lines[i], box) for i in items]
            if not any(numbers):
                for n, i in enumerate(items, 1):
                    lines[i] = f'{lines[i][:box]}**{tag}{n}.** ' + lines[i][box:]
                self.fixed.append(f'{len(items)} items labelled {tag}1–{tag}{len(items)}')
                return lines
            if all(numbers) and self.in_sequence(tag, [int(m[1]) for m in numbers]):
                for i, m in zip(items, numbers):
                    lines[i] = f'{lines[i][:box]}**{tag}{m[1]}.** ' + lines[i][m.end():]
                self.fixed.append(f'{len(items)} plain {tag} labels made bold')
                return lines
        if not all(numbers) or not self.in_sequence(tag, [int(m[1]) for m in numbers]):
            self.decide.append(f'{tag} labels partly missing or out of sequence')
        return lines

    @staticmethod
    def in_sequence(tag: str, numbers: list[int]) -> bool:
        """Criterion labels ascend, keeping the gap a removed criterion leaves; references count from one."""
        if tag == 'AC':
            return numbers[0] >= 1 and all(a < b for a, b in zip(numbers, numbers[1:]))
        return numbers == list(range(1, len(numbers) + 1))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('issue', help='issue JSON as the REST API returns it')
    parser.add_argument('--initiative', help="epic: its initiative's issue JSON, for epic links")
    parser.add_argument('--epic', action='append', help="initiative: an epic's issue JSON, whose title "
                        'names its row; repeat for each epic')
    parser.add_argument('--fix', help='write the mechanically fixed body here')
    parser.add_argument('--prs', help='epic: pull requests as JSON lines, for the required criteria check')
    parser.add_argument('--files', action='append', default=[], metavar='NUMBER=FILE',
                        help='epic: a pull request\'s changed files, one path per line; repeat for each '
                        'pull request reaching a declared branch')
    parser.add_argument('--project', action='append', default=[], help='epic: any checkout of the repository '
                        'whose config/required-criteria.json declares the required criteria; initiative: a '
                        'checkout of each repository holding one of its epics, repeated, whose config/branches '
                        'between them its Branch: lines are checked against')
    args = parser.parse_args()

    issue = json.loads(Path(args.issue).read_text())
    initiative = json.loads(Path(args.initiative).read_text()) if args.initiative else None
    epics = [json.loads(Path(e).read_text()) for e in args.epic or []]
    prs = records(args.prs) if args.prs else None
    files = {}
    for given in args.files:
        number, _, path = given.partition('=')
        if not number.isdigit() or not path:
            sys.exit(f'--files {given}: expected NUMBER=FILE')
        files[int(number)] = [l.strip() for l in Path(path).read_text().splitlines() if l.strip()]
    review = Review(issue, initiative, epics, prs, files=files, projects=args.project)
    fixed = review.run()
    kind = getattr(review, 'kind', None) or 'unknown kind'
    reads = review.work.project_reads() if hasattr(review, 'work') else ''
    if len(args.project) > 1 and reads != 'branches':
        sys.exit(f'--project repeats for an initiative only, one checkout per repository holding an epic; '
                 f'the {kind} takes one')
    print(f"#{issue.get('number')} {kind} ({issue.get('state')}): {len(review.fixed)} fixed, "
          f"{len(review.apply)} to apply, {len(review.decide)} to decide")
    for source in review.sources:
        print(f'  source: {source}')
    for name, items in (('fixed', review.fixed), ('apply', review.apply), ('decide', review.decide)):
        for item in items:
            print(f'  {name}: {item}')
    if args.fix and fixed is not None:
        Path(args.fix).write_text(fixed)
        original = (issue.get('body') or '').replace('\r\n', '\n')
        sys.stdout.writelines(difflib.unified_diff(original.splitlines(True), fixed.splitlines(True),
                                                   'body', args.fix, n=1))
    return 1 if review.decide else 0


if __name__ == '__main__':
    sys.exit(main())
