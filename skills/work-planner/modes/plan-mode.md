# Plan Mode

Scopes the solution: the design, the criteria, and the breakdown of an initiative and its epics, and keeps them current as work lands.

Follow the [Procedure](#procedure), adhering to [Rules](../rules.md) and [Conventions](../conventions.md) and ensure all [Outcomes](#outcomes) are met.

## Procedure

### 1. Take the Proposal

- When the user names a proposal:
  - [Select Proposals Board](../artifacts/proposals-board.md#select-proposals-board), then [Read Board State](../artifacts/board.md#read-board-state) for that board, and read the Status of the proposal's item.
  - At [Approved](../artifacts/proposal.md#proposal-status), the proposal's issue body defines the problem scope.
  - At any other [Proposal Status](../artifacts/proposal.md#proposal-status), or with no item on the board, the proposal blocks initiative drafting; report the Status read or the missing item.

- When the user names an initiative that already exists, [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for its body. That body defines the problem scope, and no proposal is raised for work it already carries.

- When neither a proposal nor an existing initiative is named, judge the work's scale against the proposals board's [Purpose](../artifacts/proposals-board.md#purpose):
  - For a major project, Follow [Propose Mode](propose-mode.md) with the user's goal and [Requested Status](propose-mode.md#requested-status) Approved; the user's confirmation of the goal approves the proposal.
    - Resume this selection step with its published proposal, placed at Approved; an unresolved proposal blocks initiative drafting.
  - For feature- or documentation-scale work, interview the user for the goal; the goal clauses they confirm define the problem scope.

### 2. Prepare the Planning Record

- For an initiative, epic or complex plan, [Populate Planning Record](../artifacts/planning-record.md#populate-planning-record) for the selected record with the supplied evidence files.
- Use [Layout](../artifacts/planning-record.md#layout) for draft paths.
- [Publish Planning Record](../artifacts/planning-record.md#publish-planning-record) for the record's folder.

### 3. Draft Each Initiative Body

- For a new initiative, [Select Tracker Number](../artifacts/issue.md#select-tracker-number) for its proposed prefix with the initiative prefix letter.
- Ask once per initiative which long-lived branches it integrates through an [initiative branch](../artifacts/delivery-branches.md#initiative-branches) as an [Interview](../guidelines.md#modes), recommending the choice [Initiative Branch Choice](../artifacts/delivery-branches.md#initiative-branch-choice) gives from its epic summaries. Reuse the decision an existing initiative's [Initiative Branch](../artifacts/initiative-issue-body.md#initiative-branch) lines record.
- Ask once per initiative whether its tasks start once the tasks they need are merged into their epics' bases, its epics start from a reviewed prerequisite, or each epic waits for its prerequisites to merge, as an [Interview](../guidelines.md#modes), recommending the choice [Epic Start Choice](../artifacts/epic.md#epic-start-choice) gives from its epic summaries and naming the cost stated there. Reuse the decision an existing initiative's [Epic Start Declaration](../artifacts/initiative-issue-body.md#epic-start-declaration), or its absence, records.
- [Draft Initiative Issue Body](../artifacts/initiative-issue-body.md#draft-initiative-issue-body) for each initiative with the scoped proposal, where there is one, confirmed goal clauses, requirement sources, epic summaries, the confirmed branch and epic start decisions and an output path in the record's folder. The epics' acceptance criteria carry the detail that makes the initiative's criteria true.

### 4. Populate the Epics

- Ask once per initiative whether it uses lanes as an [Interview](../guidelines.md#modes), recommending a choice from its proposed parallel delivery. Reuse the initiative's recorded decision when it has one.
- For an initiative using lanes, propose each task row's [Lane](../artifacts/lane.md#index) index as a map for the user to confirm, assigning joined rows together as [Unit Consistency](../artifacts/lane.md#unit-consistency) requires. Record the confirmed map in the planning record. For an initiative without lanes, leave the row lanes empty.
- [Populate Epic Issue Body](../artifacts/epic-issue-body.md#populate-epic-issue-body) for each epic and each new task row, passing each confirmed optional lane index with the row and an output path in the record's folder.
- [Populate Work Item](../artifacts/work-item.md#populate-work-item) for each task with its scope, design, each file its implementation changes, criteria, test requirements and an output file in the record's folder.
- Register every draft body, work item and [File Inventory](../artifacts/work-item.md#file-inventory) in the planning record.
- Resolve Open Questions before work starts.
- [Check Dependencies and Numbering](../artifacts/dependency-graph.md#check-dependencies-and-numbering) across the drafts and the provided work-item files.
- Provide each epic draft and its format results to [Review the Drafts](#5-review-the-drafts).

### 5. Review the Drafts

- [Review Initiative Goal](../artifacts/goal-trace.md#review-initiative-goal).
- [Gather Independent Findings](../artifacts/review-finding.md#gather-independent-findings) for a first round, with the confirmed goal clauses, the drafts, their work items and file inventories, the record's evidence and the source of each repository the drafts' work changes.
- Report a blocker it provides to the user and stop; no issue is created while it stands.
- [Settle Review Findings](#settle-review-findings) with the goal review's findings and the independent reviewers'.
- [Offer Further Round](#offer-further-round) with those resolutions.

- No issue is created before an independent round has returned and each finding it provided is reported, or while a content or structural finding remains. Unresolved links to unpublished issues are recorded with their intended row identities and resolved during publication; no other finding is deferred.
- An acceptance criterion is created only once it meets [Initiative Acceptance Criteria](../artifacts/initiative-issue-body.md#initiative-acceptance-criteria).

#### Settle Review Findings

The supplied findings reported, applied and recorded, and the goal traced again.

- [Report Review Finding](../artifacts/review-finding.md#report-review-finding) for each supplied finding, with its scope, evidence and proposed resolution.

- Apply each confirmed resolution to the drafts:
  - For a local epic finding, [Populate Epic Issue Body](../artifacts/epic-issue-body.md#populate-epic-issue-body) with the confirmed Proposal, row and criterion changes, including every new or renumbered criterion in Coverage, retaining the same output path in the record's folder.
  - For a resolution changing the initiative body, [Draft Initiative Issue Body](../artifacts/initiative-issue-body.md#draft-initiative-issue-body) with the confirmed changes, retaining the same output path in the record's folder.
  - For a resolution changing a work item or its [File Inventory](../artifacts/work-item.md#file-inventory), [Populate Work Item](../artifacts/work-item.md#populate-work-item) for its task with the confirmed changes, retaining the same output file in the record's folder.
  - For a confirmed distinct concern, draft its own epic and initiative row.

- Where a resolution changed a task row, an edge or a [File Inventory](../artifacts/work-item.md#file-inventory), or added an epic, [Check Dependencies and Numbering](../artifacts/dependency-graph.md#check-dependencies-and-numbering) again across the drafts and the provided work-item files.

- Record the finding, resolution and decision in the planning record.

- [Review Initiative Goal](../artifacts/goal-trace.md#review-initiative-goal) again with the revised initiative and epic bodies and retained goal clauses and sources.

#### Offer Further Round

One further independent round, at the user's decision.

- Ask whether to review independently again as an [Interview](../guidelines.md#modes), recommending another round while the supplied resolutions changed a criterion or a row.
- On acceptance:
  - [Gather Independent Findings](../artifacts/review-finding.md#gather-independent-findings) for a further round, with the revised bodies and the findings settled so far.
  - Report a blocker it provides to the user and stop.
  - [Settle Review Findings](#settle-review-findings) with the findings it provides.
  - Repeat this offer with those resolutions.

### 6. Publish

- Put the proposed [Epic Priority](../artifacts/work-priority.md#epic-priority) map for the reviewed epics to the user as an [Interview](../guidelines.md#modes), the proposal the recommended answer.

- Take the positive integer the user confirms for each epic.
- [Ensure Repository Labels](../artifacts/repository-labels.md#ensure-repository-labels) with the required definitions, the [priority label](../artifacts/work-priority.md#priority-label) each confirmed number names among them, before saving the issues.

#### Parent Identity

- For a new initiative, [Select Tracker Number](../artifacts/issue.md#select-tracker-number) with the initiative prefix letter.
- For a new initiative, [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) for its draft with temporary epic-row links.
- For an existing initiative, retain its confirmed issue identity.
- On a failed save or disagreeing saved fields, provide the failure evidence and stop before further publication, saved-plan validation or delivery preparation.

#### Epic Publication

- For each new or revised epic in dependency order:
  - Replace its temporary prerequisite links with the confirmed issue identities already provided by saves.
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with its intended body and confirmed priority label, retaining an existing epic's issue identity.
  - On a failed save or disagreeing saved fields, provide the failure evidence and stop before saving a dependent epic, validating the saved plan or preparing delivery.
  - Use the provided saved identity in the initiative row and each dependent draft.

- After every epic is saved, confirm no unresolved epic placeholder remains in the initiative or epic bodies.
- [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) for the initiative with its complete intended rows, for either parent path.
- On a failed parent save or disagreeing saved fields, provide the failure evidence and stop before saved-plan validation or delivery preparation.

#### Saved Validation

- [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for the initiative and every epic its saved Work Breakdown names.
- On unreadable or disagreeing saved context, provide the discrepancy and stop before validation or delivery preparation.
- [Validate Epic Body](../artifacts/epic-issue-body.md#validate-epic-body) for each epic with that fresh saved initiative context.
- [Validate Initiative Body](../artifacts/initiative-issue-body.md#validate-initiative-body) with every fresh saved epic and the [project checkout](../artifacts/initiative-issue-body.md#project-checkout) of each repository holding one of them.
- [Review Initiative Goal](../artifacts/goal-trace.md#review-initiative-goal) with the fresh saved bodies and retained goal clauses and sources.
- [Check Dependencies and Numbering](../artifacts/dependency-graph.md#check-dependencies-and-numbering) with the fresh saved bodies and the provided work-item files.
- Resolve findings in the drafts and repeat Epic Publication and Saved Validation with the affected bodies, retaining every saved issue identity; unresolved findings block delivery preparation.
- Continue only when the saved-context checks pass.
- Update the planning record with evidence, decisions and issue links.
- [Publish Planning Record](../artifacts/planning-record.md#publish-planning-record) for the record's folder.

#### Board Placement

- [Select Project Board](../artifacts/board.md#select-project-board) for the initiative's theme.
- [Place Issue on Board](../artifacts/board.md#place-issue-on-board) with Backlog for each new initiative and epic.
- Placing them Ready or In Progress is Advance's work, which first syncs every open initiative on the board and asks for a board-wide ranking; state that scope when offering it.

### 7. Keep the Goal Current

- When the goal, a criterion, a Problem, a Proposal or an epic changes:
  - [Review Initiative Goal](../artifacts/goal-trace.md#review-initiative-goal) again with the revised bodies and current sources.
  - [Report Review Finding](../artifacts/review-finding.md#report-review-finding) for each finding.
  - Apply confirmed resolutions.
  - Repeat that review until clear.
  - Where a confirmed resolution changed a criterion or a row, [Offer Further Round](#offer-further-round) with this pass's resolutions, the changed bodies and the findings this pass settled.
  - After each round, [Check Round of Edits](../artifacts/issue-body.md#check-round-of-edits) on affected bodies.

- Whenever tasks, edges or a [File Inventory](../artifacts/work-item.md#file-inventory) change, [Check Dependencies and Numbering](../artifacts/dependency-graph.md#check-dependencies-and-numbering) again.

- Put the proposed [Epic Priority](../artifacts/work-priority.md#epic-priority) map to the user again where the edges or the contention moved an epic's number.
- Save each confirmed change as that epic's priority label.

- [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with affected bodies, matching titles to current numbers and Coverage to current criteria.

- Keep the record's body files as the source for the next pass.
- Update work items, their file inventories and the README entries for added, renamed or removed tasks.
- Update the planning record.
- [Publish Planning Record](../artifacts/planning-record.md#publish-planning-record) for the record's folder.

### 8. Prepare Epic Delivery

- Before any task starts:
  - Resolve every Open Question with the user.
  - Record the answer.
  - Update the affected bodies, removing each settled question.
  - Split multi-condition criteria at the end of the list.
  - Update Coverage for the split criteria.
  - [Declare Long-Lived Branches](../artifacts/delivery-branches.md#declare-long-lived-branches) in the project checkout of each repository the plan delivers to, with the [changed branches](../artifacts/delivery-branches.md#changed-branches) its rows name there; stop on a failure.
  - [Check Epic Prerequisites](../artifacts/epic.md#check-epic-prerequisites) with current initiative and prerequisite evidence; stop on a failed or incomplete result.
  - After prerequisites pass, for each [initiative branch](../artifacts/delivery-branches.md#initiative-branches) the epic's initiative declares, Follow [Initiative Branch Adoption](../protocols/initiative-branch-adoption.md) with its [initiative record](../artifacts/delivery-branches.md#initiative-record), the project checkout of each repository holding one of its epics and the saved initiative, epic and task issues, retaining its provided branch result.
  - [Prepare Delivery Bases](../artifacts/delivery-branches.md#prepare-delivery-bases) with the confirmed prerequisites and any adopted branch result, the project checkout and the epic's [initiative record](../artifacts/delivery-branches.md#initiative-record).
  - [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) to retarget each affected open task pull request to its epic base.
  - [Review Initiative Goal](../artifacts/goal-trace.md#review-initiative-goal) and [Check Dependencies and Numbering](../artifacts/dependency-graph.md#check-dependencies-and-numbering) again on changed bodies before returning readiness.

### 9. Record Delivered Work

- When work has landed:
  - Follow [Sync Mode](sync-mode.md) for the affected initiative.
  - For an unplaced task issue:
    - [Populate Epic Issue Body](../artifacts/epic-issue-body.md#populate-epic-issue-body) with its new row and the output path in the record's folder.
    - Save that body.
    - Follow [Sync Mode](sync-mode.md) again with the refreshed epic.

- Provide the saved delivery state or blockers.

## Outcomes

- **A scoped initiative.**
  The user has an initiative scoped to the proposal they named, to a proposal raised for a major project, or to the goal they confirmed for smaller work.
- **Several initiatives.**
  One proposal may become several initiatives. A partition by solution maturity, such as an MVP demo, a functional prototype, and a production-intent version, is an example of that result. Those initiatives may run in series or in parallel. The example does not limit the partition.
- **A goal made true.**
  Each clause of the goal the user confirmed is made true by the initiative's criteria, and the epics the initiative lists are the work that delivers those criteria.
- **Epics that start together.**
  The user has settled which of the initiative's epics start alongside each other, from a proposal the dependency graph makes.
- **Review before creation.**
  Findings on that initiative, those of reviewers who did not write it among them, are folded in before any of its issues are created.
