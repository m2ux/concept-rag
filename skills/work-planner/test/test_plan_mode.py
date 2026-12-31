"""Plan Mode keeps a plan in one home: its planning record on the engineering branch, drafts from an Approved
proposal, and routes each review resolution to the draft it changes.

Every draft body and work item the mode writes lands in the record's folder,
and the record reaches readers by a commit and push of the engineering branch.
No issue is created before reviewers who did not write the plan have reported
on its drafts, and the user decides each further round.
"""
import html
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'scripts'))
import check_skill_files as checker
STEP = re.compile(r'^### \d+\. (.+)$', re.MULTILINE)
PUBLISH_RECORD = 'Publish Planning Record'
IN_RECORD = "in the record's folder"
WRITERS = (
    'initiative-issue-body.md#draft-initiative-issue-body',
    'epic-issue-body.md#populate-epic-issue-body',
    'work-item.md#populate-work-item',
)


def section(text, heading):
    """One heading's prose and executing invocations, excluding literal specimens."""
    marker, title = heading.split(' ', 1)
    lines, fenced, headings = checker.parse(text)
    found = [(start, level) for start, level, name in headings
             if level == len(marker) and checker.anchor_of(name) == checker.anchor_of(title)]
    if len(found) != 1:
        raise ValueError(f'expected one heading {heading!r}: {found}')
    start, level = found[0]
    end = checker.heading_end(headings, start, level, len(lines))
    blocks = checker.scan_blocks(lines)
    commands = blocks.html_lines
    result = '\n'.join(html.unescape(checker.ARGUMENT_LINK.sub(lambda match: match[1], line))
                     if index in commands else checker.SPAN_ARGUMENT.sub(lambda match: match[1], blocks.spans[index])
                     if index in blocks.spans else line
                     for index, line in enumerate(lines[start + 1:end], start + 1)
                     if not fenced[index])
    return '\n'.join(checker.logical_command_lines(result))


def steps():
    """Plan Mode's numbered heading steps by their case-insensitive action title."""
    procedure = section((ROOT / 'modes' / 'plan-mode.md').read_text(), '## Procedure')
    marks = list(STEP.finditer(procedure))
    return {mark[1].casefold(): procedure[mark.start():(marks[i + 1].start() if i + 1 < len(marks) else len(procedure))]
            for i, mark in enumerate(marks)}


class SectionReads(unittest.TestCase):
    def test_literal_headings_and_commands_do_not_supply_execution_evidence(self):
        text = """# Document

````markdown
### Publish Planning Record

git push specimen
````

### Publish Planning Record

#### 1. Publish Planning Files

<big><pre>
git -C '[**&lt;checkout&gt;**](#checkout)' push
</pre></big>

```bash
git push example
```

### Other Operation

git push unrelated
"""
        body = section(text, '### Publish Planning Record')
        self.assertIn("git -C '<checkout>' push", body)
        self.assertIn('#### 1. Publish Planning Files', body)
        self.assertNotIn('specimen', body)
        self.assertNotIn('example', body)
        self.assertNotIn('unrelated', body)

    def test_a_literal_heading_cannot_supply_a_missing_operation(self):
        with self.assertRaises(ValueError):
            section('# Document\n\n```markdown\n### Missing Operation\n```\n',
                    '### Missing Operation')


class DraftsInTheRecord(unittest.TestCase):
    def test_each_draft_and_work_item_is_written_in_the_record(self):
        lines = [line for text in steps().values() for line in text.splitlines()]
        for writer in WRITERS:
            calls = [line for line in lines if writer in line]
            with self.subTest(writer=writer):
                self.assertTrue(calls)
                for line in calls:
                    self.assertIn(IN_RECORD, line)

    def test_the_record_registers_each_draft(self):
        self.assertIn('Register every draft body, work item and '
                      '[File Inventory](../artifacts/work-item.md#file-inventory) in the planning record.',
                      steps()['populate the epics'])

    def test_the_record_layout_holds_the_drafts(self):
        layout = section((ROOT / 'artifacts' / 'planning-record.md').read_text(), '### Layout')
        self.assertIn("A plan's draft issue bodies, work items and their "
                      "[File Inventories](work-item.md#file-inventory) are files of its record.", layout)


