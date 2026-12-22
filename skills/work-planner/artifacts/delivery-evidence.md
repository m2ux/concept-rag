# Delivery Evidence

The pull request records and issue links that establish what an initiative's epics have delivered, with the per-epic findings that evidence yields.

## Operations

### Read Delivery Evidence

The pull requests and issue links that establish current delivery.

#### 1. Fetch Delivery Evidence

- Fetch the pull requests and links from [Selected Repositories](#selected-repositories) using [Authenticated Access](#authenticated-access), saving them at [Snapshot Paths](#snapshot-paths).
- [Read Initiative Pull Requests](pull-request.md#read-initiative-pull-requests) with the fetched issue files.
- [Fetch Pull Request Issue Links](pull-request.md#fetch-pull-request-issue-links).
- [Access Development Links](pull-request.md#access-development-links) for the actual complete link sets.

#### 2. Inspect Epic Delivery

- [Inspect Epic Delivery](epic.md#inspect-epic-delivery) with the epic JSON, the [initiative record](#initiative-record) and the current [pull request records and issue-link snapshot](epic-issue-body.md#pull-request-evidence).
- Route the provided [Delivery Findings](epic.md#delivery-findings) to matching, verification or user decisions.

#### 3. Provide Complete Evidence

- Provide the current [Pull Request Records](#pull-request-records), [Issue-Link Snapshot](#issue-link-snapshot) and [Delivery Findings](#delivery-findings) to the requester, reporting incomplete evidence as [Failure](#failure).
- Provide each Retitle finding with its required [Named Delivery](#named-delivery) title, and each Normalized finding with its corrected epic body, for the requester to publish.

- Evidence is complete when every pull request the plan links has a record, whatever its title. Incomplete evidence is a blocker, not a partial result.

## Fields

### Initiative Record

The supplied current issue JSON of the initiative whose epics the evidence covers, as [Initiative Record](initiative.md#initiative-record) defines it.

### Pull Request Records

Every pull request carrying the initiative prefix, across the selected repositories, and every pull request a Work Breakdown row or a Development link of the initiative's issues names, whatever its title and repository, in all states.

### Issue-Link Snapshot

The complete set of Development links between those pull requests and the issues they deliver, read through the access that exposes them whole.

### Delivery Findings

The per-epic [Delivery Findings](epic.md#delivery-findings) the evidence yields.

### Named Delivery

The reference to an epic-delivering pull request, whose title carries that epic's reference as `[I07:E00] Purpose`.

### Selected Repositories

The selected repositories whose delivery evidence is gathered. For an initiative declaring an [initiative branch](delivery-branches.md#initiative-branches), they include every repository holding one of its epics.

### Initiative Prefix

The initiative reference prefix supplied to the pull request fetch.

### Issue Records

The fetched initiative, epic and task issue JSON files.

### Snapshot Paths

The destination pull request and issue-link snapshot files.

### Authenticated Access

Authenticated tracker access for the selected repositories.

### Failure

The operation and error, discrepancy or missing evidence that prevents a verified result.
