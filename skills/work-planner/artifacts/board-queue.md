# Board Queue

The queue for one theme board: the statuses [Priority Sets](work-priority.md#priority-sets) give initiatives and epics, hot-fix status, status and assignee changes, pending decisions, waiting work, next epics, Ready units and epics waiting on a priority.

## Operations

### Compute Board Queue

Print proposed Status and assignee calls, [report lines](#report-lines) and unresolved issue references for one board queue and provide [Queue Result](#queue-result) to the requester. It exits nonzero for invalid task-table lane assignments or where an [unresolvable dependency](#unresolvable-dependencies) stopped it placing a row.

Command values follow [workspace](#workspace), [board items file](#board-items), [pull request records file](#pull-request-records), [issue link snapshot file](#issue-link-snapshot), [review records file](#published-reviews), [checkout](#project-checkout), [board identity](#board-identity), [board fields file](#board-fields), [output directory](#output-directory), [assignee login](#assignee-login).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/board-queue.py --items '[<board-items-file>](#board-items)' --prs '[<pull-request-records-file>](#pull-request-records)' --links '[<issue-link-snapshot-file>](#issue-link-snapshot)' --agent-reviews '[<review-records-file>](#published-reviews)' --project '[<checkout>](#project-checkout)' --board [<board-identity>](#board-identity) --fields '[<board-fields-file>](#board-fields)' --out '[<output-directory>](#output-directory)' --assignee '[<assignee-login>](#assignee-login)'`

- Fetch each open hot-fix delivering pull request's head and base branches in the project checkout first, so that a head that has only taken its base in is read as [Currency](agent-review.md#currency) states.

- Include each supplied [Resolved Issues](#resolved-issues) file with `--others`.

- Repeat `--unplanned` for each supplied [Unplanned Initiative](#unplanned-initiatives).

- The computation reads [Read Lane Assignments](lane.md#read-lane-assignments) and runs [Validate Lane Unit](lane.md#validate-lane-unit) internally with each complete free unit derived after queue placement.
- Refuse a Status change outside the queue's [write jurisdiction](board-status.md#write-jurisdiction), identifying the issue.
- Distinguish pending decisions and missing evidence under [Completeness](#completeness). The requester supplies further evidence and confirmed decisions for another pass and applies the proposed changes.

- The highest initiative [priority set](work-priority.md#priority-sets) is In Progress, all together. The next set is Ready, all together. Lower sets stay in Backlog. When the highest set leaves In Progress, the Ready set moves to In Progress.
- An initiative in Backlog with no [priority label](work-priority.md#priority-label) stays there. An initiative in Ready with no priority label moves to Backlog, as [Backlog Cascade](#backlog-cascade) states.
- An initiative In Progress with no priority label needs a decision: a positive integer keeps it In Progress; none sends it to Backlog once its epics' work has completed.
- An initiative stays In Progress while an epic its Work Breakdown lists is [active](#epic-activity), [handed off](#epic-handoff) or In Review, even when a higher set has started, as [Item Status](board-status.md#item-status) holds it In Progress. The epic's integration pull request is not activity; the epic's In Review status is what holds the initiative while that pull request awaits the user's review and merge. The highest set moves to In Progress immediately. Once that work completes, a lower set moves to Ready if it is the next number, or Backlog if a number sits between it and the highest.
- An initiative confirmed unplanned follows the same wait, then moves to Backlog as [Backlog Cascade](#backlog-cascade) states.
- An initiative In Review or Done remains in that state.

- Each hot-fix stands where its [Board Status](hotfix.md#board-status) places it, as [Membership](board.md#membership) states.

- On an initiative Ready or In Progress, an [active](#epic-activity) epic is In Progress even with open questions. A delivered task row alone is not activity.
- On that initiative, when an inactive epic can start is [Epic Start](epic.md#epic-start).
- Of the epics that can start, those carrying the highest [Epic Priority](work-priority.md#epic-priority) number are next and Ready, all together. The highest counts the epics already In Progress, so an epic of a lower number waits while a higher one runs.
- An epic with no priority label is never Ready, whatever its siblings' state, so one that can start stays in Backlog.
- Any other Ready or In Progress epic of that initiative moves to Backlog.
- An epic In Review or Done, or [handed off](#epic-handoff), remains in that state.
- A Ready epic of an initiative that is neither Ready nor In Progress moves to Backlog. An epic is Ready only on an initiative Ready or In Progress.
- An initiative kept In Progress only while its epics' work completes readies none of its epics: its active epics are In Progress, and its inactive epics in Ready or In Progress move to Backlog.

## Fields

### Board Identity

The theme board identity as `users/{owner}/projectsV2/{id}` or `orgs/{owner}/projectsV2/{id}`. eg `users/<owner>/projectsV2/9`

### Ready Units

A collection of units, each carrying initiative, epic and member task ids plus its [lane report label](lane.md#report-label). A unit contains one unjoined row or all rows of a unit defined by [Joins](dependency-graph.md#joins). Every member must be free and undelivered and meet [Task Eligibility](#task-eligibility) under its epic's proposed status; row availability follows [Task Delivery](epic-issue-body.md#task-delivery). Units include rows with no linked work item. Status and assignee calls depend on priority and delivery state.

### Proposed Changes

The queue contains calls for Status and assignee changes to initiatives, epics and hot-fixes. Status changes are between Backlog, Ready and In Progress, and a hot-fix's change as its [Board Status](hotfix.md#board-status) gives it. The assignee is the login assigned to work from Ready. Call files occupy the supplied output directory, for example `board/`. They describe proposed changes, not confirmation of live board state.

### Report Lines

| Line | When It Is Printed | What It Names |
| --- | --- | --- |
| `order` | No open initiative has a priority label, and one is not confirmed [unplanned](#unplanned-initiatives) | The open initiatives not confirmed unplanned, including any already In Progress, for a [parallel work map](work-priority.md#priority-sets) |
| `ask` | An initiative is In Progress and has no priority label | That initiative, for a positive integer or none |
| `wait` | An initiative is held In Progress by an epic it lists that is active, handed off or In Review | That initiative, the open delivery pull requests, and each epic In Review, awaiting review or held by a session |
| `reconcile` | An initiative would return to Backlog while an epic of it is active, handed off or In Review | That initiative and each such epic, for the user to finish or release |
| `next` | An initiative is Ready or In Progress and has epics that are Ready | Those epics |
| `unit` | A unit must meet [Ready Units](#ready-units) and [Unit Consistency](lane.md#unit-consistency) | Its initiative, epic and task ids followed by its [Report Label](lane.md#report-label), for example `unit I01:E00:W01+W02: lane 2` |
| `invalid` | A task has an [assignment finding](lane.md#assignments), or a free unit fails [Unit Consistency](lane.md#unit-consistency) | Its affected rows and values; the invalid unit is not reported as Ready, and the run exits nonzero |
| `rank` | An open initiative has an open epic with no priority label that is not [handed off](#epic-handoff) | That initiative and each such epic, for the user to rank |

### Resolved Issues

The supplied off-board dependency issue files, each containing its complete issue record.

### Unplanned Initiatives

The confirmed initiatives left with no priority, each supplied as an issue number or `<owner>/<repo>#<issue-number>`.

### Queue Result

A report containing proposed [changes](#proposed-changes), [Report Lines](#report-lines) and unresolved issue references, with the command exit status. The call files are written in [Output Directory](#output-directory). Pending decisions, missing evidence and invalid assignments remain explicit in the report; this is not a JSON envelope.

### Board Items

The supplied current board items with Status and their complete issue records, at the local paginated snapshot path. eg `items.json`

### Pull Request Records

The supplied complete initiative and hot-fix pull request records, one JSON object per nonempty line at the local file path. eg `prs.json`

### Issue Link Snapshot

The complete supplied pull-request issue-link snapshot at its local JSON path. eg `links.json`

### Published Reviews

The JSON list of published agent-review records linked from each open hot-fix delivering pull request and epic review pull request, listed as [Published Reviews](agent-review.md#published-reviews) states, at its local file path. eg `reviews.json`

### Project Checkout

The supplied checkout of the project. eg `/projects/workflow-server`

### Board Fields

The supplied board-field definitions at their local snapshot path. eg `fields.json`

### Output Directory

The supplied local directory receiving proposed calls. eg `board/`

### Assignee Login

The supplied login assigned to work from Ready. eg `m2ux`

### Workspace

The absolute supplied checkout path holding the installed Work Planner scripts and sandbox helper.

## Guidance

### Backlog Cascade

An initiative that moves to Backlog takes its unstarted epics with it, and each loses its assignees, as [Assignees](board.md#assignees) states. [Item Status](board-status.md#item-status) moves each Ready task issue of a Backlog epic to Backlog, as [Task Eligibility](#task-eligibility) states.

An epic that is [active](#epic-activity), [handed off](#epic-handoff) or In Review is not released. The queue prints a `reconcile` line naming it, and the initiative and every one of its epics stay where they stand until the user finishes or releases that work.

### Epic Activity

An open epic is active while it has task work under way, and [Item Status](board-status.md#item-status) reads it the same way:

- a task row links a reserved planning folder, as [Task Delivery](epic-issue-body.md#task-delivery) defines, or
- an open pull request whose title names the epic, `[Ixx:Eyy]`, is not the epic's integration pull request, whose head is the epic base `ixx/eyy/<branch>` and whose base is `<branch>`.

A delivered row, and the integration pull request, are not activity.

### Epic Handoff

An open epic whose acceptance criteria are all ticked is handed off. [Item Status](board-status.md#item-status) places it In Review once its agent review evidence passes, and holds it In Progress until then. The queue neither readies, parks nor releases it, and it holds its initiative In Progress as an epic In Review does.

### Task Eligibility

A task is Ready only when it can start, as [Task Start](epic.md#task-start) states. The queue reads no delivery in the checkout, so an output in the consumer's own repository and the base's [Prerequisite Heads](delivery-branches.md#prerequisite-heads) stay unverified here, and the delivery survey, which reads one, is where such a row is found available. The queue contains no task issue changes; task status comes from the supplied delivery state.

### Unresolvable Dependencies

A `Depends on` entry that names no row and links no issue, names an issue the run was not given, or names a row the epic it points to does not carry, cannot resolve. No delivery makes it readable, so it is told apart from a prerequisite that has not landed.

- The report names the row and the entry as written, and a run that met one while deciding a placement exits nonzero.
- The epic that row gates keeps the Status it holds. The run proposes no move for it, so a Ready epic stays Ready on an entry nobody can read.
- Every entry of a cell is read, so a cell carrying two names both.

### Completeness

An `order` or `ask` line means a decision is pending. An unresolved issue reference means dependency evidence is missing. Either leaves the queue incomplete.

Invalid lane assignments leave the unit report incomplete and the run exits nonzero. They do not supply placement or assignee inputs.

A complete queue may still propose changes. Live board state has converged when a queue derived from refreshed items is complete and contains no further call. Every other [report line](#report-lines) remains reportable at that point.
