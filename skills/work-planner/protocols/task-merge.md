# Task Merge

What the task, epic, board and initiative records, or a hot-fix's issue, become after one confirmed task merge.

Follow the [Procedure](#procedure), adhering to [Rules](../rules.md) and [Conventions](../conventions.md).

## Procedure

### 1. Record a Hot-Fix

- For the merge of a [hot-fix](../artifacts/hotfix.md), recorded as its [Delivery Record](../artifacts/hotfix.md#delivery-record) states:
  - Follow [Issue Delivery](issue-delivery.md) for the hot-fix, with the merge result and the complete issue-link snapshot as its evidence.
  - Follow [Issue Closure](issue-closure.md) for the hot-fix issue when eligible.
  - [Settle Hot-fix Board Status](../artifacts/hotfix.md#settle-hot-fix-board-status) in the project checkout with the supplied board and the hot-fix issue.
  - Return to the caller.

- For any other merge, continue at [Read and Record](#2-read-and-record).

### 2. Read and Record

- [Read Delivery Evidence](../artifacts/delivery-evidence.md#read-delivery-evidence) with the fetched initiative and task issue JSON and the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided. The fetched initiative is the epic's [initiative record](../artifacts/epic-issue-body.md#initiative-record) every later step supplies.
- When it provides a Retitle or Normalized [delivery finding](../artifacts/epic.md#delivery-findings):
  - [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) with each Retitle finding's pull request and required title.
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with each Normalized finding's corrected epic body.
  - [Read Delivery Evidence](../artifacts/delivery-evidence.md#read-delivery-evidence) again with the same [initiative record](../artifacts/delivery-evidence.md#initiative-record) and other inputs, taking for each saved epic the [Issue Record](../artifacts/issue.md#issue-record) its Normalized save provided, and use its refreshed evidence.
- Follow [Issue Delivery](issue-delivery.md) for the delivered unit, with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the [initiative record](../artifacts/epic-issue-body.md#initiative-record), the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided and, as the epic's [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), each row of the unit with the merged pull request or the pushed commit.
- Follow [Issue Closure](issue-closure.md) for an eligible task issue.

### 3. Review

[Review Pull Request](review-pull-request.md) for the affected epic base, with the epic's issue, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the [initiative record](../artifacts/epic-issue-body.md#initiative-record), the project checkout, the fetched epic bases and the repository setting confirmed for the session.

### 4. Complete When Ready

- When every task and criterion is complete:
  - Follow [Epic Integration](epic-integration.md) with the epic identity and body, the [initiative record](../artifacts/epic-issue-body.md#initiative-record), review identity, project checkout, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), criterion verification evidence and supplied board identity. An unmet delivery or handoff condition stays pending.

### 5. Close the Epic

- After every epic base has merged:
  - [Read Initiative Pull Requests](../artifacts/pull-request.md#read-initiative-pull-requests) again, with the initiative, epic and task issues as its issue files.
  - [Fetch Pull Request Issue Links](../artifacts/pull-request.md#fetch-pull-request-issue-links) again, with the provided records.
  - [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) for the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, linking the same [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), in the project checkout with the fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
  - Follow [Issue Closure](issue-closure.md) when eligible, with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
  - [Sync Initiative](../artifacts/initiative-issue-body.md#sync-initiative) with the current initiative, every linked epic record and the initiative's [pull request records](../artifacts/initiative-issue-body.md#pull-request-records). Initiative completion does not gate the epic's closure. The epic entering review is the one board change a task merge makes, and the initiative is left to its own sync.

### 6. Provide the Epic Record

Provide the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save provided to the caller.
