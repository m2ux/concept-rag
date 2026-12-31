# Review Cycle

One pull request taken through review passes until its head passes, or held as a draft with its open findings. Every review of a pull request follows it, and its caller supplies the [Review Inputs](../artifacts/agent-review.md#review-inputs) and takes what a passed head admits.

Follow the [Procedure](#procedure), adhering to [Rules](../rules.md) and [Conventions](../conventions.md).

## Procedure

### 1. Read the Pass Due

- [Fetch Remote Branch](../artifacts/delivery-branches.md#fetch-remote-branch) in the project checkout with the pull request's base branch.
- [Read Pull Request State](../artifacts/pull-request.md#read-pull-request-state) for its full metadata, and fetch every review record its body links as [Published Reviews](../artifacts/agent-review.md#published-reviews). Unreadable metadata, or a closed pull request, is provided as [Failure](../artifacts/pull-request.md#failure), and the cycle stops.
- [Validate Agent Review](../artifacts/agent-review.md#validate-agent-review) with both and the [reviewed checkout](../artifacts/agent-review.md#reviewed-checkout), which reads the passes already made, in whichever session, from their records:
  - A head that has passed ends the cycle. Provide it with its record.
  - A held pull request goes to [Hold](#5-hold).
  - Where a finding of the last record has neither a pushed fix nor a reason against it, go to [Settle the Findings](#4-settle-the-findings).
  - Otherwise [Make the Pass](#2-make-the-pass).

### 2. Make the Pass

- At most five passes of a pull request may find something, and one that finds nothing uses none of them. A head or target that moves later is read again at no cost.
- The first pass reads the whole change: the complete target-to-head diff. Each later pass reads as new code what has changed since the last record, with what that touches: the fixes, and of a target taken in, what it changes for the pull request's code. After a change of base branch, a pass reads the whole change again.
- A later pass also checks each finding of the pass before, and one that still stands is found again.
- The reviewer is one sub-agent in a fresh context that wrote none of what it reads. Where the harness provides no sub-agent dispatch, provide the [Review Blocker](../artifacts/review-finding.md#review-blocker) and stop.
- Give it the [Review Inputs](../artifacts/agent-review.md#review-inputs), the findings of the passes before with any reason against one, [Review Scope](../artifacts/agent-review.md#review-scope) and these instructions:
  - Read the affected definitions and callers, the behavior and failure paths, and every criterion's verification evidence. Test counts alone establish nothing.
  - Change nothing, and return each finding with its severity and each excluded observation with its evidence.

### 3. Record the Pass

- For each excluded observation, [Save Tracker Issue](../artifacts/issue.md#save-tracker-issue) for a new arising standalone issue with no agent-engineering prefix, placed as its [Placement](../artifacts/standalone-body.md#placement) states. One with an unresolved classification, missing evidence or an unsaved issue is a finding.
- Write the pass's [Review Record](../artifacts/agent-review.md#review-record) after each earlier one of the pull request.
- [Populate Planning Record](../artifacts/planning-record.md#populate-planning-record) with it in the supplied folder, [Publish Planning Record](../artifacts/planning-record.md#publish-planning-record), and [Publish Pull Request](../artifacts/pull-request.md#publish-pull-request) to link it from the body beside the earlier ones. An [Open Finding](../artifacts/agent-review.md#open-finding) is published before its fix, so that whatever it holds waits.

### 4. Settle the Findings

- Where the pass found something and is not the last, fix every finding on the reviewed branch, blocking or not, with the smallest edit that makes the criteria hold:
  - When findings cluster in one mechanism, question that mechanism; removing it is preferred to guarding it.
  - Run appropriate regression checks, push the branch and refresh the validation evidence.
- A finding the evidence shows to be wrong, or that is put right outside the branch, needs no push. Give the next pass the reason: that pass decides, and its record states what settles the finding.
- A finding that cannot be fixed within the session's allowance goes to [Hold](#5-hold).
- Return to [Read the Pass Due](#1-read-the-pass-due), which ends the cycle or names what follows.

### 5. Hold

- [Hold Review](../artifacts/pull-request.md#hold-review) for the pull request, which merges nowhere while it is held.
- Provide its confirmed draft state and each open finding for the user.
- Once its passes are used up, no further one is made, and the user has two ways on: they merge it themselves, or it is closed and a replacement opened from the same branch, which starts a cycle of its own.
