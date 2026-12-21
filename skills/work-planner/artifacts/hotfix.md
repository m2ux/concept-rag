# Hot-fix

A hot-fix's board status, delivery unit and branch, delivering pull requests, hold and delivery record, and the operations a general caller applies for a hot-fix.

## Operations

### Settle Hot-fix Board Status

One hot-fix's board item set where [Board Status](#board-status) places it.

#### 1. Read Current Issue

[Read Tracker Issue](issue.md#read-tracker-issue) for the current state of [Hot-fix Identity](#hot-fix-identity).

#### 2. Read Current Board

[Read Board State](board.md#read-board-state) for the board in [Board Evidence](#board-evidence) to obtain the issue’s item and Status. A hot-fix with no item has no Status.

#### 3. Read Review Evidence

For each open [delivering pull request](#delivering-pull-request), [Read Pull Request State](pull-request.md#read-pull-request-state) and [Validate Agent Review](agent-review.md#validate-agent-review) with its metadata and the published agent review records it links. Missing or unreadable evidence is a finding, which holds the hot-fix out of In Review.

#### 4. Apply Required Status

- Apply the [status change](board-status.md#status-change) [Board Status](#board-status) gives that state, Status and review evidence:

##### A Status

- [Place Issue on Board](board.md#place-issue-on-board) with the supplied board, the hot-fix issue and that status, which adds the item where the board has none.
- [Find User](board.md#find-user) for the [Assignee Login](board.md#assignee-login), the user [Assignees](board.md#assignees) gives that Status.
- Where the issue's assignees lack that login, [Save Tracker Issue](issue.md#save-tracker-issue) with that login as the issue's [Assignee](issue.md#assignee).

##### Off the Board, With an Item

- [Remove Board Item](board.md#remove-board-item) with the supplied board owner and number and the item id Read Board State provided.

##### Off the Board, With No Item

- Change nothing; the hot-fix already stands off the board.

#### 5. Provide Settled Board

Provide [Board Result](#board-result) with the settled item, its removal, or the unchanged board.

### Sync Hot-fix Issue

Record the open or merged pull request delivering a hot-fix, tick verified criteria, report whether the hot-fix is closable, and provide [Output Body](#output-body) and [Delivery Findings](#delivery-findings) to the requester.

Command values follow [workspace](#workspace), [hot fix json file](#hot-fix-record), [pull request records file](#pull-request-records), [issue link snapshot file](#issue-links), [pull request number](#delivery-selection).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/sync.py '[<hot-fix-json-file>](#hot-fix-record)' --prs '[<pull-request-records-file>](#pull-request-records)' --links '[<issue-link-snapshot-file>](#issue-links)' --pr [<pull-request-number>](#delivery-selection) --tick '[<criterion-ids>](#delivery-selection)' --fix '[<output-body-file>](#output-body)'`

- A `--pr` that does not deliver the hot-fix is refused, naming the condition it fails.
- `<criterion-ids>` is a comma-separated list of verified criterion ids.

- Tick only criteria the requester has verified. The requester publishes the body and closes the tracker issue under [Delivery Record](#delivery-record).

## Fields

### Delivery Unit

The hot-fix unit record: its issue identity, board state, branch, target base, worktree and delivery evidence.

- An open hot-fix Ready on the board is a delivery unit of its own, whatever any epic's state. Its issue is the unit's task issue; it has no row and no epic record.
- Its Coverage is every criterion it carries. Its record folder takes its prefix and title name as a task id and Description.
- Each file in the session's [File Inventory](work-item.md#file-inventory) lies on the hot-fix's [target](hotfix-body.md#target).
- **Running.**
  Any open pull request whose Development field links it, draft or not, makes it running: it is neither offered nor released, and an In Progress status it holds stays its hold. A linking pull request is enough to keep a second session off it, while only a [delivering pull request](#delivering-pull-request) is merged or recorded as its fix.
- **Unrecorded.**
  A merged delivering pull request on an open hot-fix leaves its merge awaiting the [delivery record](#delivery-record), whoever merged it.
- **Hold.**
  Its In Progress status is its hold: a dispatch sets it, and a return to Ready releases it while it is neither running nor unrecorded.

### Branch

A hot-fix's branch is cut from its [target](hotfix-body.md#target), which its `unit` line names as its base, and is named for its prefix in lowercase and hyphenated with a slug of at most four words from its title's name: `f00-key-validation`. Its worktree is named by its branch, as a task branch's is.

### Delivering Pull Request

A repository-qualified reference to the hot-fix's delivering pull request.

- A pull request delivers a hot-fix when its title opens with the hot-fix's prefix, `[F00] Purpose`, it lives in the hot-fix's repository, its base is the hot-fix's [target](hotfix-body.md#target), and its Development field links the hot-fix.
- It is opened from the hot-fix's [branch](#branch), as a draft.
- Its [State](pull-request.md#state) is ready for review when the current [agent review](agent-review.md#review-record) meets the [Review Rule](#review-rule) and the hot-fix stands In Review.
- A reopened hot-fix still counts a delivering pull request merged before it reopened, since the issue records no reopen time.
- A pull request into a branch the body named as its target before an edit stops counting, since the body names the current target.

### Review Rule

The review rule a hot-fix's [delivering pull request](#delivering-pull-request) takes under [Review Record](agent-review.md#review-record). Its record also carries `base_ref`, the name of its base branch, and is current while it names the head SHA and that base branch: its reviewed change is the head against its target, which a target moving on leaves as it was and a retarget does not.

### Delivery Record

The hot-fix issue's criterion evidence, delivering pull-request reference and closure state.

- A hot-fix's merge is recorded on its own issue alone: its criteria and delivering pull request, then its closure. It records nothing on an epic or initiative.
- Its board item must follow [Board Status](#board-status) once the issue closes.

### Repository

The supplied repository owner and name.

### Hot-fix Record

The supplied complete current hot-fix issue JSON. eg `issue-874.json`

### Board Evidence

The supplied board identity, most recently read board items with Status and field definitions, output directory and assignee login when holding a unit.

### Pull Request Records

The supplied current pull request records. eg `prs.json`

### Issue Links

The complete supplied issue-link snapshot. eg `links.json`

### Delivery Selection

Verified criterion ids may be empty when recording delivery without requesting criterion ticks.

The confirmed delivering pull request number and the verified criterion ids. eg `pull-request-number: 950`, `criterion-ids: AC1`

### Output Body

The supplied local destination for the complete provided body. eg `fixed-874.md`

### Hot-fix Number

The selected hot-fix number for the source issue.

### Board Result

The confirmed saved item, Status and assignee, item removal, unchanged board or discrepancy.

### Delivery Findings

The resulting body and eligibility findings for the supplied hot-fix delivery.

### Workspace

The absolute checkout holding the installed Work Planner scripts and sandbox helper.

### Hot-fix Identity

The supplied source or hot-fix issue's repository, number and URL.

## Guidance

### Board Status

- An open hot-fix stands In Review while a [delivering pull request](#delivering-pull-request) of it is open, it meets [Item Status](board-status.md#item-status)'s In Review condition, and each open delivering pull request has current published [agent review evidence](agent-review.md#review-record). It stands In Progress while one is open and any of these fails. The pull request's draft state decides nothing.
- With no delivering pull request open, an open hot-fix holding In Progress or In Review is In Progress, and any other is Ready, whatever any initiative's or epic's [priority](work-priority.md#priority-sets). It reaches the board as its [placement](placement.md#disposition-conditions) orders.
- A closed hot-fix takes the status [Closure](board-status.md#closure) gives a closed issue.
- At each Status a hot-fix takes the assignee [Assignees](board.md#assignees) gives an issue there, and one removed from the board keeps the assignees it holds.
- No initiative or epic waits on a hot-fix, and a hot-fix waits on none.
