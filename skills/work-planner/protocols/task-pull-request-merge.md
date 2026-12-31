# Task Pull Request Merge

One open task pull request whose [test plan](../artifacts/test-plan.md#passed-plan) and [review](../artifacts/agent-review.md#review-eligibility) have passed merged into its base, with the epic base and the task branch brought current for that merge.

Follow the [Procedure](#procedure), adhering to [Rules](../rules.md) and [Conventions](../conventions.md).

## Procedure

### 1. Confirm Repository and Base

- [Confirm Repository Auto-Close](../artifacts/issue.md#confirm-repository-auto-close) for the repository in the project checkout.
- Confirm the task pull request targets the base [Task Branches](../artifacts/delivery-branches.md#task-branches) names for it.
- An epic base carries no review requirement of its own; carry any applicable target review requirement into [Merge Verified Task Pull](#2-merge-verified-task-pull).

### 2. Merge Verified Task Pull

- Where its base is an [epic base](../artifacts/delivery-branches.md#epic-bases), [Update Epic Base](../artifacts/delivery-branches.md#update-epic-base) with the project checkout, that base and the epic's [initiative record](../artifacts/delivery-branches.md#initiative-record).
- On a [Failure](../artifacts/delivery-branches.md#failure) it provides, a conflict or a checkout that is not clean included, provide it to the caller and stop, leaving the pull request open.
- [Fetch Merge Readiness](../artifacts/pull-request.md#fetch-merge-readiness) for the task pull request and its base.
- [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review) with that metadata, every review record the pull request's body links and the unit checkout. Where the head has not passed, provide what it lacks to the caller and stop, leaving the pull request open.
- [Merge Delivery Pull Request](../artifacts/pull-request.md#merge-delivery-pull-request) with the verified head, target requirements, [Repository Prerequisite](../artifacts/pull-request.md#repository-prerequisite) and passing [Readiness Evidence](../artifacts/pull-request.md#readiness-evidence), without further confirmation.
- Stop on `human-handoff`, `harness-denial` or an unconfirmed mutation outcome, providing the result to the caller.

- Only for `github-refusal`, refresh once:
  - [Update Task Branch](../artifacts/delivery-branches.md#update-task-branch) with the unit checkout, the task branch and its base.
  - [Fetch Merge Readiness](../artifacts/pull-request.md#fetch-merge-readiness) again for the updated task head.
  - [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review) again with that head's metadata, the same records and the unit checkout, stopping as before.
  - [Merge Delivery Pull Request](../artifacts/pull-request.md#merge-delivery-pull-request) once more with that verified evidence. Continue to confirmation only for `confirmed-merge`; provide any other result to the caller without another attempt. A conflict or repeated refusal leaves the pull request open with the blocker reported.

### 3. Confirm Task Merge Result

- Only for `confirmed-merge`, [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state) to confirm the merged state, head, base and merge commit.
- Provide [Merge Result](../artifacts/pull-request.md#merge-result), or [Failure](../artifacts/pull-request.md#failure) with the unresolved conflict, refusal or handoff.
