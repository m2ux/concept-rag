# Review Pull Request

The draft pull request and body that present one epic base's, or one initiative branch's, delivered changes for review.

Follow the [Procedure](#procedure), adhering to [Rules](../rules.md) and [Conventions](../conventions.md).

## Procedure

### 1. Find

- Use the review number in the supplied delivery findings.

#### Missing Review Number

- When the review number is absent:
  - [Find Review Pull Request](../artifacts/pull-request.md#find-review-pull-request) with the repository and the review head: the epic base, or the [initiative branch](../artifacts/delivery-branches.md#initiative-branches) of an [initiative review](../artifacts/pull-request.md#initiative-review).
  - Use its provided number or absence result.

#### Existing Review

- For an existing review, [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state).

### 2. Populate

- For an epic review, [Populate Review Body](../artifacts/pull-request-body.md#populate-review-body) with the existing body when present and the actual task merges into the base.
- For an initiative review, [Populate Review Body](../artifacts/pull-request-body.md#populate-review-body) with the existing body when present and the epic review pull requests merged into the initiative branch, as the initiative's [pull request records](../artifacts/initiative-issue-body.md#pull-request-records) hold them.

### 3. Publish

- When an existing review needs its body updated, the first task merges, a draft is reported, an unmerged base has no review, or an initiative branch is reported unmerged with no open pull request:
  - [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) with the provided file and the review's [Kind](../artifacts/pull-request.md#kind), supplying its number for an existing review, and for a new one the epic's or initiative's issue with the repository setting the caller confirmed. The epic or initiative stays open until integration and closure checks pass.
  - For an epic review:
    - [Read Initiative Pull Requests](../artifacts/pull-request.md#read-initiative-pull-requests) again for the epic's initiative in the epic's repository, with the initiative, epic and task issues as its issue files.
    - [Fetch Pull Request Issue Links](../artifacts/pull-request.md#fetch-pull-request-issue-links) again, with the provided records.

### 4. Confirm

- [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state) for the published review.
- Compare its complete body with the published file.
- For an epic review:
  - [Sync Epic](../artifacts/epic-issue-body.md#sync-epic) with the current epic, the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence), the project checkout and the fetched epic bases and the [initiative record](../artifacts/epic-issue-body.md#initiative-record).
  - Retain its cited-versus-actual merge findings and its Changes path findings with the review identity. The session recording each task merge owns this update.
  - Provide the current [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) to the caller.
- For an initiative review, [Sync Initiative](../artifacts/initiative-issue-body.md#sync-initiative) with the current initiative JSON, every linked epic's JSON and the initiative's refreshed [pull request records](../artifacts/initiative-issue-body.md#pull-request-records), and retain its findings with the review identity.

### 5. Review the Integration

- When the caller requests handoff and supplies confirmed epic readiness, or, for an initiative review, [Delivery Findings](../artifacts/initiative.md#delivery-findings) whose only unmet condition is the initiative branch's merge:
  - [Produce Agent Review](../artifacts/agent-review.md#produce-agent-review) for the resulting head with fresh metadata, the epic base's checkout for an epic review or the initiative branch's for an initiative review, the delivered criteria, updated validation evidence and the [planning folder](../artifacts/planning-record.md#planning-folder) of the review pull request's own record, whose reference is its number: the one holding its architecture overview where one is published, and otherwise the folder the Populate Planning Record that follows creates.
  - [Populate Planning Record](../artifacts/planning-record.md#populate-planning-record) with its provided record, and [Publish Planning Record](../artifacts/planning-record.md#publish-planning-record).
  - [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) to link that published record from the review body, preserving its references and overview.
  - Fetch the published record and fresh pull request metadata; [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review). A blocker returns without handoff; for an epic review, current board delivery evidence holds the epic In Progress.
  - Provide the confirmed review evidence with the review identity and delivery findings. Ordinary task-merge publication returns the draft identity without completing handoff.
