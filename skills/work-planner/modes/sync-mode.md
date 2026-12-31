# Sync Mode

Records delivery on an initiative, its epics, and their task issues. Each task that has a pull request is linked to that pull request, open or merged. Criteria that now hold are recorded, complete rows are marked done, complete issues are closed, and the initiative's theme board is brought up to date.

Follow the [Procedure](#procedure), adhering to [Rules](../rules.md) and [Conventions](../conventions.md) and ensure all [Outcomes](#outcomes) are met.

## Procedure

### 1. Select

- Select an initiative with its open epics, or the epics the user names.

- [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for each selected issue before inspecting its Open Questions or format.
- Use the provided current JSON and body in the following checks.

- For an epic with Open Questions:
  - Obtain the user's decision on each question.
  - [Apply Body Corrections](../artifacts/issue-body.md#apply-body-corrections) with confirmed resolutions with the epic template and field conditions.
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the provided body.
  - Fetch the saved epic.
  - Continue only when its Open Questions section is resolved; otherwise provide the unresolved questions as blockers.

- [Validate Issue Body](../artifacts/issue-body.md#validate-issue-body). For a rejected issue:
  - [Repair Issue Format](../artifacts/issue-body.md#repair-issue-format) for the selected issue against its kind’s template and field conditions.
  - When it returns, fetch the saved body again.
  - Validate that saved body before continuing to [Fetch](#2-fetch).
  - Provide a remaining format failure as a blocker.

### 2. Fetch

- [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for each issue, including each task issue under an epic being synced, titled as [Titles](../artifacts/task-body.md#titles) states.
- [Read Delivery Evidence](../artifacts/delivery-evidence.md#read-delivery-evidence) for the selected repositories and the selected initiative as its [initiative record](../artifacts/delivery-evidence.md#initiative-record), against current issue records.
- When it provides a Retitle or Normalized [delivery finding](../artifacts/epic.md#delivery-findings):
  - [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) with each Retitle finding's pull request and required title.
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with each Normalized finding's corrected epic body.
  - [Read Delivery Evidence](../artifacts/delivery-evidence.md#read-delivery-evidence) again with the same [initiative record](../artifacts/delivery-evidence.md#initiative-record) and other inputs, taking for each saved epic the [Issue Record](../artifacts/issue.md#issue-record) its Normalized save provided, and use its refreshed evidence.
- Use its provided pull request records, complete issue-link snapshot and findings in the following steps.
- [Confirm Repository Auto-Close](../artifacts/issue.md#confirm-repository-auto-close) in the project checkout for the repository holding the issues, which gates every link, merge and closure this run makes.
- Capture each issue's Development links.

### 3. Unnamed Deliveries

- When the user says work has landed but no pull request names its epic:
  - Find the pull request.
  - Confirm it with the user.
  - [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) with the epic's reference, `[I07:E00] Purpose`.
  - [Read Initiative Pull Requests](../artifacts/pull-request.md#read-initiative-pull-requests) again, with the fetched issue files.
  - [Fetch Pull Request Issue Links](../artifacts/pull-request.md#fetch-pull-request-issue-links) again.

### 4. Match Pull Requests to Tasks

- [Inspect Epic Delivery](../artifacts/epic.md#inspect-epic-delivery) for each epic with the [Issue Record](../artifacts/issue.md#issue-record) its last save or read provided, the selected initiative as its [initiative record](../artifacts/epic.md#initiative-record), the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and the fetched epic bases.
- For a Normalized finding:
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the provided output body.
  - [Inspect Epic Delivery](../artifacts/epic.md#inspect-epic-delivery) again for the saved epic with the same [initiative record](../artifacts/epic.md#initiative-record), the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and the same epic bases.

- Use the unmatched and in-flight results defined in [Delivery Findings](../artifacts/epic.md#delivery-findings).
- Read its changes and description against the tasks' Descriptions.
- Name the tasks it works on: one task, or tasks that name each other in Joins.
- Put any match that is not clear to the user.
- Hold as the epic's [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches) each match, clear or confirmed by the user, and each delivery a later step matches or the user names.

### 5. Sync Each Task Issue

- For a task with a delivering pull request, open or merged, Follow [Issue Delivery](../protocols/issue-delivery.md) with that pull request, the task's selected criterion ids, the project checkout, the fetched epic bases, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the epic's [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), its [initiative record](../artifacts/epic-issue-body.md#initiative-record) and the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided.
- Once the pull request has merged, [Comment on Issue](../artifacts/issue.md#comment-on-issue) to record it: `Delivered by #950.`
- Follow [Issue Closure](../protocols/issue-closure.md) for the task issue when it reports closable.

### 6. Sync Each Epic

- [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) for the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, linking its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), open or merged, with the task issues, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the project checkout and the fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record). Linking a pull request replaces the planning-record link on that task.

- Handle the provided delivery findings:
  - **Normalized.**
    - [Patch](#9-patch) publishes the corrected table.
  - **Common findings.**
    - [Settle Common Findings](#settle-common-findings) for each finding it names.
  - **Unmatched.**
    - Match them as in [Match Pull Requests to Tasks](#4-match-pull-requests-to-tasks).
  - **In flight.**
    - Match them as in [Match Pull Requests to Tasks](#4-match-pull-requests-to-tasks).
  - **Draft.**
    - Follow [Review Pull Request](../protocols/review-pull-request.md) for the epic base it names, with the epic's issue, the task pull requests merged into that base, the project checkout, the fetched epic bases, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the [initiative record](../artifacts/epic-issue-body.md#initiative-record) and the confirmed auto-close setting, which opens its draft review pull request.
    - Leave the epic open while its delivery is incomplete.
  - **Unmerged.**
    - [Close](#10-close) opens its review pull request where none exists and carries it through Epic Integration to the user, who merges it.
  - **Target.**
    - Confirm the base it names against the work item's [File Inventory](../artifacts/work-item.md#file-inventory). The confirmed bases are the epic bases of the long-lived branches its declared files name.
    - A unit whose inventories name several long-lived branches takes each task branch's base from the long-lived branch its last slug word names.
    - [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) with an open pull request and the confirmed base.
    - Put a merged one to the user, since its merge cannot be moved.
  - **No epic.**
    - Give it the epic it works on as [Unnamed Deliveries](#3-unnamed-deliveries) does, once the user confirms which.
  - **Note.**
    - Link the pull request as in [Match Pull Requests to Tasks](#4-match-pull-requests-to-tasks).
  - **Unplaced.**
    - Draft the missing task row against [Work Breakdown](../artifacts/epic-issue-body.md#work-breakdown).
    - [Check Plan Change Autonomy](../artifacts/plan-change.md#check-plan-change-autonomy) for the row, which is a task creation, with the allowance the caller supplied.
    - Confirm an automatic row as drafted and [Record Plan Change](../artifacts/plan-change.md#record-plan-change) with that row.
    - A held row is settled as [Held Change](../artifacts/plan-change.md#held-change) states; an unanswered placement stays pending.
    - [Revise Epic Rows](../artifacts/epic-issue-body.md#revise-epic-rows) for the epic's latest output body, derived from the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, with the confirmed row.
    - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the provided body.
    - [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) again with the saved epic, its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), refreshed task records, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the same epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record). An unanswered placement stays pending.
  - **Open questions.**
    - Return to [Select](#1-select) for this epic.
    - Resolve the questions there.
    - Fetch the saved body, then [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) again with its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the same epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
  - **Ready to verify.**
    - [Verify](#7-verify) settles them.
  - **Unmet.**
    - [Verify](#7-verify) settles the unticked criteria, planning a gap task for any that need further work.
  - **Ticked early.**
    - [Patch](#9-patch) settles it, once every other derivation of the epic's body is done.

- After applying the provided findings, [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) again for the refreshed epic and task issues, linking its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), in the project checkout with the fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record). Recording the epic's delivery is finished when unmatched, in flight, uncited, unconverted, note, unchanged, and unplaced are clear, apart from a pull request the user leaves unmatched.

### 7. Verify

- [Verify Selected Criteria](../artifacts/acceptance-criteria.md#verify-selected-criteria) for the selected criterion ids against current delivery evidence in the project checkout.

- Retain the provided verified criterion ids and evidence for [Tick](#8-tick).

- For an unresolved epic criterion requiring further work:
  - [Plan Gap Task](../artifacts/epic-issue-body.md#plan-gap-task) for the delivered row and unmet criterion ids, using the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the project checkout, fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
  - For each criterion Plan Gap Task returns as already holding, [Verify Selected Criteria](../artifacts/acceptance-criteria.md#verify-selected-criteria) for the selected criterion ids against current delivery evidence in the project checkout.
  - When any criterion is verified, [Tick Verified Criteria](../artifacts/acceptance-criteria.md#tick-verified-criteria) with the provided verified ids, the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), its [initiative record](../artifacts/acceptance-criteria.md#initiative-record), the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and output body path, and [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the provided body.
  - [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) again for the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, linking its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), with the task issues, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the project checkout, the fetched epic bases, the [initiative record](../artifacts/epic-issue-body.md#initiative-record) and the epic's output body file, so [Patch](#9-patch) saves a body that holds the further task and those ticks.
  - Resume with Plan Gap Task's recorded disposition; a criterion that cannot be confirmed stays unticked.

### 8. Tick

[Tick Verified Criteria](../artifacts/acceptance-criteria.md#tick-verified-criteria) with the confirmed criteria, each epic's output body file, derived from the [Issue Record](../artifacts/issue.md#issue-record) its last save or read provided, with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and each epic's [initiative record](../artifacts/acceptance-criteria.md#initiative-record).

### 9. Patch

- [Settle Early Ticks](#settle-early-ticks) with each epic's latest output body, derived from the [Issue Record](../artifacts/issue.md#issue-record) its last save or read provided, with its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches) and the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), before that body is saved.
- [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with each changed body from its output body file.

### 10. Close

- [Select Project Board](../artifacts/board.md#select-project-board) for the initiative theme when the caller supplied no board identity. Report an absent board; integration still follows its own evidence gates.
- When the preceding Sync Epic call reports an epic base unmerged and names no open pull request:
  - Follow [Review Pull Request](../protocols/review-pull-request.md) for that base, with the epic's issue, the task pull requests merged into that base, the project checkout, the fetched epic bases, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the [initiative record](../artifacts/epic-issue-body.md#initiative-record) and the confirmed auto-close setting, which opens its draft review pull request.
  - Leave the epic open. Epic Integration establishes readiness from the completed delivery evidence.

- For each open epic pull request, an epic after every one it is built on:
  - Follow [Epic Integration](../protocols/epic-integration.md) with the epic identity and body, its [initiative record](../artifacts/epic-issue-body.md#initiative-record), review identity, project checkout, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), criterion verification evidence and selected board identity or its confirmed absence.
  - Report incomplete delivery, each handoff blocker and each review pull request handed to the user.

- [Read Initiative Pull Requests](../artifacts/pull-request.md#read-initiative-pull-requests) again, with the fetched issue files, so an epic base the user has merged reads as merged.
- [Fetch Pull Request Issue Links](../artifacts/pull-request.md#fetch-pull-request-issue-links) again, with the provided records.

- [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) again with the [Issue Record](../artifacts/issue.md#issue-record) each epic's last save or read provided, its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the same project checkout and the same epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
- Follow [Issue Closure](../protocols/issue-closure.md) each epic the re-run reports closable, with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and its [initiative record](../artifacts/epic-issue-body.md#initiative-record).

### 11. Sync the Initiative

- [Sync Initiative](../artifacts/initiative-issue-body.md#sync-initiative) with the epic JSON fetched after closing and the initiative's [pull request records](../artifacts/initiative-issue-body.md#pull-request-records).

- For provided criteria ready to verify:
  - [Verify Selected Criteria](../artifacts/acceptance-criteria.md#verify-selected-criteria) for the selected criterion ids against current delivery evidence in the project checkout.
  - [Tick Verified Criteria](../artifacts/acceptance-criteria.md#tick-verified-criteria) with provided verified ids, the initiative JSON, every linked epic record, its [pull request records](../artifacts/acceptance-criteria.md#pull-request-records) and output body file.
  - Report the remaining findings as pending.

#### Save Verified Initiative

- When a tick changed the initiative, [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with its output body file, so the board sync reads every criterion ticked.

#### Open the Initiative Review

- For each [initiative branch](../artifacts/delivery-branches.md#initiative-branches) it reports unmerged:
  - [Update Initiative Branch](../artifacts/delivery-branches.md#update-initiative-branch) with the project checkout of the repository holding it, that branch and the initiative JSON.
  - On a [Failure](../artifacts/delivery-branches.md#failure) it provides, a conflict included, report it to the user as a blocker and continue with the next branch. That branch's review is neither opened nor handed off until the failure is resolved.
  - [Review Pull Request](../protocols/review-pull-request.md) for its [initiative review](../artifacts/pull-request.md#initiative-review), with the open pull request the finding names when there is one, the initiative JSON, every linked epic record, the initiative's [pull request records](../artifacts/initiative-issue-body.md#pull-request-records), the project checkout, the confirmed auto-close setting and the provided delivery findings.
  - Where the branch's merge is the only condition those [Delivery Findings](../artifacts/initiative.md#delivery-findings) leave unmet, Follow [Review Cycle](../protocols/review-cycle.md) for the review it provides, with the initiative branch's checkout, the delivered criteria and their validation evidence as its [Review Inputs](../artifacts/agent-review.md#review-inputs). Where it ends without a passed head, report what it provides to the user.
  - The review's merge is a condition of the initiative's completion, as [Delivery State](../artifacts/initiative.md#delivery-state) states.

#### Close Complete Initiative

- [Check Initiative Completion](../artifacts/initiative.md#check-initiative-completion) with the initiative's current JSON as its [Initiative Record](../artifacts/initiative.md#initiative-record), every linked epic record fetched after closing and its [pull request records](../artifacts/initiative-issue-body.md#pull-request-records), refreshed after any initiative review merge.
- When its result is complete, Follow [Issue Closure](../protocols/issue-closure.md) for the initiative with the same [Initiative Record](../artifacts/initiative.md#initiative-record) and [pull request records](../artifacts/initiative-issue-body.md#pull-request-records).
- Report each blocker it names otherwise.

### 12. Sync the Board

- [Select Project Board](../artifacts/board.md#select-project-board) for the initiative's theme, or [Select Proposals Board](../artifacts/proposals-board.md#select-proposals-board) when the board synced is the [proposals board](../artifacts/proposals-board.md).

- When the board is absent:
  - [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for the originating proposal identified in the initiative's [References](../artifacts/initiative-issue-body.md#references); provide unresolved provenance before board creation for a proposal-derived initiative.

#### Missing Board

- When the selected board is absent, use the owner, repository, theme title and originating proposal record when applicable.

##### 1. Create Absent Proposals Board

When the absent board is the [proposals board](../artifacts/proposals-board.md), [Create Proposals Board](../artifacts/proposals-board.md#create-proposals-board).

##### 2. Create Absent Theme Board

- When the selected theme board is absent:
  - Use the owner, [repository](../artifacts/board.md#repository), theme title and originating proposal record when applicable.
  - Require the originating proposal record in [Theme Provenance](../artifacts/board.md#theme-provenance) for a proposal-derived board; provide a missing-input finding when its designator is unavailable.
  - [Find Board Template](../artifacts/board.md#find-board-template) under [Board Owner](../artifacts/board.md#board-owner) with the exact [theme-template title](../configuration.md#theme-boards).
  - Use the provided number as the copy source.
  - [Copy Board Template](../artifacts/board.md#copy-board-template) with that template number, the owner and the title required by [Theme Board Title](../artifacts/board.md#theme-board-title).
  - Retain the new board number. The copy carries the [theme-board fields](../configuration.md#theme-boards).
  - [Link Board to Repository](../artifacts/board.md#link-board-to-repository) with the owner, new board number and [repository](../artifacts/board.md#repository).
  - Retain the [Copied Board](../artifacts/board.md#copied-board) after linking succeeds.
  - Require the new theme's label and board before an initiative takes that theme.

- The theme board must hold the theme's initiatives, epics, task issues and [hot-fixes](../artifacts/hotfix.md#board-status).

##### 3. Retain Copied Board

Retain the [Copied Board](../artifacts/board.md#copied-board) after the selected creation path succeeds.

#### Saved Board Delivery

- After the issue bodies and closures are saved:

##### 1. Read Current Delivery Evidence

- Read the issues, the board and its delivery records.
- [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for the [Saved Identities](../artifacts/board-delivery.md#saved-identities).
- [Read Board State](../artifacts/board.md#read-board-state) for the selected board.
- [Fetch All Delivery Pull Requests](../artifacts/pull-request.md#fetch-all-delivery-pull-requests) for its repositories and items, and the issue of each epic its initiatives' rows or its epics' task rows name that is no item.
- [Fetch Pull Request Issue Links](../artifacts/pull-request.md#fetch-pull-request-issue-links) for those records.
- [Fetch Published Reviews](../artifacts/agent-review.md#fetch-published-reviews) in the project checkout for each open epic integration pull request.
- [Read Board Configuration](../artifacts/board.md#read-board-configuration).
- [Find User](../artifacts/board.md#find-user).
- Retain these provided snapshots for the following computation.

##### 2. Plan Delivery Changes

- [Compute Board Changes](../artifacts/board-status.md#compute-board-changes) from the captured evidence.
- Fetch each unresolved issue.
- For each [review gap](../artifacts/board-status.md#review-gap) it names:
  - [Confirm Repository Auto-Close](../artifacts/issue.md#confirm-repository-auto-close) for the repository in the project checkout, where the session holds no confirmed setting.
  - **Unlinked.**
    - [Link Pull Request to Issue](../artifacts/pull-request.md#link-pull-request-to-issue) with the review pull request and the epic's issue.
  - **Missing.**
    - Follow [Review Pull Request](../protocols/review-pull-request.md) for the epic base it names, with the epic's issue, the task pull requests merged into that base, the project checkout, the fetched epic bases, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the [initiative record](../artifacts/epic-issue-body.md#initiative-record) and the confirmed auto-close setting, which opens its draft review pull request.
- [Compute Board Changes](../artifacts/board-status.md#compute-board-changes) again, adding the fetched off-board issue records and the refreshed pull request records and links to the retained evidence.

##### 3. Apply and Confirm Calls

- Run each emitted call, including the assignee calls, which act on the issue rather than the board item.
- [Read Board Configuration](../artifacts/board.md#read-board-configuration) for each changed item to confirm its current status.

- If that item still shows the preceding status:
  - Repeat its emitted write call.
  - [Read Board Configuration](../artifacts/board.md#read-board-configuration) again for the same item. The item list can lag a write.

##### 4. Recompute Refreshed Board

- Fetch the issues and items again.
- Refresh the pull request metadata, and [Fetch Published Reviews](../artifacts/agent-review.md#fetch-published-reviews) again in the project checkout for the open epic integration pull requests.
- [Compute Board Changes](../artifacts/board-status.md#compute-board-changes) from the refreshed evidence, retaining every resolved off-board issue record.
- Stop when it emits no further call and every changed item has been confirmed. An issue added in one pass gets its status in the next.

##### 5. Retain Confirmed Board Statuses

Retain [Confirmed Statuses](../artifacts/board-delivery.md#confirmed-statuses) after every changed item has been confirmed, retaining any unresolved discrepancy.

#### Initiative Review Handoff

- For each open initiative review whose initiative the board confirms In Review, or whose board is confirmed absent:
  - [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review) in the project checkout for it. Where it has not passed, report why and leave it a draft.
  - [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state) for its fresh metadata.
  - For a draft that has passed, [Mark Review Ready](../artifacts/pull-request.md#mark-review-ready) with its node id, as [State](../artifacts/pull-request.md#state) orders the two.
  - Provide the ready review to the user, who reviews and merges it, as [Merge Permission](../artifacts/pull-request.md#merge-permission) states.

### 13. Explain Each Change Entering Review

- For each epic newly confirmed In Review by [Sync the Board](#12-sync-the-board), and each initiative review [Initiative Review Handoff](#initiative-review-handoff) marked ready:
  - Follow [Understand Mode](understand-mode.md) with each epic review pull request, one run per base, and with each initiative review, one run per repository.
  - Complete each overview before continuing. An issue already In Review when the sync began keeps the overview it has: the pull request it explains is the one already reviewed. A reviewer meets the overview on the pull request it explains. The run that integrates an epic base owns that epic's overview; this step writes one only where [Sync the Board](#12-sync-the-board) confirms an epic In Review that integration did not already explain.

### 14. Report

- Provide saved delivery results and unresolved findings to the caller, or present them to the user for a direct request.

- Report queue decisions unevaluated by this run.

#### Closure Evidence Audit

- Select the repository holding the issues and the initiative, epics and tasks this run touched as [Audit Selection](../artifacts/issue.md#audit-selection).

- Fetch only the closed issues in [Audit Selection](../artifacts/issue.md#audit-selection) using [Authenticated Access](../artifacts/issue.md#authenticated-access), saving evidence to [Output Files](../artifacts/issue.md#output-files):
  - For named issues, [Fetch Selected Closed Issues](../artifacts/issue.md#fetch-selected-closed-issues) with their numbers.
  - For the whole [repository](../artifacts/issue.md#repository), [Fetch Closed Issues](../artifacts/issue.md#fetch-closed-issues).

- An empty collection means none of the named issues is closed; retain an empty audit result and continue to the per-issue report.

- [Capture Issue Links](../artifacts/issue.md#capture-issue-links) with that collection; an unreadable relation is provided as a blocker and the sweep does not run.

- [Sweep Closure Evidence](../artifacts/issue.md#sweep-closure-evidence) with the collection and the issue-links file.

- Retain [Closure Findings](../artifacts/issue.md#closure-findings) with each unsupported issue’s state reason and findings, and each unevaluable issue as missing evidence. List not-planned closures separately for reference. The audit changes no issue.

#### Per-Issue Report

- Report per issue: tasks linked, each delivery first linked at [Patch](#9-patch) whose task issue this run did not sync, criteria ticked, rows marked done, criteria left unticked and why, conflicts, [test plan](../artifacts/test-plan.md) disagreements, what was closed, each board and assignee change, and each overview written. What the report names about criteria is [Coverage Reports](../artifacts/issue-body.md#coverage-reports).

### Settle Common Findings

Settles each [delivery finding](../artifacts/epic.md#delivery-findings) named below that a [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) call provides, with the caller's project checkout, fetched epic bases, current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and [initiative record](../artifacts/epic-issue-body.md#initiative-record).

#### 1. Settle Each Finding

- **Retitle.**
  - [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) with the pull request and the title it names.
- **Conflict.**
  - Put it to the user.
- **References.**
  - [Review Pull Request](../protocols/review-pull-request.md) to bring the body up to the merges, with the project checkout, the fetched epic bases, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
- **Changes.**
  - [Review Pull Request](../protocols/review-pull-request.md) to restate the bullet naming the absent path, with the project checkout, the fetched epic bases, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
- **Uncited.**
  - [Confirm Repository Auto-Close](../artifacts/issue.md#confirm-repository-auto-close) for the repository in the project checkout, where the session holds no confirmed setting.
  - [Link Pull Request to Issue](../artifacts/pull-request.md#link-pull-request-to-issue) with the link.
- **Unconverted.**
  - Put a linked issue whose title carries any tag other than its row's to the user, since the row's link may be what is wrong; leave the finding pending until they answer.
  - Otherwise [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the linked issue's title prefix and type label as task [Titles](../artifacts/task-body.md#titles) state for its row, removing any other `type:` label it carries.
  - [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for the saved issue, so the next Sync Epic is given its current record.
- **Unchanged.**
  - [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for the task issue the row links, so the next Sync Epic is given it.
- **Disagreement.**
  - Report it, and continue recording links, verified criteria and Done.
- **Unevaluable.**
  - Report each source and why to the user, with each check the run names not checked.
  - Leave an unmatched or in-flight pull request whose head is an epic base unmatched, since the run could not tell it from a task delivery.
  - Fetch each branch or head the run names unread, so the caller's next Sync Epic reads it.
- **Source.**
  - Report it with the results.
- **Not checked.**
  - Report each check with the unevaluable sources that left it unread.

### Settle Early Ticks

Settles the Ticked early [delivery finding](../artifacts/epic.md#delivery-findings) of one epic on the caller's latest output body, with the caller's [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches) and current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence).

#### 1. Decide Each Criterion

- Take the criteria the latest Sync Epic or tick of that body reports ticked early. Where it reports none, provide the body unchanged and return to the caller.
- For each, put to the user the choice between unticking the criterion and linking the delivery its row lacks. An unanswered choice stays pending.

#### 2. Correct the Body

- When the user chooses to untick any, [Apply Body Corrections](../artifacts/issue-body.md#apply-body-corrections) with the confirmed unticks to that body, with the epic template and field conditions, writing to the same output body file.
- Add each delivery the user names to the [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), taking a path as the commit that holds it.
- When the user chose either, [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) for that corrected body, linking the [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), with the caller's task issues, current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), project checkout, fetched epic bases, [initiative record](../artifacts/epic-issue-body.md#initiative-record) and the same output body file, so each Done cell agrees with its criteria.

#### 3. Provide Corrected Body

Provide the output body for the caller to save, and each criterion still ticked early as pending.

## Outcomes

- **Delivery recorded.**
  The user has each landed task tied to the pull request that delivered it, and has what now holds recorded on the initiative and its epics.
- **Complete work closed.**
  Work that is complete is closed.
- **The board is current.**
  The theme board shows where the initiative and its epics stand, including what a reviewer can take up.
- **A change entering review is explained.**
  Each epic or initiative that enters review has an overview on the pull request a reviewer reads.
- **The queue stays undecided.**
  A sync on its own leaves the choice of what to start next undecided.
