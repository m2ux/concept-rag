# Advance Mode

Decides which initiatives, epics and hot-fixes on a theme board are underway and which are next, from current recorded delivery.

Follow the [Procedure](#procedure), adhering to [Rules](../rules.md) and [Conventions](../conventions.md) and ensure all [Outcomes](#outcomes) are met.

## Procedure

### 1. Select the Board

- [Select Project Board](../artifacts/board.md#select-project-board) with the requested theme or board identity.

- Use the provided owner and board number for [Sync](#2-sync) and [Fetch](#3-fetch).
- Resolve a pending theme selection before continuing.

### 2. Sync

- Follow [Sync Mode](sync-mode.md) for each open initiative on the selected board, with the allowance the caller supplied.

- Wait for its saved delivery results before [Fetch](#3-fetch).
- Provide any blocker that prevents current delivery from being established.

### 3. Fetch

- [Read Board State](../artifacts/board.md#read-board-state) for the current board items and Status field.
- [Fetch All Delivery Pull Requests](../artifacts/pull-request.md#fetch-all-delivery-pull-requests) for the [repositories](../artifacts/board.md#repositories) and items Read Board State provided, and the issue of each epic its initiatives' rows or its epics' task rows name that is no item.
- [Fetch Pull Request Issue Links](../artifacts/pull-request.md#fetch-pull-request-issue-links) for those pull requests, which is where the issue each one delivers is read.
- Fetch the published agent review records linked from each open hot-fix delivering pull request and epic review pull request into one [Published Reviews](../artifacts/board-queue.md#published-reviews) file; absent or unreadable evidence holds that hot-fix out of In Review and decides what may start from that epic, as [Epic Start](../artifacts/epic.md#epic-start) and [Task Start](../artifacts/epic.md#task-start) state.
- [Read Board Configuration](../artifacts/board.md#read-board-configuration) for the board fields.
- [Find User](../artifacts/board.md#find-user) for the assignee login.

### 4. Plan

- [Compute Board Queue](../artifacts/board-queue.md#compute-board-queue) in the project checkout for the selected board.

- Include every resolved off-board issue file and confirmed unplanned initiative identity.

### 5. Resolve Missing Evidence

- For each unresolved issue reference:
  - [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) into a file.
  - Add the provided file to the resolved off-board issue files.
- [Compute Board Queue](../artifacts/board-queue.md#compute-board-queue) in the project checkout for the selected board with the retained published review snapshot, retaining resolved issue files and confirmed unplanned initiative identities.
- Repeat while references remain unresolved; an unavailable issue leaves the queue pending.

### 6. Resolve Queue Decisions

- Decide only from an `order` or `ask` line in [Report Lines](../artifacts/board-queue.md#report-lines), each of which is a re-prioritisation.

- [Check Plan Change Autonomy](../artifacts/plan-change.md#check-plan-change-autonomy) for each line, with the allowance the caller supplied.

- For an automatic `order` or `ask` line, use these recommendations:
  - For `order`, priority 1 on every open initiative already In Progress or named by an open pull request, and no number on the rest. Where no initiative qualifies, nothing is under way and the line has no recommended answer.
  - For `ask`, the number of the highest set already running, so the initiative joins it, or 1 where no initiative carries a priority label.

- For an automatic line, take its recommended decision and [Record Plan Change](../artifacts/plan-change.md#record-plan-change) with that decision.
- A held line, and an automatic one the recommendation leaves without an answer, is settled as [Held Change](../artifacts/plan-change.md#held-change) states, following the interview rules in the [guidelines](../guidelines.md#modes) where it reaches the user.
- A held or unanswered decision under an allowance has no user to answer it: provide the pending queue with the [change list](../artifacts/plan-change.md#change-list) and stop. [Write](#7-write) treats that queue as incomplete.
- A held decision put to the user continues with the user's answer; one the user leaves unanswered stops this step as one under an allowance does.

- For `order`:
  - The answer is the [parallel work map](../artifacts/work-priority.md#priority-sets): a positive integer or none on each listed initiative.
  - Record each initiative answered none as confirmed unplanned.

- For `ask`:
  - The answer is a positive integer or none.
  - Record the initiative's identity as confirmed unplanned when the answer is none.

- After an answer, including an allowed automatic answer:
  - [Ensure Repository Labels](../artifacts/repository-labels.md#ensure-repository-labels) with the [priority label](../artifacts/work-priority.md#priority-label) each confirmed number names, for every repository holding one of those initiatives.
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with each initiative identity and its confirmed priority-label addition.
  - On a failed save, provide the failure with the pending queue and stop this continuation.
  - [Read Board State](../artifacts/board.md#read-board-state) again.
  - Check that the refreshed board items confirm every saved priority-label addition.
  - On an unavailable or disagreeing readback, provide the discrepancy with the pending queue and stop this continuation.
  - [Compute Board Queue](../artifacts/board-queue.md#compute-board-queue) in the project checkout for the selected board using refreshed board items and the retained pull request, issue-link and published review snapshots, retaining resolved issue files and confirmed unplanned initiative identities.
  - Resolve any further missing evidence through [Resolve Missing Evidence](#5-resolve-missing-evidence).

- Repeat this step while an answer leaves a further decision pending.
- Continue to [Write](#7-write) only when the refreshed queue meets [Completeness](../artifacts/board-queue.md#completeness).
- Provide the [change list](../artifacts/plan-change.md#change-list) with the queue, so the caller reports each decision this mode made and each it held.

### 7. Write

- Once the queue is [complete](../artifacts/board-queue.md#completeness), run each proposed Status and assignee call it provided.

- [Read Board State](../artifacts/board.md#read-board-state) again.
- [Compute Board Queue](../artifacts/board-queue.md#compute-board-queue) in the project checkout for the selected board using refreshed board items and the retained pull request, issue-link and published review snapshots, retaining resolved issue files and confirmed unplanned initiative identities.
- Resolve new missing evidence or decisions through [Resolve Missing Evidence](#5-resolve-missing-evidence) and [Resolve Queue Decisions](#6-resolve-queue-decisions).
- Repeat this step until the refreshed queue is complete and contains no further call.

### 8. Report

Report each move and each line in [Report Lines](../artifacts/board-queue.md#report-lines).

## Outcomes

- **A queue.**
  The user has a queue for one theme: which initiatives are underway together, which are next, and which wait.
- **A parallel work map.**
  The user has a ranking that sets which initiatives run together and which wait.
- **Epics follow the initiative.**
  The user sees which epics of each initiative are underway, which are next, which wait on a ranking, and which work waits for them to reconcile it.
