# Align Mode

Brings one or more existing issues of any registered kind, and/or pull requests, into line with the plan they belong to and structurally aligns them with the guidelines they are held to.

Alignment checks conformity to work-planning rules; judgement of content fitness belongs to goal review.

Follow the [Procedure](#procedure), adhering to [Rules](../rules.md) and [Conventions](../conventions.md) and ensure all [Outcomes](#outcomes) are met.

## Procedure

### 1. Discover Every Issue

- Scope: issues the user names, an initiative with its open epics or a board with it's complete set of initiatives and epics.
- Open issues only. A closed issue is aligned only when named.
- Naming another initiative's issue approves format edits to it.
- An open issue outside any initiative that an aligned issue cites is aligned with it.

### 2. Fetch Each Issue

- [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for its JSON and body.
- A board fetch includes every initiative it holds.
- An initiative's fetch includes every epic its table links, closed epics included, as supplied context for validation.
- The fetch includes each source the initiative's References mark, for an epic as for the initiative.
- A closed epic's own body is checked only when the epic is named.

### 3. Validate the Bodies

- [Validate Body](../artifacts/work-kind.md#validate-body) for the issue's kind.
- Supply the fetched context and output files, and for an initiative the [project checkout](../artifacts/initiative-issue-body.md#project-checkout) of each repository holding one of its epics.

#### Reference Visibility

- For each issue being aligned:
  - [List Reference Repositories](../artifacts/issue-body.md#list-reference-repositories) for [Body Record](../artifacts/issue-body.md#body-record) to identify the destination and cited repositories.
  - [Fetch Reference Repository](../artifacts/issue-body.md#fetch-reference-repository) for each provided name; collect the objects into a JSON array at the snapshot path in [Output Files](../artifacts/issue-body.md#output-files). Retain failed fetches as unresolved visibility, never as public visibility.
  - [Validate Reference Visibility](../artifacts/issue-body.md#validate-reference-visibility) with that snapshot and the issue record.
  - Retain [Visibility Findings](../artifacts/issue-body.md#visibility-findings) identifying each private reference on a public issue and each unavailable visibility. A private destination has no public-reference restriction; deciding how to replace or remove a private reference belongs to the requester.

- Carry the visibility findings to [Resolve Content Decisions](#6-resolve-content-decisions).

#### Validation Findings

- Route the provided [Format Findings](../artifacts/issue-body.md#format-findings) through the following steps.

### 4. Publish Mechanical Fixes

- Confirm the provided diff changes structure only.

- [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with that body and the provided title or label corrections, without asking.

### 5. Review the Goal

- For initiative or epic scope, [Review Initiative Goal](../artifacts/goal-trace.md#review-initiative-goal) with the current initiative and epic evidence, confirmed goal clauses and marked sources.
- For any other scope, [Check Round of Edits](../artifacts/issue-body.md#check-round-of-edits) with the selected body, its kind's field conditions and format inputs.
- [Report Review Finding](../artifacts/review-finding.md#report-review-finding) with each finding. Numbering changes affect only rows no pull request names.

### 6. Resolve Content Decisions

- Decide each non-mechanical finding with the user.

- [Apply Body Corrections](../artifacts/issue-body.md#apply-body-corrections) with confirmed local resolutions to the body of the [Issue Record](../artifacts/issue.md#issue-record) the issue's last save or read provided, using the selected kind's template and field conditions.
- Move Non-Goals found in a body whose kind's template has no Non-Goals section into its initiative's Non-Goals, or, for a standalone body, into the boundary below.
- Remove the misplaced section.

#### Standalone Boundary

- For a standalone body:
  - [Populate Standalone Body](../artifacts/standalone-body.md#populate-standalone-body) from [Current Body](../artifacts/standalone-body.md#current-body) with [Confirmed Boundary](../artifacts/standalone-body.md#confirmed-boundary), folding any Non-Goals into Proposal as a closing boundary and writing to [Output Body](../artifacts/standalone-body.md#output-body).
  - Retain the revised [Output Body](../artifacts/standalone-body.md#output-body) for publication.

#### Other Content Corrections

- [Revise Epic Rows](../artifacts/epic-issue-body.md#revise-epic-rows) for the corrected body, derived from the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, or that record's own body where there is none, with confirmed task splits and Coverage corrections.
- Replace an epic a task row names with the rows it consumes when correcting dependencies through [Check Dependencies](#8-check-dependencies).

- For a wrong-kind body:
  - Confirm either its rewrite to the intended template or its tracker kind/title change.
  - Keep the initiative row consistent with any epic title change.

- When several row ids link one issue, obtain the user's choice between one issue per task and a shared reference.

- For a shared reference:
  - Remove the row links.
  - Cite that issue under the epic's References.

- [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with provided bodies and metadata.

- Validate the affected bodies again.

### 7. Check Criteria

- Check every acceptance criterion of the issues being aligned against [Requirement Characteristics](../references/requirement-characteristics.md), through [Verifiable](../artifacts/issue-body.md#verifiable).

- Report each that fails it. The alignment is not clear while a criterion that fails the characteristics remains, and a finding from this check is not one the user keeps.
- Align the criteria with the sources the initiative's References mark, as [Sources](../artifacts/initiative-issue-body.md#sources) defines.
- Report each departure and each gap.
- Draft the criterion a gap calls for.
- Decide it with the user.
- The alignment is not clear while a marked source stays unread. A source whose link is dead is repaired, or the mark is removed and the criteria it bound are decided with the user.
- A departure from a marked source is corrected in the criterion, unless the user records the departure as a Non-Goal.

### 8. Check Dependencies

- Check them whenever an initiative or epic is aligned.

- [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for the initiative's body and every epic's body.
- Take each task row's work item and [File Inventory](../artifacts/work-item.md#file-inventory) from their planning record, whatever the row currently links.
- [Check Dependencies and Numbering](../artifacts/dependency-graph.md#check-dependencies-and-numbering) for the selected bodies and work-item files, applying confirmed maps only within the explicitly authorized scope.
- Resume this alignment with its checked bodies or unresolved findings.
- Put each problem it reports to the user.

### 9. Coverage

- For a pull request explicitly selected for alignment, [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state) for it, then [Check Test Plan](../artifacts/test-plan.md#check-test-plan) with its saved record and report each [Plan Finding](../artifacts/test-plan.md#plan-finding). When no initiative or epic is selected, continue at [Re-Run](#13-re-run).

- For initiative or epic scope, [Read Delivery Evidence](../artifacts/delivery-evidence.md#read-delivery-evidence) with the fetched initiative as its [initiative record](../artifacts/delivery-evidence.md#initiative-record), and the epic and task issue JSON.
- When it provides a Retitle or Normalized [delivery finding](../artifacts/epic.md#delivery-findings):
  - [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) with each Retitle finding's pull request and required title.
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with each Normalized finding's corrected epic body.
  - [Read Delivery Evidence](../artifacts/delivery-evidence.md#read-delivery-evidence) again with the same [initiative record](../artifacts/delivery-evidence.md#initiative-record) and other inputs, taking for each saved epic the [Issue Record](../artifacts/issue.md#issue-record) its Normalized save provided, and use its refreshed evidence.
- Continue with its provided records.
- For each task pull request in those records, [Check Test Plan](../artifacts/test-plan.md#check-test-plan) with its own record, saved from the collection as one [Pull Request Record](../artifacts/test-plan.md#pull-request-record), and report each [Plan Finding](../artifacts/test-plan.md#plan-finding). An epic review carries no Test Plan, as [Review Body](../artifacts/pull-request-body.md#review-body) states.
- An unreadable plan stays a finding until its pull request's Test Plan is written as [Plan Table](../artifacts/test-plan.md#plan-table) defines, from the checks the work ran.

- Hold as each epic's [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches) its confirmed task-to-pull-request matches, each delivery Unlinked links and each delivery a later disposition matches or the user names.

- For each epic being aligned, [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) for the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), in the project checkout with the fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record), linking its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches):
  - **Unmet.**
    - Each task the preceding Sync Epic call reports unmet is a gap.
    - [Plan Gap Task](../artifacts/epic-issue-body.md#plan-gap-task) for the delivered row and unmet criterion ids, using the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the project checkout, fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
    - For each criterion Plan Gap Task returns as already holding, [Verify Selected Criteria](../artifacts/acceptance-criteria.md#verify-selected-criteria).
    - When any criterion is verified, [Tick Verified Criteria](../artifacts/acceptance-criteria.md#tick-verified-criteria) with the verified ids, the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), the epic's [initiative record](../artifacts/acceptance-criteria.md#initiative-record), the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and output body path, and [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the provided body.
    - After the last gap, [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) again for the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), in the project checkout with the fetched epic bases, the [initiative record](../artifacts/epic-issue-body.md#initiative-record) and the same output body file, linking its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches).
  - **Repair.**
    - Repair Done cells as [Tables](../artifacts/issue-body.md#tables) states.
    - When the preceding Sync Epic call reports a row done, or a tick cleared, [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) from the output body file, without asking.
  - **Unlinked.**
    - For a criterion ticked while its row links no pull request and no commit, [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for its discussion.
    - Link the one delivery that discussion names, taking a path as the commit that holds it. Several candidates, or none, go to the user before linking.
    - [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) again with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), the same epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record) and the same output body file.
  - **Normalized.**
    - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) from the output body file, without asking.
  - **Common findings.**
    - [Settle Common Findings](sync-mode.md#settle-common-findings) for each finding it names.
  - **No epic.**
    - Confirm with the user the epic the pull request works on.
    - [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) with that epic's reference, `[I07:E00] Purpose`.
    - [Read Initiative Pull Requests](../artifacts/pull-request.md#read-initiative-pull-requests) again, with the fetched issue files.
    - [Fetch Pull Request Issue Links](../artifacts/pull-request.md#fetch-pull-request-issue-links) again.
    - Take the retitled pull request as an Unmatched or In flight finding below.
  - **Unmatched and In flight.**
    - Draft the tasks each pull request works on from its changes and description, read against the tasks' Descriptions: one task, or tasks that name each other in Joins.
    - Confirm the match with the user; an unanswered match stays pending.
  - **Note.**
    - Take the pull request the [issue-link snapshot](../artifacts/delivery-evidence.md#issue-link-snapshot) links to the row's task issue as its match. Several candidates, or none, go to the user.
  - **Open questions.**
    - [Resolve Content Decisions](#6-resolve-content-decisions) with each question as a non-mechanical finding; an unanswered question stays pending.
  - **Ready to verify.**
    - When the user chooses to verify them now, [Verify Selected Criteria](../artifacts/acceptance-criteria.md#verify-selected-criteria) for those criterion ids against current delivery evidence in the project checkout.
    - When any criterion is verified, [Tick Verified Criteria](../artifacts/acceptance-criteria.md#tick-verified-criteria) with the verified ids, the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), the epic's [initiative record](../artifacts/acceptance-criteria.md#initiative-record), the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and output body path, and [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the provided body.
    - Report failed verification or deferred criteria as pending; no criterion is ticked for them.
  - **Ticked early.**
    - Settle it last, on what the closing Sync Epic call below reports.
  - **Target.**
    - [Branches](#10-branches) settles it.
  - **Unplaced.**
    - [Unplaced Task Issues](#11-unplaced-task-issues) settles it.
  - **Draft and Unmerged.**
    - [Review Pull Requests](#12-review-pull-requests) settles them.
  - After these findings, close with [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) again for the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, linking its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the project checkout, the fetched epic bases, the [initiative record](../artifacts/epic-issue-body.md#initiative-record) and the same output body file.
  - [Settle Early Ticks](sync-mode.md#settle-early-ticks) with the epic's latest output body, derived from the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches) and the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence).
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) from the same output body file, without asking.
  - [Re-Run](#13-re-run) settles each finding the closing Sync Epic call reports that this run has neither settled nor put to the user.

- For an initiative being aligned:
  - [Sync Initiative](../artifacts/initiative-issue-body.md#sync-initiative) with the current initiative JSON, every linked epic's current JSON, the initiative's [pull request records](../artifacts/initiative-issue-body.md#pull-request-records) and an output body file.
  - Present the provided [Delivery Findings](../artifacts/initiative.md#delivery-findings) to the user.
  - When the user chooses to verify ready criteria now:
    - [Verify Selected Criteria](../artifacts/acceptance-criteria.md#verify-selected-criteria) for the selected criterion ids against current delivery evidence in the project checkout.
    - [Tick Verified Criteria](../artifacts/acceptance-criteria.md#tick-verified-criteria) with only provided verified ids, the current initiative JSON, all linked epic records, its [pull request records](../artifacts/acceptance-criteria.md#pull-request-records) and output body file.
    - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the provided body.
    - Report failed verification or deferred findings as pending; no criterion is ticked for them.
  - After a save of verified criteria, [Sync Initiative](../artifacts/initiative-issue-body.md#sync-initiative) again with the [Issue Record](../artifacts/issue.md#issue-record) that save provided, every linked epic's current JSON, the initiative's [pull request records](../artifacts/initiative-issue-body.md#pull-request-records) and the same output body file.
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with a Done change in the output body, without asking.

- Report criterion evidence as [Coverage Reports](../artifacts/issue-body.md#coverage-reports) defines.

### 10. Branches

- For each [initiative branch](../artifacts/delivery-branches.md#initiative-branches) the selected initiative declares, Follow [Initiative Branch Adoption](../protocols/initiative-branch-adoption.md) with its [initiative record](../artifacts/delivery-branches.md#initiative-record), the project checkout of each selected repository and the initiative, epic and task issues this alignment fetched, retaining its provided branch result as prerequisite evidence.

- For each open epic of the selected initiative:
  - [Check Epic Prerequisites](../artifacts/epic.md#check-epic-prerequisites) with the current initiative and epic bodies and prerequisite issue and base-merge records.
  - [Prepare Delivery Bases](../artifacts/delivery-branches.md#prepare-delivery-bases) with only a confirmed result and any adopted branch result, the project checkout, epic identity, the epic's [initiative record](../artifacts/delivery-branches.md#initiative-record) and changed long-lived branches.
  - Provide missing prerequisite evidence before creating a base.

- After preparing the bases, align the selected initiative's pull requests:
  - [Read Initiative Pull Requests](../artifacts/pull-request.md#read-initiative-pull-requests) with the initiative, epic and task issues this alignment fetched.
  - For each open epic, [Read Delivery Branches](../artifacts/delivery-branches.md#read-delivery-branches) in the project checkout. Unevaluable branch names stop this step with a finding.
  - Use the provided long-lived branch names: a task pull request's epic base is the one for the long-lived branch it changes, such as `i07/e00/main` for `main`, whether that base is cut from `main` or from `i07/main`.
  - [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) to point an open task pull request at its epic base.
  - When that pull request is not mergeable, [Update Task Branch](../artifacts/delivery-branches.md#update-task-branch) with the epic base, task branch and the unit checkout holding it. A conflict is reported and the pull request stays open.
  - An open pull request whose head is an epic base targets its [merge target](../artifacts/delivery-branches.md#merge-target).
  - A merged pull request is left as merged.
  - A base that is none of these is put to the user.

### 11. Unplaced Task Issues

- For each task issue the preceding Sync Epic call provided as unplaced:
  - Draft its row against [Work Breakdown](../artifacts/epic-issue-body.md#work-breakdown).
  - Confirm it with the user; an unanswered placement stays pending.
  - [Revise Epic Rows](../artifacts/epic-issue-body.md#revise-epic-rows) for the epic's latest output body, derived from the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, with the confirmed row.
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the provided body.
  - [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) again for the [Issue Record](../artifacts/issue.md#issue-record) that save provided, linking its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), in the project checkout with the fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record). An unanswered placement stays pending.

### 12. Review Pull Requests

- [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) for each open epic's latest output body, derived from the [Issue Record](../artifacts/issue.md#issue-record) its last save or read provided, or that record's own body where there is none, linking its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the project checkout and its fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).

- For each epic base it reports with no open review pull request:
  - [Confirm Repository Auto-Close](../artifacts/issue.md#confirm-repository-auto-close) for the repository, where the session holds no confirmed setting.
  - Follow [Review Pull Request](../protocols/review-pull-request.md) for that base, with the epic's issue, the task pull requests merged into that base, the project checkout, the fetched epic bases, the [initiative record](../artifacts/epic-issue-body.md#initiative-record) and that setting, which opens its draft review pull request.
- Leave the epic open. A subsequent delivery or sync run establishes readiness from the completed delivery evidence.

### 13. Re-Run

- After a published correction, or where the closing Sync Epic call of [Coverage](#9-coverage) reports a finding this run has neither settled nor put to the user:
  - Fetch the changed bodies.
  - Repeat [Validate the Bodies](#3-validate-the-bodies) through [Review Pull Requests](#12-review-pull-requests) for the affected issues with refreshed delivery evidence.
  - Stop when the checks are clear or every remaining finding is one the user chose to keep, left pending or was given as a report, or one that waits on a merge or that this mode cannot change. None of these starts or holds a repeat. A finding from the criteria check is not one the user keeps. The alignment is not clear while a criterion that fails [Requirement Characteristics](../references/requirement-characteristics.md) remains.

- With or without a correction:
  - Report what changed on each issue, including each finding the criteria check reported.

## Outcomes

- **Issues brought into line.**
  The issues the user named, or an initiative and its open epics, agree with the plan they state, and the user has decided what still needs a judgement.
- **Delivery brought into line.**
  Each epic's recorded delivery matches the pull requests that landed, and a gap the user accepts is drafted with them.
- **Branches brought into line.**
  Each open epic's branches follow the delivery structure.
