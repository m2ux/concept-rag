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
