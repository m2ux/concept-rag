# Epic

An epic's prerequisite evidence, task delivery findings, integration readiness and completion state.

## Operations

### Check Epic Prerequisites

The evidence required before starting an epic's work.

#### 1. Identify Named Prerequisites

Identify each prerequisite the initiative row in [Initiative Evidence](#initiative-evidence) names for [Epic Body](#epic-body).

#### 2. Apply Whole-Epic Dependency

Apply the initiative's [whole-epic dependency rule](initiative-issue-body.md#work-breakdown); a task row's reference to a row of another epic gates that row, as [Task Start](#task-start) states, rather than this epic.

#### 3. Confirm Prerequisite Delivery

Confirm from [Prerequisite Records](#prerequisite-records) that each prerequisite epic meets [Epic Start](#epic-start): it is delivered, with every one of its bases [merged](delivery-branches.md#merge-target), or that rule admits it unmerged. Missing records leave the prerequisite unconfirmed.

#### 4. Provide Prerequisite Evidence

Provide the [Prerequisite Evidence](#prerequisite-evidence), identifying each confirmed prerequisite, the epic's [Carried Bases](delivery-branches.md#carried-bases) and each missing condition. Only a confirmed result permits an unstarted epic's bases to be created or its task to be dispatched.

### Inspect Epic Delivery

The delivery findings for one epic from supplied evidence.

#### 1. Match Supplied Delivery

- [Sync Epic](epic-issue-body.md#sync-epic) for the selected epic's [Epic Record](#epic-record) with its [Pull Request Records](#pull-request-records), [Issue Links](#issue-links), the fetched epic bases where the caller supplies them and the [initiative record](epic-issue-body.md#initiative-record), writing a local scratch [Output Body](#output-body).
- A closed epic is normalized to the current Work Breakdown columns before its tasks are read, using the shared format rules. Ambiguous or unsupported table content is a blocker.

#### 2. Provide Delivery Findings

- Provide the [Delivery Findings](#delivery-findings); missing linked pull requests are missing evidence for the caller to supply.
- With a Normalized finding, provide the [Output Body](#output-body) holding the corrected table for the caller to save.

### Check Epic Readiness

The epic's eligibility for integration from current delivery and criterion evidence.

#### 1. Inspect Current Delivery

[Inspect Epic Delivery](#inspect-epic-delivery) for the selected epic with its [Pull Request Records](#pull-request-records), [Issue Links](#issue-links) and [initiative record](#initiative-record).

#### 2. Confirm Integration Conditions

Confirm every task is delivered, every epic criterion has current [Verification Evidence](#verification-evidence) and is ticked, and no open question or unresolved delivery discrepancy remains. An unmerged epic base awaiting integration is expected at this stage. Missing or stale verification leaves readiness unconfirmed.

#### 3. Provide Integration Readiness

Provide the integration readiness in [Delivery State](#delivery-state), with the evidence revisions and each blocker. Readiness establishes the epic's content conditions; the caller supplies pull-request review, target and head-check evidence for the handoff.

## Fields

### Prerequisite Evidence

Each prerequisite has its issue identity and completion state, expected delivery bases and their merge evidence, or its evidence under [Epic Start](#epic-start). With them stand the epic's [Carried Bases](delivery-branches.md#carried-bases), those of each unmerged epic it is built on under [Epic Start](#epic-start) or [Task Start](#task-start). The result identifies confirmed and missing conditions for the candidate epic.

### Delivery State

The epic is identified by its repository and issue number. Its state contains task delivery findings, criterion verification and ticks, open questions, expected delivery bases and their merges, and the revisions supporting the evidence. Integration readiness and completion are separate results, each with its unresolved conditions. An epic may be ready to integrate while one or more bases await merging.

### Delivered Epic

An epic is delivered once its issue is closed as completed, for its initiative's row, for the epics naming it as a prerequisite and for the queue. Its closure as completed requires every one of its bases [merged](delivery-branches.md#merge-target). An open epic, or one closed as not planned, is undelivered, including when every initiative criterion is ticked.

### Epic Start

An epic can start once its Open Questions section is empty and each prerequisite epic its initiative row names lets it start:

- A [delivered](#delivered-epic) prerequisite does.
- An unmerged prerequisite does where the [Epic Start Declaration](initiative-issue-body.md#epic-start-declaration) of the dependent epic's initiative admits it and both epics have the same [merge target](delivery-branches.md#merge-target): they belong to one initiative, or neither one's initiative has an [initiative branch](delivery-branches.md#initiative-branches). The prerequisite may sit in any repository.
  - `reviewed` admits a [handed-off](board-queue.md#epic-handoff) prerequisite. Its review pull requests have [passed their reviews](agent-review.md#review-eligibility) and every check on their heads passes, and so for each unmerged epic it is built on in turn. A head with no check passes.
  - `merged` admits an open one that has a review pull request and whose every task row is delivered, while no review pull request of it has an [open finding](agent-review.md#open-finding).
- Any other prerequisite holds the epic: it starts no work, and once started it takes no new task until the prerequisite lets it start again.

A handed-off prerequisite stands In Review until the user merges it. `board.Board.prerequisite_met` implements the rule.

### Task Start

A free task can start once its epic is Ready or In Progress, no prerequisite holds that epic under [Epic Start](#epic-start), its base holds each of its [Prerequisite Heads](delivery-branches.md#prerequisite-heads), and each entry its Depends on cell names is met:

- A row of its own epic is met once it is delivered.
- A row of another epic is met once it is delivered, as by its merge into that epic's base, and each output it delivered is available as [Producer Outputs](delivery-branches.md#producer-outputs) states.
  - Under a `merged` [Epic Start Declaration](initiative-issue-body.md#epic-start-declaration), the task's own epic base takes the other epic's as one of its [Carried Bases](delivery-branches.md#carried-bases), whether or not that epic has been reviewed. The task starts once its base holds the output.
  - Otherwise that base takes the output from its [merge target](delivery-branches.md#merge-target) once the other epic has merged there, or from a prerequisite [Epic Start](#epic-start) admitted.
  - While a review pull request of a carried epic has an [open finding](agent-review.md#open-finding), no further task naming a row of that epic starts. One already under way finishes, and takes the fix when its base does.
- An issue is met once it is closed as completed.

A row waits for nothing its siblings wait on. `board.Board.met` implements the rule.

### Delivery Findings

| Line | What it names |
| --- | --- |
| Normalized | Closed-epic table corrections present in the output body. |
| Retitle | A merged pull request linked by a task row whose title has no prefix or only a matching initiative or task prefix, or any pull request whose title names an epic of the initiative by a task id, with the required title for publication and readback. The required title keeps the pull request's purpose and carries the row's owning epic prefix, as [Named Delivery](delivery-evidence.md#named-delivery) states, and is published without another confirmation. A title naming another epic is a conflict. |
| Conflict | Tasks that share a pull request and do not name each other in Joins. A row linked to a pull request whose title names another epic. |
| Unmatched | A merged pull request that names the epic and that no row links. |
| In flight | An open pull request that names the epic and that no row links. A pull request whose head is an epic base is not a task match. |
| Draft | An epic base a merged task targets that holds a commit its [merge target](delivery-branches.md#merge-target) lacks and has no open pull request merging it, while a task is undelivered or a criterion is unticked. A base level with or behind its branch is not draft. |
| Unmerged | An epic base its pull requests target that has not merged, as [Merge Target](delivery-branches.md#merge-target) counts a merge, once every task is delivered and every criterion is ticked. A draft pull request is named draft. |
| References | A review pull request whose cited pull requests differ from the task pull requests merged into its base. |
| Changes | A review pull request whose Changes section names, in a code span, a file absent from the head commit of the base it fronts, with that span. A span, less any `#anchor` or `:line` suffix, names a path when it holds a directory and carries an extension or opens with a top-level directory of that head, or is a bare name whose extension a file at that head carries; a component `<branch>:<path>` names its path only for the base of that branch. A path stands where the head holds a file or a directory at it. |
| Uncited | A linked pull request whose task has its own issue and does not link it, or a review pull request that does not link the epic's issue. |
| Note | A row that links its task issue. |
| Unconverted | A row that links an issue lacking the title prefix or label its task issue carries under [Titles](task-body.md#titles), naming what the issue lacks. |
| Unchanged | A row that links a task issue the run was not given. Its Done cell stands, and the epic is not closable until a run is given that issue. |
| Unplaced | A task issue of this epic whose id is not a row. |
| Open questions | The epic's Open Questions section remains. |
| Ready to verify | An unticked criterion whose delivering rows are all delivered and whose linked passed checks do not settle it. |
| Ticked early | A criterion ticked while a delivering row is not delivered. |
| Disagreement | A linked pull request's [test plan](test-plan.md) against the Coverage of the rows it delivers. |
| Target | An open or merged pull request naming the epic off its delivery routes: a task pull request into anything but one of the epic's bases, or an integration pull request into anything but the merge target of the base its head names, other than one merged into a branch [Merge Target](delivery-branches.md#merge-target) counts as the base's merge. Each names the base it belongs in: for a task pull request, the epic base of the long-lived branch its task branch's last slug word names where another of the epic's pull requests comes from a branch of the same stem ending in another long-lived branch, as a unit changing several takes one task branch per base; else of the one its target names; else each epic base as one of them. |
| No epic | A pull request whose title opens with the initiative's id, `[I07`, and names neither an epic as `[I07:E00]` nor a task as `[I07:E00:W01]`: a bare `[I07]`, or an epic id in any other form, such as `[I07:E1]`, other than an [initiative review](pull-request.md#initiative-review), whose head is a declared initiative branch. Nothing reads it as delivery. |
| Source | The configuration path, commit and repository of the [Branches](delivery-branches.md#branches) statement the long-lived branch names were read from. |
| Unevaluable | A [Branches](delivery-branches.md#branches) statement that is absent, empty or unreadable, or a tooling branch resolving to no commit, with its source; no long-lived branches given; a base that would be draft whose commits cannot be compared with its [merge target](delivery-branches.md#merge-target); or a review whose head commit the checkout does not hold, so its Changes paths are unread; each with the reason. |
| Not checked | Each epic check that reads the long-lived branches, while their names are unevaluable. |

An unmet row links a merged pull request while a covered criterion remains unticked. A linked pull request naming another epic is a conflict and delivers its linked task once merged. A missing linked pull request leaves the supplied evidence incomplete.

A coverage disagreement identifies the pull request and row, a criterion absent from either the [test plan](test-plan.md#plan-columns) or row Coverage, an empty Test cell, or prose assigning the criterion to another task. Recording links, verified criteria and Done continues despite that finding.

### Epic Record

The supplied complete current epic issue JSON. eg `issue-943.json`

### Initiative Record

The supplied current issue JSON of the epic's initiative, as [Initiative Record](initiative.md#initiative-record) defines it, whose initiative branches the epic's bases are read against.

### Initiative Evidence

The current initiative body and row, including each prerequisite the row names.

### Prerequisite Records

The current issue and base-merge records for every prerequisite named by the initiative row and, for each unmerged epic the epic is built on under [Epic Start](#epic-start) or [Task Start](#task-start), its initiative, its open review pull requests, their [published reviews](agent-review.md#published-reviews) and head checks.

### Pull Request Records

The supplied current pull request records for the epic. eg `prs.json`

### Issue Links

The complete supplied snapshot of the pull requests' Development-linked issues. eg `links.json`

### Verification Evidence

The criterion verification evidence for the current delivery revisions.

### Base Merges

The complete expected epic-base list and each base's merge evidence into its [merge target](delivery-branches.md#merge-target).

### Output Body

The supplied local scratch destination for the corrected epic body. eg `epic-body.md`

### Epic Body

The supplied complete current epic body text.

## Guidance

### Epic Start Choice

The recommended epic start for an initiative's body, one of the three an [Epic Start Declaration](initiative-issue-body.md#epic-start-declaration) records:

- `merged`, where single tasks link the epics, so each task waits only for the tasks it needs. Its cost is that a review finding can reach work already built on it.
- `reviewed`, where the epics form a chain, each needing the whole of the one before it, so work continues while the user reviews.
- No declaration, where a change requested in an early epic would rework much of what follows, so each epic waits for the merge.