class PublishedOnEngineering(unittest.TestCase):
    def test_each_step_writing_the_record_publishes_it(self):
        found = steps()
        for label in ('prepare the planning record', 'publish', 'keep the goal current'):
            with self.subTest(step=label):
                self.assertIn(PUBLISH_RECORD, found[label])

    def test_the_mode_opens_no_pull_request_for_its_plan(self):
        found = steps()
        for label, text in found.items():
            if label == 'prepare epic delivery':
                continue
            with self.subTest(step=label):
                self.assertNotIn('pull-request.md#publish-pull-request', text)
                self.assertNotRegex(text, r'(?m)^- (Commit|Push)\.$')

    def test_publishing_commits_and_pushes_the_engineering_branch(self):
        text = (ROOT / 'artifacts' / 'planning-record.md').read_text()
        publish = section(text, '### Publish Planning Record')
        self.assertIn("cd '<engineering-worktree>' && git add -A && "
                      "(git diff --cached --quiet || git commit -F '<message-file>') && "
                      "git fetch origin engineering && git rebase origin/engineering && git push",
                      publish)


class IndependentReviewBeforeCreation(unittest.TestCase):
    """Plan Mode reports an independent round before it creates an issue, and the user decides each further
    round; the reviewers are given nothing of the planner's own review."""

    GOAL = '[Review Initiative Goal](../artifacts/goal-trace.md#review-initiative-goal)'
    GATHER = '[Gather Independent Findings](../artifacts/review-finding.md#gather-independent-findings)'
    REPORT = '[Report Review Finding](../artifacts/review-finding.md#report-review-finding)'
    SETTLE = '[Settle Review Findings](#settle-review-findings)'
    OFFER = '[Offer Further Round](#offer-further-round)'
    SAVE = 'issue.md#save-tracker-issue'

    def setUp(self):
        self.plan = (ROOT / 'modes' / 'plan-mode.md').read_text()
        self.found = steps()
        self.main = self.found['review the drafts'].split('\n#### ', 1)[0]
        self.settle = section(self.plan, '#### Settle Review Findings')
        self.offer = section(self.plan, '#### Offer Further Round')
        self.findings = (ROOT / 'artifacts' / 'review-finding.md').read_text()

    def ordered(self, text, items):
        positions = [text.index(item) for item in items]
        self.assertEqual(positions, sorted(positions), items)

    def test_a_first_round_is_gathered_settled_and_then_offered_again(self):
        self.ordered(self.main, ['- ' + self.GOAL + '.', '- ' + self.GATHER + ' for a first round',
                                 '- ' + self.SETTLE, '- ' + self.OFFER])
        self.assertIn(self.SETTLE + " with the goal review's findings and the independent reviewers'.", self.main)

    def test_no_issue_is_created_before_an_independent_round_is_reported(self):
        self.assertIn('- No issue is created before an independent round has returned and each finding it '
                      'provided is reported, or while a content or structural finding remains.', self.main)
        titles = STEP.findall(self.plan)
        for title in titles[:titles.index('Publish')]:
            with self.subTest(step=title):
                self.assertNotIn(self.SAVE, self.found[title.casefold()])

    def test_a_round_that_cannot_run_creates_no_issue(self):
        self.assertIn('- Report a blocker it provides to the user and stop; no issue is created while it stands.',
                      self.main)
        gather = section(self.findings, '### Gather Independent Findings')
        self.assertIn('one [Independent Reviewer](#independent-reviewer) for each lens', gather)
        self.assertIn('Where the harness provides no sub-agent dispatch, nobody else reads in its place: provide that '
                      'absent capability as a [Review Blocker](#review-blocker) and stop.',
                      section(self.findings, '### Independent Reviewer'))
        self.assertIn('empty where the reviewers returned none, or the [Review Blocker](#review-blocker).', gather)

    def test_settling_reports_applies_records_and_traces_the_goal_again(self):
        self.ordered(self.settle, ['- ' + self.REPORT, '- Apply each confirmed resolution to the drafts:',
                                   '- Record the finding, resolution and decision in the planning record.',
                                   '- ' + self.GOAL + ' again'])

    def test_the_user_decides_each_further_round_after_its_resolutions(self):
        self.ordered(self.offer, ['- Ask whether to review independently again as an '
                                  '[Interview](../guidelines.md#modes), recommending another round while the '
                                  'supplied resolutions changed a criterion or a row.',
                                  '- On acceptance:',
                                  '  - ' + self.GATHER + ' for a further round, with the revised bodies and the '
                                  'findings settled so far.',
                                  '  - ' + self.SETTLE + ' with the findings it provides.',
                                  '  - Repeat this offer with those resolutions.'])

    def test_each_named_step_is_called_by_its_own_verb(self):
        for name in ('Settle Review Findings', 'Offer Further Round'):
            with self.subTest(step=name):
                self.assertNotIn(f'Follow [{name}]', self.plan)

    def test_a_changed_plan_offers_a_further_round(self):
        self.assertIn("  - Where a confirmed resolution changed a criterion or a row, " + self.OFFER +
                      " with this pass's resolutions, the changed bodies and the findings this pass settled.",
                      self.found['keep the goal current'])

    def test_the_reviewers_are_given_nothing_of_the_planners_review(self):
        brief = section(self.findings, '### Review Brief')
        self.assertIn("- A first round's brief holds nothing of the planner's own review. A goal trace or a "
                      'finding the planning record holds is left out of the evidence it carries.', brief)
        self.assertIn("- A further round's brief adds the settled findings and their resolutions", brief)
        gather = section(self.findings, '### Gather Independent Findings')
        self.assertIn('- Dispatch one [Independent Reviewer](#independent-reviewer) for each lens, concurrently, with '
                      'the Review Brief, that lens and these instructions:', gather)
        self.assertIn('  - For a further round, check how each settled finding was applied and report what '
                      'remains.', gather)
        self.assertNotIn('planner', section(self.findings, '#### 1. Prepare Review Brief'))

    def test_each_finding_is_unverified_until_reported(self):
        self.assertIn('Each finding is unverified until it is reported.',
                      section(self.findings, '### Gather Independent Findings'))
        self.assertIn('Verify the problem against the source',
                      section(self.findings, '### Report Review Finding'))


