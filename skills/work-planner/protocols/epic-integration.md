# Epic Integration

One epic base's review pull request carried to ready and handed to the user to review and merge, on current branch, epic and pull-request evidence.

Follow the [Procedure](#procedure), adhering to [Rules](../rules.md) and [Conventions](../conventions.md).

## Procedure

### 1. Prepare the Evidence

- Where the epic's initiative carries the [Epic Start Declaration](../artifacts/initiative-issue-body.md#epic-start-declaration), complete the epic's [Prerequisite Records](../artifacts/epic.md#prerequisite-records): [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for each unmerged epic it is built on and for that epic's initiative, and [Read Initiative Pull Requests](../artifacts/pull-request.md#read-initiative-pull-requests) for each of those initiatives, and fetch the published agent review records each of their open review pull requests links. The issues, pull request records and published agent review records every later step takes include them.
- [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state) for the supplied review identity, [Read Board State](../artifacts/board.md#read-board-state) for the supplied board unless its absence is confirmed, and [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review) with that fresh metadata and [Published Reviews](../artifacts/pull-request.md#published-reviews).
- For an open review pull request already handed off, ready for review, standing In Review where a board exists, and passing that validation against its current head and target, provide it to the user as [Hand Off](#3-hand-off) does and return without holding it.
- [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review) for each of the review's [Awaited Reviews](../artifacts/pull-request.md#awaited-reviews). When one fails, provide it as the blocker and return without holding it or this review, which stays a draft and is not handed off.
- For an open draft standing In Review, passing that validation, with [Awaited Reviews](../artifacts/pull-request.md#awaited-reviews), provide what it waits for and return without holding it. Once none is open, the run continues below.
- Otherwise, with stale review evidence, a moved target or no handoff yet, continue below.
- Before any preparation, [Hold Epic Review](../artifacts/pull-request.md#hold-epic-review) for the supplied review identity and [Record Epic Review](../artifacts/board-delivery.md#record-epic-review) requesting In Progress with the epic, board identity, fresh pull request records, an empty review-record list and output paths. An absent board item is reported; it does not prevent validation.
- For any failed preparation or readiness gate before the handoff, [Hold Epic Review](../artifacts/pull-request.md#hold-epic-review) and [Record Epic Review](../artifacts/board-delivery.md#record-epic-review) again with their preceding inputs before returning or retrying, including failures between ready and board writes. The confirmed absence of a board is the sole exception to board withdrawal.
- [Confirm Repository Auto-Close](../artifacts/issue.md#confirm-repository-auto-close) for the repository in the project checkout, which the review pull request needs to link its epic.
- [Review Pull Request](review-pull-request.md) with the actual task merges, the epic's issue, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the [initiative record](../artifacts/epic-issue-body.md#initiative-record), the project checkout, the fetched epic bases and that confirmed setting.
- Follow [Change Overview](change-overview.md) with the review pull request identity.
- Resume with its published overview so the complete review body cites the task merges and carries that overview.
- [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state) for the pull request.
- Confirm its head is the epic base and its target is that base's [merge target](../artifacts/delivery-branches.md#merge-target).

### 2. Refresh and Validate

- Where the epic base's [merge target](../artifacts/delivery-branches.md#merge-target) is an [initiative branch](../artifacts/delivery-branches.md#initiative-branches), [Update Initiative Branch](../artifacts/delivery-branches.md#update-initiative-branch) with the project checkout, that branch and the [initiative record](../artifacts/delivery-branches.md#initiative-record). A [Failure](../artifacts/delivery-branches.md#failure) it provides, a conflict included, is a failed preparation.
- [Update Epic Base](../artifacts/delivery-branches.md#update-epic-base) with the project checkout, the epic base and the [initiative record](../artifacts/delivery-branches.md#initiative-record). A [Failure](../artifacts/delivery-branches.md#failure) it provides, a conflict included, is a failed preparation.
- Obtain current criterion verification for the updated result.
- [Read Initiative Pull Requests](../artifacts/pull-request.md#read-initiative-pull-requests) again for the epic's initiative in the epic's repository, with the initiative, epic and task issues as its issue files, and for each other initiative in its [Prerequisite Records](../artifacts/epic.md#prerequisite-records).
- [Fetch Pull Request Issue Links](../artifacts/pull-request.md#fetch-pull-request-issue-links) again, with the provided records.
- [Check Epic Readiness](../artifacts/epic.md#check-epic-readiness) with the current epic, its [initiative record](../artifacts/epic.md#initiative-record), the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and that verification evidence.

#### Changed Branch Content

- When the branch content changes, before checking merge readiness:
  - [Review Pull Request](review-pull-request.md) again with the current task merges, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
  - Follow [Change Overview](change-overview.md) again with the same pull request identity and updated head.

#### Current Review Handoff

- [Review Pull Request](review-pull-request.md) requesting handoff, with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the [initiative record](../artifacts/epic-issue-body.md#initiative-record), confirmed epic readiness and the delivered criteria and validation evidence its [Review Inputs](../artifacts/agent-review.md#review-inputs) take. Resume only with current agent review evidence. If review fixes changed the head, refresh criterion verification, [Check Epic Readiness](../artifacts/epic.md#check-epic-readiness) again for that head with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and the [initiative record](../artifacts/epic.md#initiative-record) and Follow [Change Overview](change-overview.md) again for the updated integration diff.
- Use the confirmed epic readiness, review identity and published agent review records.

- Require [Epic Readiness](../artifacts/pull-request.md#epic-readiness).
- [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state) for [Identity](../artifacts/pull-request.md#identity).

- [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review) with the fresh metadata and [Published Reviews](../artifacts/pull-request.md#published-reviews). On a finding, [Hold Epic Review](../artifacts/pull-request.md#hold-epic-review) and stop.

- With passing evidence, [Record Epic Review](../artifacts/board-delivery.md#record-epic-review) requesting In Review, with the epic, board identity, fresh pull request records and published agent review records. Report an absent board item; integration is not gated on board membership. A refused In Review stops this handoff with the review held.
- For a draft with no [Awaited Reviews](../artifacts/pull-request.md#awaited-reviews) and whose epic stands In Review, or whose board or board item is confirmed absent, [Mark Review Ready](../artifacts/pull-request.md#mark-review-ready) with its node id, as [State](../artifacts/pull-request.md#state) orders the two.

- [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state) again with the same identity, then [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review) again with that fresh metadata and the same published records. For a changed revision, [Hold Epic Review](../artifacts/pull-request.md#hold-epic-review), [Record Epic Review](../artifacts/board-delivery.md#record-epic-review) requesting In Progress, and report the discrepancy. Retain [Review State](../artifacts/pull-request.md#review-state) only with current evidence, or [Failure](../artifacts/pull-request.md#failure) for the changed revision or discrepancy.

- [Fetch Merge Readiness](../artifacts/pull-request.md#fetch-merge-readiness) for the exact current head and target. A conflict, failed or pending check, unmet epic condition or incomplete evidence blocks handoff; [Hold Epic Review](../artifacts/pull-request.md#hold-epic-review) again and [Record Epic Review](../artifacts/board-delivery.md#record-epic-review) requesting In Progress before returning that blocker. A required approving review is the user's to give, and a review kept draft for its [Awaited Reviews](../artifacts/pull-request.md#awaited-reviews) is blocked by no draft state.

### 3. Hand Off

- Refresh the review metadata and [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review) with the published records; any failure returns to refresh and validate, withdrawing ready and In Review before resolving the finding.
- For a review with [Awaited Reviews](../artifacts/pull-request.md#awaited-reviews), provide the draft with its verified head and each of them, and stop. The user merges those first.
- Provide the ready review pull request to the user with its verified head, target, [Epic Readiness](../artifacts/pull-request.md#epic-readiness) and published agent review records, and return.
- The user reviews and merges the review pull request, as [Merge Permission](../artifacts/pull-request.md#merge-permission) states, and the epic's sync records the merge once it lands.
