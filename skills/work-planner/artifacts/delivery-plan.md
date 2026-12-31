# Delivery Plan

The available units, held units, blocked work and merge candidates for one board.

## Operations

### Compute Available Work

Compute available work from supplied board and delivery snapshots and provide [Plan Report](#plan-report) and [Dispatch Export](#dispatch-export) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [workspace](#workspace), [pull request records file](#pull-request-records), [issue link snapshot file](#issue-link-snapshot), [checkout](#project-checkout), [epic base names](#epic-base-names), [engineering worktree](#engineering-worktree), [review records file](#published-reviews), [lane index](#requested-lane), [dispatch export file](#dispatch-export-path).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/deliver.py --items '[<board-items-file>](#board-items)' --prs '[<pull-request-records-file>](#pull-request-records)' --links '[<issue-link-snapshot-file>](#issue-link-snapshot)' --project '[<checkout>](#project-checkout)' --bases '[<epic-base-names>](#epic-base-names)' --engineering '[<engineering-worktree>](#engineering-worktree)' --agent-reviews '[<review-records-file>](#published-reviews)' --lane [<lane-index>](#requested-lane) --dispatch-plan '[<dispatch-export-file>](#dispatch-export-path)'`

- Include each supplied [Off-Board Issues](#off-board-issues) file with `--others`.

- Read each row’s own links from the epic body to determine whether its work is under way.

- Fetch the project checkout’s remote epic bases, [initiative branches](delivery-branches.md#initiative-branches) and long-lived branches before reading producer outputs against them.
- Initiative branches are read from the initiatives in [Board Items](#board-items) and [Off-Board Issues](#off-board-issues). An initiative in neither declares none, unless a pull request titled with its prefix has one of its initiative branches, `i07/<long-lived>`, as base or head: then its initiative branches are unread, and its units are withheld, as the `unresolvable` line states, and its handoff blocked. `initiative_branch.declared_for` implements it.
- Read the [File Inventory](work-item.md#file-inventory) for each free row's linked work item in the supplied engineering worktree.
- Use `--date` to override the [record date](#record-date).
- Omit `--lane` when the run names no lane. Offered units must meet [Admission](lane.md#admission).
- Omit `--dispatch-plan` when no dispatch export is requested.

- The computation runs [Evaluate Lane Admission](lane.md#evaluate-lane-admission) internally for each derived free unit under [Admission](lane.md#admission). The requester decides holds and dispatch, and supplies missing evidence for another pass.

## Fields

### Work Units

A unit is one task row or tasks that name each other in Joins, as [Work Breakdown](epic-issue-body.md#work-breakdown) defines. A unit of rows comes only from an epic that is Ready or In Progress in the supplied board items: the plan offers no other row, and none other is held. A [hot-fix unit](#hot-fix-units) has no row. One unit is one session's work, delivered by one pull request into each epic base it changes. Its first task id and Description determine the planning-folder identity, which every row of the unit is reserved with, and with each epic base it changes its branch and worktree, as [Task Branches](delivery-branches.md#task-branches) names them. The [File Inventories](work-item.md#file-inventory) in the engineering worktree provide the declared files for branch selection.

### Hot-fix Units

A hot-fix is a unit as its [Delivery Unit](hotfix.md#delivery-unit) states, with the branch, base and worktree its [Branch](hotfix.md#branch) names.

### Report Lines

- A `unit` line names one session's tasks, its lane as `lane 2` or `unlaned`, Coverage and record folder, then a branch, base and worktree for each epic base it changes, separated by semicolons: `branch i07/e00/w01-queue-plan-main, base i07/e00/main, worktree .worktrees/i07/e00/w01-queue-plan-main; branch i07/e00/w01-queue-plan-workflows, base i07/e00/workflows, worktree .worktrees/i07/e00/w01-queue-plan-workflows`. One base keeps the unsuffixed branch: `branch i07/e00/w01-queue-plan, base i07/e00/main, worktree .worktrees/i07/e00/w01-queue-plan`. A base cut from an [initiative branch](delivery-branches.md#initiative-branches) names it: `base i07/e00/main from i07/main`. A unit whose rows change the [planning-records branch](delivery-branches.md#planning-records-branch) ends with `push engineering`, and names no branch when that push is all it changes: `record 2026-10-06-943-i07-e00-w02-queue-notes, push engineering`. A hot-fix's line names its prefix and issue: `unit F00 #874: unlaned, coverage AC1, record 2026-10-06-874-f00-key-validation, branch f00-key-validation, base workspace, worktree .worktrees/f00-key-validation`.
- An `invalid` line names a malformed task-table Lane cell or a joined unit with different Lane values. The unit is not offered and the run exits nonzero; the summary counts invalid units.
- An `undeclared` line names a row whose linked work item or [File Inventory](work-item.md#file-inventory) is missing or unreadable, whose inventory is invalid, or whose inventory names a branch with no epic base in an epic with several bases. It also names an open hot-fix whose [target](hotfix-body.md#target) is absent or outside the project's [Branches](delivery-branches.md#branches). The unit is withheld and the run exits nonzero.
- A `hold` line names a row a session holds and the record it links, or a hot-fix its [Delivery Unit](hotfix.md#delivery-unit) holds.
- A `blocked` line names a free row that cannot start under [Task Start](epic.md#task-start), naming the entry or the prerequisite epic it waits for under [Epic Start](epic.md#epic-start), whose joined task is unavailable, or whose base lacks one of its [Prerequisite Heads](delivery-branches.md#prerequisite-heads).
- An `output` line records each output read for a row naming another epic's row, as [Producer Outputs](delivery-branches.md#producer-outputs) states: the producer row, the delivery, the output commit, the consumer revision and commit, and whether it is available there, or why it is unverified. Another names the review whose [open finding](agent-review.md#open-finding) holds the row.
- An `unresolvable` line names a free row carrying a `Depends on` entry nothing can resolve, and the entry as written. The row waits on no delivery, so it is told apart from a blocked one, and a run meeting one exits nonzero.
- An `unresolvable` line also names a unit whose epic's initiative branches are unread, as the initiative-branch rule above states: the unit is offered as no unit, and the run exits nonzero.
- A `merge` line names an open pull request, never a draft, whose [test plan has passed](test-plan.md#passed-plan) and whose head has [passed its review](agent-review.md#review-eligibility), and the base it targets: a task pull request into an epic base, or an open hot-fix's [delivering pull request](hotfix.md#delivering-pull-request) into its target while that hot-fix stands In Review, when no `undeclared` or unresolved line names that hot-fix's target.
- A `review` line names such a pull request whose test plan has passed and which may not merge, and what it lacks: the review pass it is due, the hold with its open findings, its ready state, or its hot-fix's Status.
- An `unrecorded` line names a hot-fix its [Delivery Unit](hotfix.md#delivery-unit) leaves unrecorded, and each merged delivering pull request.
- An unresolved issue reference identifies missing dependency evidence.
- An unresolved hot-fix of a repository other than the project checkout's names its target, which that checkout's [Branches](delivery-branches.md#branches) cannot declare. It is offered once a plan whose project checkout is of its repository finds the target declared.

### Branch Context

The long-lived branch names are the ones [Branches](delivery-branches.md#branches) declares, and the `source` line names their commit. A base whose last segment is not one of those names is ignored. A supplied record date determines the planning folder's day; the default is today.

### Dispatch Export

The optional JSON export holds exactly the available units in report order, following [Execution Order](work-priority.md#execution-order). Each entry has a repository-qualified `id`, its `record` folder and its complete `report` line. Joined rows share one entry, such as `o/r#I07:E00:W01+W02`; a hot-fix uses `o/r#F02`. Diagnostic, held and blocked lines remain in the report and create no export entry.

### Board Items

The current board-items snapshot file, including each issue body. eg `items.json`

### Pull Request Records

The current pull request records snapshot file. eg `prs.json`

### Issue-Link Snapshot

The complete Development relation snapshot file. eg `links.json`

### Published Reviews

The JSON list of published agent review records linked from each open task, hot-fix and epic review pull request, which the `merge` and `review` lines, [Epic Start](epic.md#epic-start) and [Task Start](epic.md#task-start) read, listed as [Published Reviews](agent-review.md#published-reviews) states. eg `reviews.json`

### Epic-Base Names

A comma-separated list of full epic-base branch names. eg `i07/e00/main,i07/e00/workflows`

### Engineering Worktree

The engineering checkout holding each free row's linked work item and its file inventory. eg `<checkout>/.engineering`

### Off-Board Issues

Each resolved off-board issue record supplied through `--others`.

### Requested Lane

The optional requested bare decimal lane index; absent when the run names no lane, meeting [Index](lane.md#index). eg `2`

### Record Date

The optional input selecting the planning-folder day, as [Branch Context](#branch-context) states.

### Dispatch-Export Path

The optional destination file for the dispatch export; absent when no export is requested.

### Plan Report

The computed report. Its units and diagnostic lines must meet [Report Lines](#report-lines).

### Workspace

The checkout holding the installed skill, its scripts and tests.

### Project Checkout

The project repository checkout supplied for branch and delivery reads or writes.

### Failure

The operation and error, discrepancy or missing evidence that prevents a verified result.