class ApprovedBeforeDrafting(unittest.TestCase):
    """The proposal Plan Mode raises through Propose Mode stands at Approved, with the user assigned, before any
    initiative is drafted; Proposal Status alone states what Approved means and whom it assigns."""

    def setUp(self):
        self.plan = (ROOT / 'modes' / 'plan-mode.md').read_text()
        self.propose = (ROOT / 'modes' / 'propose-mode.md').read_text()
        self.status = '(../artifacts/proposal.md#proposal-status)'

    def test_plan_requests_approved_from_propose_in_its_first_step(self):
        take = section(self.plan, '### 1. Take the Proposal')
        self.assertIn('- At [Approved]' + self.status + ", the proposal's issue body defines the problem scope.",
                      take)
        self.assertIn('- At any other [Proposal Status]' + self.status + ', or with no item on the board, the '
                      'proposal blocks initiative drafting; report the Status read or the missing item.', take)
        self.assertIn('- For a major project, Follow [Propose Mode](propose-mode.md) with the user\'s goal and '
                      '[Requested Status](propose-mode.md#requested-status) Approved', take)
        self.assertIn('placed at Approved; an unresolved proposal blocks initiative drafting', take)
        self.assertIn('- For feature- or documentation-scale work, interview the user for the goal', take)
        steps = STEP.findall(self.plan)
        self.assertLess(steps.index('Take the Proposal'), steps.index('Draft Each Initiative Body'))

    def test_the_gate_reads_the_named_proposals_status_from_the_board(self):
        take = section(self.plan, '### 1. Take the Proposal')
        read = ('- [Select Proposals Board](../artifacts/proposals-board.md#select-proposals-board), then '
                '[Read Board State](../artifacts/board.md#read-board-state) for that board, and read the '
                'Status of the proposal\'s item.')
        self.assertIn('- When the user names a proposal:\n  ' + read, take)
        self.assertLess(take.index(read), take.index('- At [Approved]'))

    def test_a_requested_status_places_the_proposal_without_asking(self):
        confirm = section(self.propose, '### 6. Confirm Placement')
        self.assertIn('- When the caller supplies a [Requested Status](#requested-status), continue to '
                      '[Place](#7-place) without asking.', confirm)

    def test_place_sets_the_requested_status_and_its_assignee(self):
        place = section(self.propose, '### 7. Place')
        self.assertIn('with that id and the [Requested Status](#requested-status), or, when none is supplied',
                      place)
        self.assertIn('- When [Proposal Status]' + self.status + ' assigns the placed status to the user, '
                      '[Find User](../artifacts/board.md#find-user)', place)
        self.assertIn('[Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with that login as '
                      "the issue's [Assignee](../artifacts/issue.md#assignee).", place)

    def test_requested_status_is_a_proposal_status(self):
        field = section(self.propose, '### Requested Status')
        self.assertIn('[Proposal Status]' + self.status, field)

    def test_approved_assigns_the_user_in_proposal_status_alone(self):
        status = section((ROOT / 'artifacts' / 'proposal.md').read_text(), '### Proposal Status')
        self.assertIn('- **Approved.**\n  Qualified to become an initiative. The assignee is the user.', status)
        for text in (self.plan, self.propose):
            self.assertNotIn('The assignee is the user', text)


