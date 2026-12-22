# Issue Delivery

The task and epic bodies, or a hot-fix's body, brought to what one pull request's delivery establishes.

Follow the [Procedure](#procedure), adhering to [Rules](../rules.md) and [Conventions](../conventions.md).

## Procedure

### 1. Hot-Fix

- For a [hot-fix](../artifacts/hotfix.md), recorded as its [Delivery Record](../artifacts/hotfix.md#delivery-record) states:
  - [Verify Selected Criteria](../artifacts/acceptance-criteria.md#verify-selected-criteria) for the selected criterion ids against current delivery evidence in the project checkout.
  - [Sync Hot-fix Issue](../artifacts/hotfix.md#sync-hot-fix-issue) for the selected hot-fix and delivering pull request with the provided verified criterion ids.
  - [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the provided body.
  - Provide the saved identity and findings to the caller.
  - Return to the caller.

- For any other issue, continue at [Task Issues](#2-task-issues).

### 2. Task Issues

- [Verify Selected Criteria](../artifacts/acceptance-criteria.md#verify-selected-criteria) for the selected criterion ids against current delivery evidence in the project checkout.
- [Sync Task Issue](../artifacts/task-body.md#sync-task-issue) with the provided verified criterion ids.
- Supply the issue JSON, pull request records, complete issue-link snapshot, delivering pull request number, verified criterion ids, and output body file.

### 3. Epic Rows

- [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) for the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, linking its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), in the project checkout with the fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
- Retain the provided epic body for criterion recording and publication.
- Interpret the provided [Delivery Findings](../artifacts/epic.md#delivery-findings).
- [Populate Epic Issue Body](../artifacts/epic-issue-body.md#populate-epic-issue-body) for a confirmed unplaced task, on the retained epic body, derived from the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided.
- [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) again for the populated body, derived from the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, linking its [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), in the project checkout with the fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).

### 4. Coverage Agreement

- Report the coverage disagreements provided in [Delivery Findings](../artifacts/epic.md#delivery-findings).
- Continue recording links, verified criteria and Done.

### 5. Criteria and Bodies

- Use the epic body provided by Sync Epic.

#### Remaining Criteria

- When verified criterion ids remain unticked in that body:
  - [Tick Verified Criteria](../artifacts/acceptance-criteria.md#tick-verified-criteria) for the provided verified criterion ids on that body, derived from the [Issue Record](../artifacts/issue.md#issue-record) the epic's last save or read provided, with the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) and the epic's [initiative record](../artifacts/acceptance-criteria.md#initiative-record).
  - Retain the body provided by that Tick Verified Criteria call.

#### Body Publication

- [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) with the retained epic body and each [task body](../artifacts/task-body.md#output-body) provided in [Task Issues](#2-task-issues).
- Provide the saved identities, the [Issue Record](../artifacts/issue.md#issue-record) that save provided for the epic, and the findings to the caller.
