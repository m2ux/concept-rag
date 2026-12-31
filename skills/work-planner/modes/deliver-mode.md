# Deliver Mode

Keeps an authorized theme-board scope moving through delivery while eligible work and execution capacity permit it.

[Deliver Board Work](#deliver-board-work) under [Rules](../rules.md) and [Conventions](../conventions.md). Confirm each [Outcome](#outcomes).

## Procedure

### Deliver Board Work

The run the user requests for one theme board.

#### 1. Select

- [Select Project Board](../artifacts/board.md#select-project-board) with the requested theme or board identity.

- Use its provided owner and board number throughout this run.

#### 2. Establish the Authorization

- Record the user's requested board, initiative, epic or unit boundary and requested lane as the [run authorization](../artifacts/dispatch-batch.md#authorization).

- Take this request's optional [lane index](../artifacts/lane.md#requested-index) and apply [Admission](../artifacts/lane.md#admission).
- An explicit delivery request supplies that authorization; retain any narrower scope already established in this session.
- Resolve a missing scope decision through the [Interview](../guidelines.md#modes) before starting work.
- Authorization covers successive eligible units within that boundary. Expanding it requires a new user decision.
- [Check Plan Change Autonomy](../artifacts/plan-change.md#check-plan-change-autonomy) for each plan change with this run's allowance, retaining its applied or held result for the change list.
- Retain the run's authorization, session inventory, [preparations](../artifacts/dispatch-batch.md#preparations) and [blockers](../artifacts/dispatch-batch.md#blockers) in working files outside the repository for every refill round.

#### 3. Coordinate Delivery

- [Refill Delivery Capacity](#refill-delivery-capacity) with the authorization, project checkout, engineering worktree, run allowance and the supplied worker procedure: each worker must [Run Delivery Session](#run-delivery-session).

- Keep the calling session as coordinator until that procedure returns its completion or stable blockers.

#### 4. Report

- Report each merged pull request, unresolved conflict, epic review pull request handed to the user, review pull request update and running or finished unit, using [Report Lines](../artifacts/delivery-plan.md#report-lines) for survey results and [Session Inventory](../artifacts/dispatch-batch.md#session-inventory) for execution state.

- Include each held or blocked unit, what it waits on and any unavailable execution capacity.
- Report the run's [change list](../artifacts/plan-change.md#change-list) as a list of its own, including applied and held changes.

### Refill Delivery Capacity

The continuing coordinator for one authorized delivery scope.

#### 1. Advance

- Follow [Advance Mode](advance-mode.md) for the selected board, with this run's [allowance](../artifacts/plan-change.md#allowance).

- Continue only with its complete applied live queue; a Backlog epic starts no work regardless of the requested scope.
- Report an unavailable dependency or a queue decision recorded rather than asked before dispatch.
- Carry its provided change list into the run's report.
- A blocker affecting one unit stays with that unit; independent admitted work continues. An incomplete queue returns as a scope-wide blocker.

#### 2. Fetch

- [Read Board State](../artifacts/board.md#read-board-state) for current board items and Status.

- [Fetch All Delivery Pull Requests](../artifacts/pull-request.md#fetch-all-delivery-pull-requests) for its [repositories](../artifacts/board.md#repositories) and items, and the issue of each epic its initiatives' rows or its epics' task rows name that is no item.
- [Fetch Pull Request Issue Links](../artifacts/pull-request.md#fetch-pull-request-issue-links) with those records.
- [Read Board Configuration](../artifacts/board.md#read-board-configuration) and [Find User](../artifacts/board.md#find-user).
- Fetch the published agent review records linked from each open task, hot-fix and epic review pull request into one [Published Reviews](../artifacts/delivery-plan.md#published-reviews) file, retaining absent or unreadable evidence as a prerequisite not handed off.
- Provide a scope-wide fetch failure with its missing evidence before selecting a batch.

#### 3. Survey

- For each authorized epic [handed off](../artifacts/board-queue.md#epic-handoff) whose initiative carries the [Epic Start Declaration](../artifacts/initiative-issue-body.md#epic-start-declaration), an epic after every one it is built on, [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review) for its open review with the fetched records. For a missing or stale review, or a draft with no [Awaited Reviews](../artifacts/pull-request.md#awaited-reviews):
  - Follow [Epic Integration](../protocols/epic-integration.md) with the epic identity and body, its [initiative record](../artifacts/epic-issue-body.md#initiative-record), review identity, project checkout, the fetched [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), criterion verification evidence and the board identity.
  - Repeat [Fetch](#2-fetch) before the next epic, and retain a blocker it returns as a prerequisite not handed off. A prerequisite outside the authorization is left as it stands and reported as the blocker.
- [Check Epic Prerequisites](../artifacts/epic.md#check-epic-prerequisites) for each authorized epic the queue places Ready or In Progress, with current initiative, epic, prerequisite, base-merge and published review records.

- For each [initiative branch](../artifacts/delivery-branches.md#initiative-branches) a confirmed epic's initiative declares, Follow [Initiative Branch Adoption](../protocols/initiative-branch-adoption.md) with its [initiative record](../artifacts/delivery-branches.md#initiative-record), the project checkout of each repository on the board and the fetched board issues, retaining its provided branch result.
- [Prepare Delivery Bases](../artifacts/delivery-branches.md#prepare-delivery-bases) with each confirmed result and any adopted branch result, the project checkout and the epic's [initiative record](../artifacts/delivery-branches.md#initiative-record).
- [Read Delivery Branches](../artifacts/delivery-branches.md#read-delivery-branches) in the project checkout for the project and each epic.

- [Compute Available Work](../artifacts/delivery-plan.md#compute-available-work) for the selected board and the authorization’s requested lane in the project checkout, using the selected record date and requesting a dispatch export.

- Retain the authorized requested lane on every survey; a survey unable to apply that lane returns an evidence blocker.

- [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for each missing issue and repeat the survey with that record and the other current inputs.

- Retain an unavailable row dependency as that unit's blocker and continue with independently verified units.

- For delivery discrepancies:
  - [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for each epic and task issue of the initiative.
  - [Read Delivery Evidence](../artifacts/delivery-evidence.md#read-delivery-evidence) for the selected repositories and the initiative as its [initiative record](../artifacts/delivery-evidence.md#initiative-record), against the [Issue Record](../artifacts/issue.md#issue-record) that read provided for each issue.
  - When it provides a Retitle or Normalized [delivery finding](../artifacts/epic.md#delivery-findings):
    - [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) with each Retitle finding's pull request and required title.
    - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with each Normalized finding's corrected epic body.
    - [Read Delivery Evidence](../artifacts/delivery-evidence.md#read-delivery-evidence) again with the same [initiative record](../artifacts/delivery-evidence.md#initiative-record) and other inputs, taking for each saved epic the [Issue Record](../artifacts/issue.md#issue-record) its Normalized save provided, and use its refreshed evidence.
  - Repeat this survey with the refreshed evidence before selecting a dispatch batch.

- Reconcile each held record with actual harness sessions and the retained inventory, resuming the existing session when available and reporting an absent session without creating a duplicate.

##### Requested Hold Release

- Release a hold only when the user explicitly requested it.

###### Task Row Hold

- For a task-row hold, [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for its epic, then [Release Row](../artifacts/epic-issue-body.md#release-row) with the [Issue Record](../artifacts/issue.md#issue-record) that read provided and the engineering worktree, then [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the provided body.

###### Hot-Fix Hold

- For a hot-fix hold:
  - [Capture Issue Development](../artifacts/issue.md#capture-issue-development) for [Hot-fix Identity](../artifacts/hotfix.md#hot-fix-identity).
  - Refuse the release while its [Delivery Unit](../artifacts/hotfix.md#delivery-unit) is running or unrecorded, and provide the pull request that makes it so to the caller.
  - [Place Issue on Board](../artifacts/board.md#place-issue-on-board) with the board in [Board Evidence](../artifacts/hotfix.md#board-evidence), the hot-fix issue and Ready.
  - Retain [Board Result](../artifacts/hotfix.md#board-result) with the saved item and Status.

##### Survey Continuation

- Repeat the survey with refreshed items and delivery evidence after a release.

- Retain held, blocked, undeclared and unresolved findings for the report.
- Reconcile recorded dispatch blockers against the refreshed evidence, retaining unresolved causes.

#### 4. Record Merge Results

- For each authorized `merge` line, Follow [Task Pull Request Merge](../protocols/task-pull-request-merge.md) with the project checkout, its unit checkout and, for a task of an epic, the epic's [initiative record](../artifacts/delivery-branches.md#initiative-record).

- For each authorized `review` line:
  - Leave a pull request whose unit a running session holds to that session, and report a hold to the user.
  - Otherwise [Review the Pull Request](#9-review-the-pull-request) for it with its unit checkout, then merge it as a `merge` line.

- For an authorized `unrecorded` line, [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state) for the merged pull request and take its result as a confirmed merge.
- For each confirmed merge:
  - For a task of an epic, [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for the epic.
  - Follow [Task Merge](../protocols/task-merge.md) with that merge, selected board identity and, for a task of an epic, the epic's [initiative record](../artifacts/epic-issue-body.md#initiative-record) and the [Issue Record](../artifacts/issue.md#issue-record) that read provided.
- Return to advance after a recorded merge; its queue, dependencies and available units require fresh evidence.
- Retain a merge or required-review blocker with its unit and continue with independent work.

#### 5. Select the Batch

- [Dispatch Delivery Units](#dispatch-delivery-units) for retained preparations still admitted by current delivery evidence, with their selected batches, current evidence, retained context, project and engineering checkouts, run allowance, supplied worker procedure and current blockers, while free slots permit it.

- On a run blocker, provide it to the caller and stop this refill round.
- Observe current harness sessions and free capacity, then [Compute Dispatch Batch](../artifacts/dispatch-batch.md#compute-dispatch-batch) for the fixed authorization and current survey, including admitted preparations awaiting capacity and recorded blockers.
- Report an evidence error and stop without dispatching from that batch.
- For `dispatch`, continue to start units.
- For `wait`, continue to await progress.
- For `stop`, provide the delivery results and remaining holds, blockers and review boundaries.

#### 6. Start Units

- [Dispatch Delivery Units](#dispatch-delivery-units) with the selected batch and units, current evidence, project and engineering checkouts, run allowance, supplied worker procedure and current blockers.
- On a run blocker, provide it to the caller and stop this refill round.
- Return to advance when new unit blockers are recorded, carrying the updated blockers.

#### 7. Await Progress

- Keep the coordinator active while scoped workers execute or admitted work awaits a capacity event.

- Wait for a worker result, a harness capacity event or user steering, while providing progress updates.
- On a worker result, retain its actual delivery, validation, merge and plan-change evidence; a session finishing does not establish delivery by itself.
- Reconcile the session's observed state and actual free slots.
- Return to advance with the same authorization and fresh delivery evidence, refilling without another unit confirmation.

### Dispatch Delivery Units

The selected units' observed execution results for one coordinator round.

#### 1. Check Current Blockers

- Take the supplied units and selected batches, retained preparations, current evidence, project and engineering checkouts, run allowance, supplied worker procedure and recorded [blockers](../artifacts/dispatch-batch.md#blockers).
- On an unresolved run blocker, provide it immediately and stop this dispatch round before any unit starts.
- Exclude units with unresolved unit blockers.

#### 2. Dispatch Each Unit

- Follow [Unit Dispatch](../protocols/unit-dispatch.md) for each remaining unit with its supplied context and current blockers.
- Coordinate issue-body writes, engineering publications and epic-base updates serially across the coordinator and workers, refreshing their affected records before each write.
- Record each provided result before continuing to another unit:

##### Started Session

Retain its observed identity and remove its retained preparation from the pending set.

##### Capacity Wait

Retain its preparation for the next refill round.

##### Run Blocker

Retain it, provide it to the caller immediately and stop this dispatch round before another unit starts.

##### Unit Blocker

Retain it and continue with independent units.

#### 3. Provide the Round

Provide the updated session inventory, preparations and blockers to the caller.

### Run Delivery Session

The authorized unit carried from its supplied brief through implementation and delivery.

#### 1. Read the Brief

- Read the supplied [Delivery Brief](../artifacts/delivery-brief.md).

- Use its authorized unit, criteria, tests, each task branch with its base and worktree, planning-folder identity and change allowance.
- Provide missing context before starting.

#### 2. Confirm the Reservation

Confirm the supplied reserved folder exists and the unit remains held for this session before changing its worktree: its rows' reservations for a unit of rows, or the hold a hot-fix's [Delivery Unit](../artifacts/hotfix.md#delivery-unit) defines.

#### 3. Plan

- [Populate Work Item](../artifacts/work-item.md#populate-work-item) for each task with its reserved file path, scope, design, declared files, criteria and test requirements from the confirmed delivery brief.

- Add any further file the work needs, as [Layout](../artifacts/planning-record.md#layout) describes.

#### 4. Link the Work Items

- [Populate Planning Record](../artifacts/planning-record.md#populate-planning-record) with each provided work item and [File Inventory](../artifacts/work-item.md#file-inventory). A reserved row retains its folder link.

- [Publish Planning Record](../artifacts/planning-record.md#publish-planning-record) for the record's folder.

#### 5. Match the Tests to the Criteria

- Check the provided work item's test row against each criterion the unit's Coverage carries and [Test Coverage](../artifacts/pull-request-body.md#test-coverage).

- Resolve a missing test before implementation.

#### 6. Implement

- Deliver each task branch in the unit checkout its [Work Identity](../artifacts/delivery-brief.md#work-identity) names, with every test the work item names, as [Tables](../artifacts/issue-body.md#tables) state.

- Group the unit's work items by their [File Inventories](../artifacts/work-item.md#file-inventory), with work items sharing any file in one group. Give each group to the sub-agent dispatch this session provides when the unit has more than one group and [actual free slots](../artifacts/dispatch-batch.md#session-inventory) permit it.
- Give each sub-agent the unit's worktree, its group's work items and inventories, and the criteria those work items cover.
- A sub-agent writes the files its inventories name, runs the tests its work items name, and commits nothing.
- A plan change a sub-agent meets returns to this session, which holds the allowance the brief names.
- Write a file two groups reach — a shared test, an index, a manifest — in this session.
- Stage and commit each returning group's own files, then run the unit's tests once every group has provided.
- A group with no available sub-agent capacity is delivered by this session, as is a unit of one group.

- Once the unit's tests pass, commit each declared file on the [planning-records branch](../artifacts/delivery-branches.md#planning-records-branch) in the engineering worktree and push it straight to that branch.
- A unit that changes only that branch opens no pull request. Once its commit is pushed:
  - [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for the epic, its initiative and each task issue of the unit.
  - [Read Initiative Pull Requests](../artifacts/pull-request.md#read-initiative-pull-requests) for that initiative in the epic's repository, with the issues that read provided as its issue files.
  - [Fetch Pull Request Issue Links](../artifacts/pull-request.md#fetch-pull-request-issue-links) with the provided records.
  - [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) for the unit's task rows, with the [Issue Record](../artifacts/issue.md#issue-record) that read provided for the epic, linking the pushed commit to each row as the epic's [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the project checkout, the fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the provided body.
- For that unit, Follow [Task Merge](../protocols/task-merge.md) in the project checkout with the pushed commit as its delivery, the unit's current task evidence, the [Issue Record](../artifacts/issue.md#issue-record) that save provided, the epic's [initiative record](../artifacts/epic-issue-body.md#initiative-record) and the board identity the brief names, then continue to [Arising Issues](#11-arising-issues).

#### 7. Open the Pull Request

- Use the unit’s change, tasks, criteria and validation evidence.

- Populate the [Template](../artifacts/pull-request-body.md#template) from [Change Evidence](../artifacts/pull-request-body.md#change-evidence), retaining applicable content in [Current Body](../artifacts/pull-request-body.md#current-body) and writing to [Output Body](../artifacts/pull-request-body.md#output-body). For an epic review, [Populate Review Body](../artifacts/pull-request-body.md#populate-review-body).
- All populated fields must meet [Fields](../artifacts/pull-request-body.md#fields).
- [Validate Pull Request Body](../artifacts/pull-request-body.md#validate-pull-request-body) for the populated body, as an epic review where it is one, and correct each finding it provides.

- Verify each result link against [Result Evidence](../artifacts/test-plan.md#result-evidence) before publishing the body.

- Retain the [complete body file](../artifacts/pull-request-body.md#output-body) and any [unresolved evidence](../artifacts/test-plan.md#unresolved-evidence) links for publication.

- [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) with the provided body to open the unit's pull request from each task branch its work changes into its base. The title, the base, the Test Plan, and the issue links must meet [Titles](../artifacts/pull-request-body.md#titles), [Branches](../artifacts/delivery-branches.md#branches), [Test Coverage](../artifacts/pull-request-body.md#test-coverage), and [Issue Links](../artifacts/pull-request.md#issue-links).

- [Confirm Repository Auto-Close](../artifacts/issue.md#confirm-repository-auto-close) for the repository in the project checkout, where the session holds no confirmed setting.
- Supply that setting and the unit's task issue, where one exists, so the pull request opens linked to it.

- For a unit of rows:
  - [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for the epic, its initiative and each task issue of the unit.
  - [Read Initiative Pull Requests](../artifacts/pull-request.md#read-initiative-pull-requests) for that initiative in the epic's repository, with the issues that read provided as its issue files.
  - [Fetch Pull Request Issue Links](../artifacts/pull-request.md#fetch-pull-request-issue-links) with the provided records.
  - [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) for the unit's task rows, with the [Issue Record](../artifacts/issue.md#issue-record) that read provided for the epic, linking every pull request the unit opened to each row as the epic's [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the project checkout, the fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the provided body.

#### 8. Fix the Debt

- A unit of any kind fixes every debt item its validation finds, from running its tests and auditing the definitions it changed, on its task branch, so its open pull request carries each fix before it merges.
- Debt in code outside the unit's change is an issue of its own, arising from the delivery.

- Carry each item outside the unit's change into [Arising Issues](#11-arising-issues).

#### 9. Review the Pull Request

- Follow [Review Cycle](../protocols/review-cycle.md) for each pull request the unit opened, with the [unit checkout](../artifacts/delivery-branches.md#unit-checkout), every criterion in the unit's Coverage, their validation evidence and the unit's record folder.
- On a failure, blocker or hold it provides, report it with each open finding in the session result, and stop before [Merge](#10-merge).
- For a hot-fix unit, Follow [Issue Delivery](../protocols/issue-delivery.md) for the hot-fix with its [delivering pull request](../artifacts/hotfix.md#delivering-pull-request) and every criterion it carries, then [Settle Hot-fix Board Status](../artifacts/hotfix.md#settle-hot-fix-board-status). Correct a criterion left unverified on the task branch and repeat this step; report any Status but In Review and stop before [Merge](#10-merge).
- [Mark Review Ready](../artifacts/pull-request.md#mark-review-ready) for the draft with the node id its metadata names, and confirm the [Review State](../artifacts/pull-request.md#review-state) it provides. A failure is reported and stops before [Merge](#10-merge).

#### 10. Merge

- [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) with check results, following [Test Plan](../artifacts/test-plan.md).

- Follow [Task Pull Request Merge](../protocols/task-pull-request-merge.md) for the task pull request, with the project checkout, the unit checkout and, for a task of an epic, the epic's [initiative record](../artifacts/delivery-branches.md#initiative-record).
- On a confirmed merge:
  - For a task of an epic, [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for the epic.
  - Follow [Task Merge](../protocols/task-merge.md) in the project checkout with that merge result, the unit's current task evidence, the board identity the brief names and, for a task of an epic, the epic's [initiative record](../artifacts/epic-issue-body.md#initiative-record) and the [Issue Record](../artifacts/issue.md#issue-record) that read provided.
- Resume [Arising Issues](#11-arising-issues) when recording returns; a merge or recording blocker remains explicit.

#### 11. Arising Issues

- For each unsaved issue that arose during delivery, [Populate Standalone Body](../artifacts/standalone-body.md#populate-standalone-body), then [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the populated body.

- Follow [Hoist Mode](hoist-mode.md) in the project checkout with those new issue identities, each arising issue an agent review's exclusion saved, and the allowance the brief names, after the pull request is open and epic delivery is recorded.
- [Record Plan Change](../artifacts/plan-change.md#record-plan-change) with each placement it applied and each it held.

#### 12. Report the Changes

- [Populate Planning Record](../artifacts/planning-record.md#populate-planning-record) with the session's [change list](../artifacts/plan-change.md#change-list) and its planning folder.

- [Publish Planning Record](../artifacts/planning-record.md#publish-planning-record) for the record's folder.
- Provide the list with the delivery session result, so the user reads each plan change this session applied and each it held.

## Outcomes

- **Available work started.**
  The user has each authorized available unit of the theme board in a session, with a planning record held for that session.
- **Parallel where the plan allows it.**
  The user has the epics the plan starts together under way at once, and within a unit, work that can proceed together does.
- **Passed work merged.**
  Each open task or hot-fix pull request whose test plan and review have passed is merged, and one a conflict or an open finding blocks stays open with what blocks it named.
- **Review visible on the board.**
  The user sees each completed epic in review on its theme board, with its review pull request ready once its delivery evidence passes, and merges it after their own review.
- **Held work visible.**
  The user sees existing sessions, held records and the evidence each blocked unit needs.
- **One session for each unit.**
  Each authorized unit has its own observed delivery session.
- **Delivery that runs unattended.**
  The authorized scope continues through newly eligible units while capacity permits, including independent work beside blockers and required review.
- **Plan changes applied and reported.**
  The user reads what delivery changed in the plan, and work needing an initiative is left open for them to decide.

## Guidance

- **Allowance.**
  This mode's runs, and every session they dispatch, apply each kind in [Change Kinds](../artifacts/plan-change.md#change-kinds). A change outside them is held and reported.
