# Epic Integration

One epic base's review pull request carried to ready and handed to the user to review and merge, on current branch, epic and pull-request evidence.

Follow the [Procedure](#procedure), adhering to [Rules](../rules.md) and [Conventions](../conventions.md).

## Procedure

### 1. Prepare the Evidence

- Where the epic's initiative carries the [Epic Start Declaration](../artifacts/initiative-issue-body.md#epic-start-declaration), complete the epic's [Prerequisite Records](../artifacts/epic.md#prerequisite-records): [Read Tracker Issue](../artifacts/issue.md#read-tracker-issue) for each unmerged epic it is built on and for that epic's initiative, and [Read Initiative Pull Requests](../artifacts/pull-request.md#read-initiative-pull-requests) for each of those initiatives. The issues and pull request records every later step takes include them.
- [Read Board State](../artifacts/board.md#read-board-state) for the supplied board unless its absence is confirmed.
- [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review) in the project checkout for each of the review's [Awaited Reviews](../artifacts/pull-request.md#awaited-reviews), then for the supplied review:
  - Where an awaited one has not passed, provide it as the blocker and return, leaving every review as it stands. This one stays a draft and is not handed off.
  - Where this one has passed, stands In Review where a board exists, and is ready for review or waits for one of them, provide it as [Hand Off](#3-hand-off) does and return, leaving it as it stands.
  - Otherwise continue below.
- [Withdraw the Review](#withdraw-the-review) before any preparation.
- [Confirm Repository Auto-Close](../artifacts/issue.md#confirm-repository-auto-close) for the repository in the project checkout, which the review pull request needs to link its epic.
- [Review Pull Request](review-pull-request.md) with the actual task merges, the epic's issue, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the [initiative record](../artifacts/epic-issue-body.md#initiative-record), the project checkout, the fetched epic bases and that confirmed setting.
- Follow [Change Overview](change-overview.md) with the review pull request identity.
- Resume with its published overview so the complete review body cites the task merges and carries that overview.
- [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state) for the pull request.
- Confirm its head is the epic base and its target is that base's [merge target](../artifacts/delivery-branches.md#merge-target).

#### Withdraw the Review

- [Return to Draft](../artifacts/pull-request.md#return-to-draft) for the supplied review identity and [Record Epic Review](../artifacts/board-delivery.md#record-epic-review) requesting In Progress with the epic, board identity, fresh pull request records and output paths. An absent board item is reported; it does not prevent validation. The confirmed absence of a board is the sole exception to board withdrawal.
- A failed preparation or readiness gate at any point before the handoff, one between the ready and board writes included, comes back here before the run returns its blocker or retries.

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

- Follow [Review Cycle](review-cycle.md) for the review pull request, with the epic base's checkout, the delivered criteria and the updated validation evidence as its [Review Inputs](../artifacts/agent-review.md#review-inputs). Ending without a passed head is a failed gate, provided as the blocker.
- If review fixes changed the head, refresh criterion verification, [Check Epic Readiness](../artifacts/epic.md#check-epic-readiness) again for that head with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and the [initiative record](../artifacts/epic.md#initiative-record) and Follow [Change Overview](change-overview.md) again for the updated integration diff.

- Require [Epic Readiness](../artifacts/pull-request.md#epic-readiness).
- [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state) for [Identity](../artifacts/pull-request.md#identity).
- [Fetch Published Reviews](../artifacts/agent-review.md#fetch-published-reviews) in the project checkout for it and each open review pull request in the epic's [Prerequisite Records](../artifacts/epic.md#prerequisite-records).

- [Record Epic Review](../artifacts/board-delivery.md#record-epic-review) requesting In Review, with the epic, board identity, fresh pull request records and those published reviews. Report an absent board item; integration is not gated on board membership. A refused In Review is a failed gate.
- For a draft with no [Awaited Reviews](../artifacts/pull-request.md#awaited-reviews) and whose epic stands In Review, or whose board or board item is confirmed absent, [Mark Review Ready](../artifacts/pull-request.md#mark-review-ready) with its node id, as [State](../artifacts/pull-request.md#state) orders the two.

- [Fetch Merge Readiness](../artifacts/pull-request.md#fetch-merge-readiness) for the exact current head and target. A conflict, failed or pending check, unmet epic condition or incomplete evidence is a failed gate. A required approving review is the user's to give, and a review kept draft for its [Awaited Reviews](../artifacts/pull-request.md#awaited-reviews) is blocked by no draft state.

### 3. Hand Off

- [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review) in the project checkout for the review. Where it has not passed, report the reason it gives, [Withdraw the Review](#withdraw-the-review), then go back to [Refresh and Validate](#2-refresh-and-validate).
- For a review with [Awaited Reviews](../artifacts/pull-request.md#awaited-reviews), provide the draft with its verified head and each of them, and stop. The user merges those first.
- Provide the ready review pull request to the user with its verified head, target, [Epic Readiness](../artifacts/pull-request.md#epic-readiness) and [Review Eligibility](../artifacts/agent-review.md#review-eligibility), and return.
- The user reviews and merges the review pull request, as [Merge Permission](../artifacts/pull-request.md#merge-permission) states, and the epic's sync records the merge once it lands.