class ResolutionRoutes(unittest.TestCase):
    """A confirmed resolution lands in the draft it changes through that draft's own operation, and each step
    repeating the ordering review links the operation that performs it."""

    CHECK = '[Check Dependencies and Numbering](../artifacts/dependency-graph.md#check-dependencies-and-numbering)'
    INVENTORY = '[File Inventory](../artifacts/work-item.md#file-inventory)'

    def setUp(self):
        self.plan = (ROOT / 'modes' / 'plan-mode.md').read_text()
        self.settle = section(self.plan, '#### Settle Review Findings')

    def test_each_kind_of_draft_has_its_route(self):
        apply = self.settle.index('- Apply each confirmed resolution to the drafts:')
        for route in (
                '  - For a local epic finding, [Populate Epic Issue Body]'
                '(../artifacts/epic-issue-body.md#populate-epic-issue-body) with ',
                '  - For a resolution changing the initiative body, [Draft Initiative Issue Body]'
                '(../artifacts/initiative-issue-body.md#draft-initiative-issue-body) with the confirmed changes, '
                "retaining the same output path in the record's folder.",
                '  - For a resolution changing a work item or its ' + self.INVENTORY + ', [Populate Work Item]'
                '(../artifacts/work-item.md#populate-work-item) for its task with the confirmed changes, '
                "retaining the same output file in the record's folder.",
                '  - For a confirmed distinct concern, draft its own epic and initiative row.'):
            with self.subTest(route=route[:60]):
                self.assertLess(apply, self.settle.index(route))

    def test_settling_repeats_the_ordering_review_wherever_rows_change(self):
        repeat = ('- Where a resolution changed a task row, an edge or a ' + self.INVENTORY + ', or added an epic, '
                  + self.CHECK + ' again across the drafts and the provided work-item files.')
        positions = [self.settle.index(item) for item in (
            '  - For a confirmed distinct concern', repeat,
            '- Record the finding, resolution and decision in the planning record.')]
        self.assertEqual(positions, sorted(positions))

    def test_each_step_repeating_the_ordering_review_links_its_operation(self):
        self.assertNotIn('ordering review', self.plan)
        found = steps()
        for label in ('populate the epics', 'review the drafts', 'publish', 'keep the goal current',
                      'prepare epic delivery'):
            with self.subTest(step=label):
                self.assertIn(self.CHECK, found[label])
        self.assertIn('  - [Review Initiative Goal](../artifacts/goal-trace.md#review-initiative-goal) and '
                      + self.CHECK + ' again on changed bodies before returning readiness.',
                      found['prepare epic delivery'])


class EpicStartQuestion(unittest.TestCase):
    """Drafting an initiative asks once whether its epics start before their prerequisites merge."""

    def test_it_is_asked_once_beside_the_branch_question_with_a_recommendation(self):
        lines = steps()['draft each initiative body'].splitlines()
        asked = [n for n, line in enumerate(lines) if '#epic-start-choice)' in line]
        self.assertEqual(len(asked), 1)
        question = lines[asked[0]]
        self.assertIn('initiative-branch-choice)', lines[asked[0] - 1])
        self.assertTrue(question.startswith('- Ask once per initiative whether its tasks start once the tasks they '
                                            "need are merged into their epics' bases, its epics start from a reviewed "
                                            'prerequisite, or each epic waits for its prerequisites to merge, as an '
                                            '[Interview](../guidelines.md#modes), recommending the choice '))
        self.assertIn('and naming the cost stated there.', question)
        self.assertIn("Reuse the decision an existing initiative's [Epic Start Declaration]"
                      '(../artifacts/initiative-issue-body.md#epic-start-declaration), or its absence, records.',
                      question)
        self.assertIn('the confirmed branch and epic start decisions', lines[asked[0] + 1])

    def test_the_recommendation_covers_each_choice_and_names_the_cost(self):
        choice = section((ROOT / 'artifacts' / 'epic.md').read_text(), '### Epic Start Choice')
        self.assertEqual([line.split(',')[0] for line in choice.splitlines() if line.startswith('- ')],
                         ['- `merged`', '- `reviewed`', '- No declaration'])
        self.assertIn('Its cost is that a review finding can reach work already built on it.', choice)

    def test_hoisting_into_a_new_initiative_asks_it_too(self):
        text = (ROOT / 'modes' / 'hoist-mode.md').read_text()
        lines = section(text, '###### New Initiative Destination').splitlines()
        asked = [n for n, line in enumerate(lines) if '#epic-start-choice)' in line]
        self.assertEqual(len(asked), 1)
        self.assertIn('initiative-branch-choice)', lines[asked[0] - 1])
        self.assertIn('the confirmed branch and epic start decisions', lines[asked[0] + 1])


class DeclaredBeforeDelivery(unittest.TestCase):
    """Each repository a plan delivers to declares its long-lived branches before a task of the plan starts."""

    def setUp(self):
        self.operations = (ROOT / 'artifacts' / 'delivery-branches.md').read_text()

    def test_delivery_preparation_declares_them_for_each_repository_before_any_branch_is_prepared(self):
        prepare = steps()['prepare epic delivery']
        self.assertTrue(prepare.split('\n', 2)[2].startswith('- Before any task starts:'), prepare)
        declares = prepare.index('(../artifacts/delivery-branches.md#declare-long-lived-branches)')
        line = prepare[prepare.rindex('\n', 0, declares):prepare.index('\n', declares)]
        self.assertIn('each repository', line)
        self.assertIn('stop on a failure', line)
        for later in ('#check-epic-prerequisites)', 'initiative-branch-adoption.md)', '#prepare-delivery-bases)'):
            with self.subTest(later=later):
                self.assertLess(declares, prepare.index(later))

    def test_a_missing_list_is_proposed_confirmed_and_then_published(self):
        operation = section(self.operations, '### Declare Long-Lived Branches')
        positions = [operation.index(part) for part in (
            '(#list-long-lived-branches)', 'Propose', 'the user to confirm', '(#publish-declaration)')]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('Without that confirmation, publish nothing and provide [Failure](#failure).', operation)
        self.assertIn('the confirmed list is committed to the tooling branch on origin', operation)

    def test_declared_names_are_fetched_and_settle_it_unasked(self):
        read = section(self.operations, '### Declare Long-Lived Branches').split('\n#### 2.')[0]
        self.assertLess(read.index('[Fetch Remote Branch](#fetch-remote-branch)'), read.index('(#list-long-lived-branches)'))
        self.assertIn('- Names that hold each of the [Changed Branches](#changed-branches) are provided as they stand, '
                      'and nothing is asked.', read)

    def test_a_declaration_replaces_only_the_file_it_read_and_is_fetched_once_written(self):
        body = section(self.operations, '### Declaration Body')
        self.assertIn('- `sha`, for a file the tooling branch already holds, the blob it holds there.', body)
        provided = section(self.operations, '### Publish Declaration').split('#### 3.')[1]
        self.assertIn('Fetch Remote Branch again with the tooling branch', provided)

    def test_preparing_bases_settles_a_missing_list_the_same_way(self):
        self.assertIn('(#declare-long-lived-branches)', section(self.operations, '### Prepare Delivery Bases'))

    def test_creating_the_tooling_branch_waits_for_the_user(self):
        find = section(self.operations, '### Publish Declaration').split('\n#### 2.')[0]
        self.assertLess(find.index('ask the user to confirm'), find.index('(#publish-missing-branch)'))
        self.assertIn('Without that confirmation, create nothing and provide [Failure](#failure).', find)


if __name__ == '__main__':
    unittest.main()
