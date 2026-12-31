# Pull Request

A pull request's identity, head and base, issue links, review state and merge result. Its populated body is an input.

## Operations

### Merge Delivery Pull Request

One delivery pull request's confirmed merge, human handoff or classified refusal.

#### 1. Read Target Review Requirements

- When the pull request is an epic review, its head an [epic base](delivery-branches.md#epic-bases), or an [initiative review](#initiative-review), its head an [initiative branch](delivery-branches.md#initiative-branches), provide [Merge Result](#merge-result) with outcome `human-handoff` and the verified head, and return without a merge attempt. The user reviews and merges every epic and initiative review pull request, whatever its target's protection.
- Read the supplied [Target Requirements](#target-requirements) alongside the [Verified Head](#verified-head) and confirm the supplied [Merge Authorization](#merge-authorization) against [Merge Permission](#merge-permission).
- When the target is the default branch or requires an approving review from a person, provide [Merge Result](#merge-result) with outcome `human-handoff`, the verified head and target requirements, and return without a merge attempt. The reviewer owns the merge even when every other condition holds.
- An agent cannot approve a [pull request](#identity) it opened.
- Keep approval with that reviewer. Another account, an administrative bypass or a setting change cannot supply it. Changing repository protection requires the user's explicit authorization, asked for separately.
- For example, workflow-server's `main` requires one approving review, so a hot-fix into it stops at ready.
- Otherwise continue to merge approved delivery only when the authorization permits this delivery target and [Repository Prerequisite](#repository-prerequisite) is confirmed; provide a missing condition as [Failure](#failure) and return.

#### 2. Merge Approved Delivery

- Merge Pull Request with the current [Readiness Evidence](#readiness-evidence), authorization, target requirements and exact verified head SHA.

Merge the task pull request at the supplied verified head and provide [Merge Response](#merge-response) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [owner](#repository), [pull request number](#identity), [head sha](#verified-head).

`gh api --method PUT repos/[<owner>](#repository)/[<repo>](#repository)/pulls/[<pull-request-number>](#identity)/merge -f merge_method=merge -f sha=[<head-sha>](#verified-head) --jq '{merged, message, sha}'`

- Require [Merge Authorization](#merge-authorization) before executing the command.

- Require the supplied [readiness evidence](#readiness-evidence) and authorization before issuing the merge.
- The merge method is a merge commit. The endpoint refuses a different head; the refusal is evidence for fresh verification, never confirmation of a merge.

##### Mutation Outcome

- Retain its [Merge Response](#merge-response), or the observed permission-layer refusal or [Failure](#failure).
- When the harness declines to execute the mutation, provide [Merge Result](#merge-result) with outcome `harness-denial`, the verified head and target, the observed refusal and missing permission, and return. GitHub supplies no response to that attempt. Report current ready-and-verified state only while its evidence remains current; this outcome requests no human approval and permits no further merge attempt in this run.
- When GitHub returns a refusal, including a head-SHA mismatch or a response with `merged: false`, provide [Merge Result](#merge-result) with outcome `github-refusal`, the exact attempted head and target and GitHub's refusal evidence, and return for the caller's bounded fresh-verification route.
- For an unreadable response or transport failure, provide [Failure](#failure) with the unknown mutation outcome and return; no merge is confirmed.
- Only a response with `merged: true` continues to confirm the merge.

#### 3. Confirm Delivery Merge

- Read Merge Result for the same [Identity](#identity).

Read the merge state, merge commit, head and base of a pull request and provide [Merge State](#merge-state) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [owner](#repository).

`gh api repos/[<owner>](#repository)/[<repo>](#repository)/pulls/[<pull-request-number>](#identity) --jq '{merged, merge_commit_sha, head: .head.sha, base: .base.ref}'`

- Compare its [Merge State](#merge-state) with the verified head, target and mutation's merge commit.
- On a missing merge, changed head or target, absent merge commit or disagreeing commit, provide [Failure](#failure) with the discrepancy and return.
- Provide [Merge Result](#merge-result) with outcome `confirmed-merge`, the verified head and target, and the confirmed merge commit.

### Access Development Links

The observed or updated Development relation for a pull request.

#### 1. Read Complete Development Relation

- For a read-only [Link Request](#link-request), use [Authenticated Access](#authenticated-access):
  - [Read Pull Request State](#read-pull-request-state) for the [pull request](#identity)'s metadata, which carries the `html_url` the capture keys it by.
  - [Capture Pull Request Links](#capture-pull-request-links) with that record and provide its entry, every page read. An unreadable relation is a blocker, not an empty link set.

#### 2. Edit Authorized Development Relation

- For a link edit:
  - Require confirmed [Repository Prerequisite](#repository-prerequisite); an unconfirmed setting blocks the edit.
  - For an addition, Set Development Link with the pull request and [Issue Identity](#issue-identity).
  - For removal of an abandoned or incorrect link:
    - Require [Removal Decision](#removal-decision).
    - Remove Development Link with those identities.

**Set Development Link.**  Add one pull request to an issue's Development relation, read the relation back from both ends, keep the Status of the issue's board items, and provide [Development Relation](#development-relation) to the requester, or [Failure](#failure) if the operation fails.

**REST gap:** REST exposes no write to the Development relation; `addCloseIssueReferences` is a GraphQL mutation alone. REST lists no issue's board items either; each board's Status is written through REST.

Command values follow [workspace](#workspace).

`cd "[<workspace>](#workspace)" && python3 skills/work-planner/scripts/development-link.py add --issue [<issue-owner>](#issue-identity)/[<issue-repo>](#issue-identity)#[<issue-number>](#issue-identity) --pull [<pr-owner>](#identity)/[<pr-repo>](#identity)#[<pull-request-number>](#identity)`

- Require [Authenticated Access](#authenticated-access), [Repository Prerequisite](#repository-prerequisite) before executing the command.

- The issue and [pull request](#identity) may sit in different repositories, and the pull request may be a draft on any base branch.
- The script reads both node ids through REST and sends `addCloseIssueReferences` from a generated query file, so the command runs outside `sbx`, where `gh` reaches the tracker.
- GitHub's project rule moves a linked issue's board item to In Progress shortly after the link. The script reads the item's Status on each board before a new link, watches the items for a short, bounded time after it, and prints `restored:` for each one it returned to its earlier Status.
- Exit 0 means the issue holds the pull request exactly once, the pull request holds the issue, every other link on the issue stands, and no item is left where the rule moved it. Running it again for a linked pair holds the same relation.
- Exit 1 prints `failed:` with the operation, the step and the tracker's error, or `discrepancy:` with the relation read back. Unreadable board items are such a failure, and nothing is linked.
- Exit 1 with `unrestored:` leaves the link standing. It names each item not confirmed at its earlier Status, that Status and why; [Place Issue on Board](board.md#place-issue-on-board) with that Status settles it, since linking the pair again restores nothing.

**Remove Development Link.**  Remove one pull request from an issue's Development relation, read the relation back from both ends, and provide [Development Relation](#development-relation) to the requester, or [Failure](#failure) if the operation fails.

**REST gap:** REST exposes no write to the Development relation; `removeCloseIssueReferences` is a GraphQL mutation alone.

`cd "[<workspace>](#workspace)" && python3 skills/work-planner/scripts/development-link.py remove --issue [<issue-owner>](#issue-identity)/[<issue-repo>](#issue-identity)#[<issue-number>](#issue-identity) --pull [<pr-owner>](#identity)/[<pr-repo>](#identity)#[<pull-request-number>](#identity)`

- Require [Authenticated Access](#authenticated-access), [Removal Decision](#removal-decision) before executing the command.

- The script sends `removeCloseIssueReferences` from a generated query file, so the command runs outside `sbx`.
- Exit 0 means neither end holds the other and every other link on the issue stands.
- Exit 1 prints `failed:` or `discrepancy:` with the operation, step and tracker error, or the relation read back.

#### 3. Provide Verified Relation

Provide [Development Relation](#development-relation) verified from both ends, or the discrepancy or [Failure](#failure) it names. A failed write is a blocker carrying its operation and error, never an unavailable field.

### Fetch Pull Request Issue Links

The complete issue-link snapshot for a supplied set of pull requests.

#### 1. Capture Complete Issue Links

[Capture Pull Request Links](#capture-pull-request-links) with the supplied [Pull Request Records](#pull-request-records), saving at [Link-Snapshot Path](#link-snapshot-path), such as `links.json`.

#### 2. Require Complete Relation Evidence

If it names an unreadable relation, stop and provide each one named as a blocker. Incomplete evidence is never a partial snapshot.

#### 3. Refresh Changed Link Snapshot

After a link changes, [Capture Pull Request Links](#capture-pull-request-links) again with the refreshed [pull request records](#pull-request-records), the same [authenticated access](#authenticated-access) and destination.

#### 4. Provide Complete Snapshot

Provide [Issue-Link Snapshot](#issue-link-snapshot) for the scripts’ `--links` input, or [Failure](#failure) with each unreadable relation.

### Link Pull Request to Issue

The verified delivery-issue relation for a pull request.

#### 1. Add Development Relation

[Access Development Links](#access-development-links) to add the selected issue to the pull request.

#### 2. Require Verified Edit

Stop on a blocker or an unverified edit.

#### 3. Refresh Issue-Link Snapshot

[Fetch Pull Request Issue Links](#fetch-pull-request-issue-links) with [Pull Request Records](#pull-request-records) and [Link-Snapshot Path](#link-snapshot-path) after the edit.

#### 4. Provide Relation Evidence

Provide verified [Development Relation](#development-relation) and refreshed [Issue-Link Snapshot](#issue-link-snapshot), or [Failure](#failure) for an unverified edit or read.

### Fetch All Delivery Pull Requests

The pull request collection covering every supplied board repository and every pull request the supplied issues link.

#### 1. Create Fresh Pull Collection

Fetch Repository Delivery Pull Requests for the first entry in [Repository List](#repository-list), saving at [Collection Path](#collection-path), such as `prs.json`. This replaces the destination with a fresh collection.

Start a collection with all pull requests from one repository whose title opens with a bracketed tag, as an initiative's id and a hot-fix's [prefix](hotfix-body.md#titles) do, and provide [Pull Request Records](#pull-request-records) to the requester, or [Failure](#failure) if the operation fails.

Use [Collection Path](#collection-path) for the saved collection.

Command values follow [owner](#repository).

`gh api --paginate "repos/[<owner>](#repository)/[<repo>](#repository)/pulls?state=all&per_page=100" --jq '.[] | select(.title | startswith("["))' > '[<pull-request-records-file>](#pull-request-records)'`

#### 2. Stop on Initial Failure

Stop on failure.

#### 3. Append Remaining Repositories

Append Repository Delivery Pull Requests for each further repository, passing the same destination.

Append all pull requests from one further repository whose title opens with a bracketed tag, as an initiative's id and a hot-fix's [prefix](hotfix-body.md#titles) do, and provide [Pull Request Records](#pull-request-records) to the requester, or [Failure](#failure) if the operation fails.

Use [Collection Path](#collection-path) for the saved collection.

Command values follow [owner](#repository).

`gh api --paginate "repos/[<owner>](#repository)/[<repo>](#repository)/pulls?state=all&per_page=100" --jq '.[] | select(.title | startswith("["))' >> '[<pull-request-records-file>](#pull-request-records)'`

#### 4. Fetch Plan-Linked Pull Requests

[Fetch Linked Pull Requests](#fetch-linked-pull-requests) with that destination and every issue the caller supplied, as [Issue Records](#issue-records).

#### 5. Report Incomplete Fetch

If any fetch failed, provide incomplete evidence.

#### 6. Provide Complete Pull Collection

Provide the complete [Pull Request Records](#pull-request-records) only after every fetch succeeds, or [Failure](#failure) with incomplete evidence.

### Read Initiative Pull Requests

The current delivery pull requests for one initiative: each one whose title names it, and each one its plan links, whatever its title.

#### 1. Fetch Initiative-Prefixed Pull Requests

- [Fetch Initiative Pull Requests](#fetch-initiative-pull-requests) for the selected initiative in each of the [Selected Repositories](delivery-evidence.md#selected-repositories).
- Stop on failure: the file a failed fetch leaves reads as an initiative with no pull request.

#### 2. Fetch All Plan-Linked Pull Requests

- [Fetch Linked Pull Requests](#fetch-linked-pull-requests) with that collection and [Issue Records](#issue-records).
- Stop on failure.

#### 3. Provide Initiative Pull Collection

Provide [Pull Request Records](#pull-request-records), or [Failure](#failure) naming each failed fetch and each unreadable relation or pull request.

### Fetch Initiative Pull Requests

Save the task and epic pull requests that name one initiative's epics and provide [Pull Request Records](#pull-request-records) to the requester, or [Failure](#failure) if the operation fails.

Use [Collection Path](#collection-path) for the saved collection.

Command values follow [owner](#repository), [initiative prefix](#initiative-prefix).

`gh api --paginate "repos/[<owner>](#repository)/[<repo>](#repository)/pulls?state=all&per_page=100" --jq '.[] | select(.title | startswith("[<initiative-prefix>](#initiative-prefix)"))' > '[<pull-request-records-file>](#pull-request-records)'`

### Read Pull Request State

One current pull request and its requested supporting records.

#### 1. Save Complete Pull Response

Save Pull Request Snapshot with [Identity](#identity), saving JSON at [Output Files](#output-files).

Replace the destination file with one complete pull request response and provide [Pull Request Record](#pull-request-record) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [owner](#repository).

`gh api repos/[<owner>](#repository)/[<repo>](#repository)/pulls/[<pull-request-number>](#identity) > '[<pull-request-json-file>](#output-files)'`

#### 2. Fetch Requested Supporting Records

Fetch Pull Request Files or Fetch Pull Request Reviews when [Record Selection](#record-selection) requests those records.

**Fetch Pull Request Files.**  Save the paths a pull request changes and provide [Changed Paths](#changed-paths) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [owner](#repository), [pull request number](#identity), [changed paths file](#output-files).

`gh api --paginate repos/[<owner>](#repository)/[<repo>](#repository)/pulls/[<pull-request-number>](#identity)/files --jq '.[].filename' > '[<changed-paths-file>](#output-files)'`

**Fetch Pull Request Reviews.**  Save every review on one pull request and provide [Reviews](#reviews) to the requester, or [Failure](#failure) if the operation fails.

`gh api --paginate 'repos/[<owner>](#repository)/[<repo>](#repository)/pulls/[<pull-request-number>](#identity)/reviews?per_page=100' > '[<reviews-file>](#output-files)'`

#### 3. Provide Requested Pull Records

Provide [Pull Request Record](#pull-request-record), [Changed Paths](#changed-paths) and [Reviews](#reviews) as selected, or [Failure](#failure) for missing evidence.

### Publish Pull Request

One pull request created or updated from supplied content and metadata.

#### 1. Validate Supplied Body

- For a creation or a body change, [Validate Pull Request Body](pull-request-body.md#validate-pull-request-body) to the [Body File](#body-file), as a review body when the [Kind](#kind) is an epic or initiative review.
- On a finding, provide [Failure](#failure) with its [Body Findings](pull-request-body.md#body-findings), publishing nothing.

#### 2. Create Delivery Pull Request

- For creation, Open Task Pull Request or Open Review Pull Request as the selected kind requires.

**Open Task Pull Request.**  Create a draft pull request from a unit's branch to its base and provide [Identity](#identity) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [owner](#repository), [task branch](#head-branch), [base](#base-branch).

`gh api --method POST repos/[<owner>](#repository)/[<repo>](#repository)/pulls -f title='[<title>](#title)' -f head='[<task-branch>](#head-branch)' -f base='[<base>](#base-branch)' -F draft=true -F 'body=@[<body-file>](#body-file)' --jq .html_url`

- Supply the [title](#title), the task branch as head, the base [Task Branches](delivery-branches.md#task-branches) names as base, and the [complete body file](#body-file).

**Open Review Pull Request.**  Create the draft pull request from an epic base to its [merge target](delivery-branches.md#merge-target) or from an [initiative branch](delivery-branches.md#initiative-branches) to its long-lived branch, and provide [Identity](#identity) to the requester, or [Failure](#failure) if the operation fails.

`gh api --method POST repos/[<owner>](#repository)/[<repo>](#repository)/pulls -f title='[<title>](#title)' -f head='[<review-head>](#head-branch)' -f base='[<review-base>](#base-branch)' -F draft=true -F 'body=@[<body-file>](#body-file)' --jq .html_url`

- Supply the review's prefix and name as [title](#title), its review branch as head, its merge target as base, and the populated review [body file](#body-file).
- `draft` is true, including when the work is already complete.

- For a task, epic or initiative review pull request with a delivery issue, [Link Pull Request to Issue](#link-pull-request-to-issue), meeting [Issue Links](#issue-links).

- A pull request outside epic delivery targets a long-lived branch. An open stacked pull request targets its long-lived branch once its base merges.

#### 3. Update Selected Pull Fields

For an existing [Identity](#identity), Patch Pull Request Body, Retitle Pull Request or Retarget Pull Request for the selected changes, preserving other fields.

**Patch Pull Request Body.**  Replace a pull request's body and provide [Identity](#identity) to the requester, or [Failure](#failure) if the operation fails.

The file is the whole body. The issue a pull request delivers is linked on the pull request itself, so this call leaves that link standing.

Command values follow [owner](#repository), [body file](#body-file).

`gh api --method PATCH repos/[<owner>](#repository)/[<repo>](#repository)/pulls/[<pull-request-number>](#identity) -F 'body=@[<body-file>](#body-file)' --jq .html_url`

**Retitle Pull Request.**  Replace a pull request's title and provide [Title](#title) to the requester, or [Failure](#failure) if the operation fails.

`gh api --method PATCH repos/[<owner>](#repository)/[<repo>](#repository)/pulls/[<pull-request-number>](#identity) -f title='[<title>](#title)' --jq .title`

**Retarget Pull Request.**  Point a pull request at another base branch, such as its epic's base branch, and provide [Base Branch](#base-branch) to the requester, or [Failure](#failure) if the operation fails.

`gh api --method PATCH repos/[<owner>](#repository)/[<repo>](#repository)/pulls/[<pull-request-number>](#identity) -f base='[<target-branch>](#base-branch)' --jq .base.ref`

#### 4. Read Saved Pull State

[Read Pull Request State](#read-pull-request-state) again.

#### 5. Provide Saved Pull Record

Provide the saved [Pull Request Record](#pull-request-record) or [Failure](#failure) with the discrepancy.

### Fetch Merge Readiness

The current pull request's readiness against its target requirements and head checks.

#### 1. Read Current Pull Head

- [Read Pull Request State](#read-pull-request-state) with the [pull request identity](#identity) and destination `epic-pr.json`.
- Retain the literal head SHA and target branch for the evidence calls.

#### 2. Read Current Target Requirements

- For the repository, use [Base Branch](#base-branch) as the [target branch](delivery-branches.md#target-branch), saving protection/rules evidence at [Output Files](#output-files).

- [Fetch Branch Protection](delivery-branches.md#fetch-branch-protection) for [Target Branch](delivery-branches.md#target-branch) in [Repository](delivery-branches.md#repository), using [Output Files](delivery-branches.md#output-files) for the evidence destinations.

- [Fetch Active Branch Rules](delivery-branches.md#fetch-active-branch-rules) for the same target.

- Retain [Target Requirements](delivery-branches.md#target-requirements) with both records, or [Failure](delivery-branches.md#failure) when a requirement is unreadable. A protection 404 does not establish the absence of active rules.
- Carry any unresolved requirement into the readiness result.

#### 3. Read Literal Head Evidence

- Read the head evidence.
- Use the exact head SHA and check/status output paths.

- Fetch Head Check Runs for the verified head.

**Fetch Head Check Runs.**  Save every check run for one exact commit and provide [Head Checks](#head-checks) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [owner](#repository), [head sha](#verified-head), [check runs file](#output-files).

`gh api --paginate 'repos/[<owner>](#repository)/[<repo>](#repository)/commits/[<head-sha>](#verified-head)/check-runs?per_page=100' > '[<check-runs-file>](#output-files)'`

- Fetch Head Status for the same SHA.

**Fetch Head Status.**  Save commit status evidence for one exact commit and provide [Head Status](#head-status) to the requester, or [Failure](#failure) if the operation fails.

`gh api --paginate 'repos/[<owner>](#repository)/[<repo>](#repository)/commits/[<head-sha>](#verified-head)/status?per_page=100' > '[<commit-status-file>](#output-files)'`

- Retain [Head Checks](#head-checks) and [Head Status](#head-status), retaining missing or pending evidence as unresolved [Failure](#failure).
- [Read Pull Request State](#read-pull-request-state) for reviews with the pull request identity and reviews output path.
- Compare the check-run and status evidence with the target requirements and current reviews. A missing or pending check, blocked merge state or unmet required review leaves readiness unresolved.

#### 4. Confirm Stable Pull Head

- [Read Pull Request State](#read-pull-request-state) again with the same identity and destination.
- Compare its head with the retained SHA; a changed head requires fresh evidence.
- Provide [Verified Head](#verified-head), [Target Requirements](#target-requirements) and [Readiness Evidence](#readiness-evidence), retaining unresolved conditions as [Failure](#failure).

### Hold Review

An open pull request held in draft while its review or handoff evidence is unresolved.

#### 1. Mark Open Review Draft

[Read Pull Request State](#read-pull-request-state) for full metadata. For an open ready [pull request](#identity), [Mark Review Draft](#mark-review-draft).

#### 2. Confirm Review Draft State

[Read Pull Request State](#read-pull-request-state) again with the same identity and provide [Review State](#review-state) with the confirmed draft state, or [Failure](#failure) with the discrepancy.

### Find Review Pull Request

Find the open pull request whose head is the supplied epic base or initiative branch and provide [Review Number](#review-number) to the requester, or [Failure](#failure) if the operation fails. If none exists, provide no result.

Command values follow [owner](#repository), [review head](#head-branch).

`gh api "repos/[<owner>](#repository)/[<repo>](#repository)/pulls?state=open&head=[<owner>](#repository):[<review-head>](#head-branch)" --jq '.[0].number'`

### Capture Pull Request Links

Write the complete issue-link snapshot for a pull request collection from the pull-request end of the Development relation and provide [Issue-Link Snapshot](#issue-link-snapshot) to the requester, or [Failure](#failure) if the operation fails.

**REST gap:** REST exposes no read of a pull request's closing issue references.

Command values follow [workspace](#workspace), [issue link snapshot file](#link-snapshot-path).

`cd "[<workspace>](#workspace)" && python3 skills/work-planner/scripts/links-by-pull-request.py --prs '[<pull-request-records-file>](#pull-request-records)' --out '[<issue-link-snapshot-file>](#link-snapshot-path)'`

- Require [Authenticated Access](#authenticated-access) before executing the command.

- The snapshot should meet [Issue-Link Snapshot](#issue-link-snapshot).
- Each batch of [pull requests](#pull-request-records) costs one `gh api graphql` call from a generated query file, so the command runs outside `sbx`, where `gh` reaches the tracker.
- A relation is unreadable when any page of it does not arrive whole: the tracker returns no node for its subject, names the subject in an error, or reports a further page it does not supply.
- A collection holding no pull request gives an empty snapshot, `[]`. A missing or unreadable collection exits 1 and writes nothing.
- Exit 0 means the snapshot is complete. Exit 1 names each unreadable relation with the tracker's reason and writes no snapshot; the caller treats it as a blocker.
- A call the tracker refuses outright, such as a rejected credential, exits 1 with `GraphQL read failed:` and what `gh` reported, and writes nothing.

### Fetch Linked Pull Requests

Append each pull request linked by the plan but missing from the collection, regardless of its title, and provide [Pull Request Records](#pull-request-records) to the requester, or [Failure](#failure) if the operation fails.

**REST gap:** REST exposes no read of the pull requests an issue's Development field holds.

Command values follow [workspace](#workspace), [issue file](#issue-records).

`cd "[<workspace>](#workspace)" && python3 skills/work-planner/scripts/linked-pull-requests.py --prs '[<pull-request-records-file>](#pull-request-records)' --issues '[<issue-file>](#issue-records)' ...`

- Use [Collection Path](#collection-path) for the saved collection.

- A pull request is linked when a Work Breakdown row's id cell links it or an issue's Development field names it, open, closed or merged, in whichever repository it lives.
- A pull request no row or Development link names is found by its title alone, through the title-matched fetch this command follows.
- The command reads the Development field by `gh api graphql` and each missing pull request by REST, so it runs outside `sbx`, where `gh` reaches the tracker.
- Exit 0 means every linked pull request is in the collection. Exit 1 names each unreadable relation or pull request and appends nothing; the caller treats it as a blocker.

### Mark Review Ready

Mark a draft pull request ready for review and provide [Review State](#review-state) to the requester, or [Failure](#failure) if the operation fails.

**REST gap:** REST has no endpoint that marks a draft ready for review.

`gh api graphql -F query=@'[<query-file>](#query-file)' --jq .data.markPullRequestReadyForReview.pullRequest.isDraft`

- Build the selected GraphQL mutation from [Node Metadata](#node-metadata) before running it.

- The [query file](#query-file) holds the mutation with the node id inlined, since a GraphQL variable is a literal `$`:

  ```graphql
  mutation { markPullRequestReadyForReview(input: {pullRequestId: "<pull-request-node-id>"}) { pullRequest { isDraft } } }
  ```

### Mark Review Draft

Mark an open pull request with blocked readiness evidence as draft and provide [Review State](#review-state) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [pull request number](#identity), [owner](#repository).

`gh pr ready [<pull-request-number>](#identity) --undo --repo [<owner>](#repository)/[<repository>](#repository)`

## Fields

### State

A pull request is open, draft, ready for review, merged or closed without merge. A draft is never merged. A task's pull request is draft from its opening until current [agent review evidence](agent-review.md#review-record) on it passes. A merged result identifies the verified head, target and merge commit. An epic review is draft from the first task merge until every task is delivered, every epic criterion is verified and ticked, current [agent review evidence](agent-review.md#review-record) on it passes, none of its [Awaited Reviews](#awaited-reviews) is open, and its base holds its current [merge target](delivery-branches.md#merge-target). An [initiative review](#initiative-review) is draft from its opening until current agent review evidence on it passes. An epic or initiative review, or a hot-fix's [delivering pull request](hotfix.md#delivering-pull-request), is marked ready for review only while its issue stands In Review, which [Item Status](board-status.md#item-status) grants only with every criterion ticked; the issue is recorded In Review first and the pull request leaves draft after. An epic In Review whose review has [Awaited Reviews](#awaited-reviews) keeps it draft.

### Awaited Reviews

The open epic review pull requests an epic review merges after: those of each unmerged epic this one is built on, directly or through another, as [Epic Start](epic.md#epic-start) or [Task Start](epic.md#task-start) admitted it. They count in any repository and for any long-lived branch, whether or not this epic's base [carries](delivery-branches.md#carried-bases) theirs. `board.Board.awaited_reviews` implements it.

### Scope

The task-id set delivered by the pull request. A task pull request delivers one task, or a set of tasks that name each other in Joins.

### Issue Links

The set of Development relations between issue and pull-request identities.

- GitHub shows the link in the pull request's Development field and in the issue's Linked pull requests field, which the project board reads.
- A task pull request links the task's issue, an epic review pull request its epic's issue, and an [initiative review](#initiative-review) its initiative's issue.
- The link is addressed by issue, so a pull request whose work carries no issue links nothing. A task pull request delivering rows that have no issue of their own is the whole of what stays unlinked.
- The link is stored on the pull request. It holds on any base branch and on a pull request that has merged, and a later body edit leaves it standing.
- A linked issue remains open until its criteria and delivery requirements hold and every Development-linked pull request is merged.
- The field is the whole of the relation: neither body links the other. The pull request's References carry its sources, and the issue it delivers is not among them.
- A pull request with a delivery issue but no Development link is uncited.

### Identity

The pull request’s repository-qualified identity, or its repository and local number. A new pull request has no saved identity until creation succeeds. eg `m2ux/workflow-server#950`, `950`

### Kind

The selected task, epic or [initiative review](#initiative-review) delivery kind.

### Verified Head

The literal head commit SHA verified by current checks and target requirements.

### Target Requirements

The supplied current protection and active rules of the target branch.

### Readiness Evidence

Current [passed test plan](test-plan.md#passed-plan) and head evidence, reviews and target requirements; unresolved conditions remain explicit.

### Repository Prerequisite

The caller’s repository auto-close setting confirmed disabled, meeting [Auto-Close Setting](issue.md#auto-close-setting).

### Merge Authorization

The confirmed authorization for the agent to merge.

### Merge Result

The operation's result has `outcome`, pull request identity, exact verified `head`, `target` and evidence. Its outcomes are `confirmed-merge` (the readback-confirmed merge commit), `human-handoff` (an epic or initiative review, or the default-branch or required-person merge boundary), `harness-denial` (the observed permission refusal with no GitHub response), and `github-refusal` (GitHub's refusal response). Only `confirmed-merge` carries a confirmed merge commit; every other outcome leaves the pull request open. An unreadable response or disagreeing readback is [Failure](#failure), with no confirmed merge. eg `{"outcome":"confirmed-merge","pull_request":"m2ux/workflow-server#950","head":"0123456789abcdef0123456789abcdef01234567","target":"i07/e00/main","merge_commit":"89abcdef0123456789abcdef0123456789abcdef01","evidence":"merge response and matching readback"}`

### Merge Response

The merge endpoint's JSON object `{merged, message, sha}`: `merged` is a boolean, `message` is GitHub's response text and `sha` is the resulting merge commit on success. A refused request retains its HTTP status and response; a harness denial has no response. eg `{"merged":true,"message":"Pull Request successfully merged","sha":"89abcdef0123456789abcdef0123456789abcdef01"}`

### Merge State

The readback JSON object `{merged, merge_commit_sha, head, base}`: `merged` is a boolean, the merge commit is nullable, `head` is the literal commit SHA and `base` is the target branch. An absent or unreadable response supplies no confirmed state. eg `{"merged":true,"merge_commit_sha":"89abcdef0123456789abcdef0123456789abcdef01","head":"0123456789abcdef0123456789abcdef01234567","base":"i07/e00/main"}`

### Link Request

The requested read, addition or removal of a Development relation.

### Issue Identity

The delivery issue’s repository-qualified identity; absent where the work carries no issue of its own. eg `m2ux/workflow-server#637`

### Removal Decision

The user decision authorizing removal of the supplied abandoned or incorrect Development link.

### Pull Request Records

Complete pull request REST responses stored as JSON lines, from one or more repositories. Each record includes its repository identity and `html_url`. eg `prs.json`

### Issue-Link Snapshot

The complete saved Development snapshot, with one entry per pull request: every linked issue’s repository and number, or an empty array, and the pull request's last commit with the state its checks roll up to, null where it has none. eg `[{"repo": "owner/repo", "number": 950, "closingIssuesReferences": [{"repo": "owner/repo", "number": 637}], "checks": {"head": "<sha>", "state": "SUCCESS"}}]`

### Link-Snapshot Path

The supplied destination for a complete Development snapshot. The snapshot is absent before a successful capture writes it. eg `links.json`

### Development Relation

The issue and pull request identities verified from both ends, or an explicit unreadable or failed relation. eg `issue m2ux/workflow-server#637: m2ux/workflow-server#950`, `pull request m2ux/workflow-server#950: m2ux/workflow-server#637`, `verified: add m2ux/workflow-server#950 -> m2ux/workflow-server#637`, `restored: m2ux/workflow-server#637 on board m2ux/5 stands at In Review`

### Repository List

The ordered repositories included in a board delivery fetch.

### Issue Records

The fetched plan issues supplied as issue files, or board items containing their complete issues. eg `issue-936.json issue-943.json issue-637.json`

### Collection Path

The JSON-lines pull request collection destination. It is absent before a fresh fetch creates it; an append receives the existing collection.

### Initiative Prefix

The opening bracket and initiative id matched against task and epic titles. eg `[I07`

### Output Files

The caller-supplied destinations for complete metadata, changed-paths, reviews, protection, rules, check and status snapshots, selected by the operation. eg `pull-request-json-file: epic-pr.json`, `reviews-file: reviews.json`, `changed-paths-file: changed-files.txt`, `check-runs-file: checks.json`, `commit-status-file: status.json`

### Record Selection

The requested supporting records: full metadata, changed paths or reviews.

### Pull Request Record

One complete pull request REST JSON response, including `html_url`, `node_id`, draft state, literal head and base.

### Changed Paths

The saved path list for the requested pull request.

### Reviews

Every page of reviews for the selected pull request.

### Body File

The complete populated body text supplied through a file. eg `body.md`

### Title

The complete selected pull request title. eg `[I07:E00] Purpose`, `[F00] Reject Bad Keys`

### Head Branch

The task branch, epic-base or initiative-branch head selected for creation. eg `task-branch: i07/e00/w01-purpose`, `hot-fix-branch: f00-key-validation`, `review-head: i07/e00/main`, `review-head: i07/main`

### Base Branch

The task base, review pull request's target or replacement base selected by the operation. eg `target-branch: i07/e00/main`, `base: i07/e00/main`, `review-base: main`, `review-base: i07/main`

### Selected Changes

The supplied body, title, head or base fields for creation or update; an existing pull request retains fields the caller does not select.

### Review Number

The open review pull request number for an epic-base or initiative-branch head, or an absent-review finding.

### Head Checks

Every check-run page for the exact verified head SHA.

### Head Status

Every status page for the exact verified head SHA.

### Published Reviews

The published agent review records of the pull request, as [Published Reviews](agent-review.md#published-reviews) lists them.

### Epic Readiness

Confirmed readiness showing every task delivered, every criterion verified and ticked, and no unresolved question or delivery discrepancy.

### Review State

The freshly confirmed draft or ready state, or the discrepancy that leaves it unconfirmed.

### Node Metadata

The pull request’s REST `node_id`, used by the ready-for-review mutation.

### Query File

The working file holding the complete GraphQL mutation with its node id inlined.

### Workspace

The checkout holding the installed skill, its scripts and tests.

### Repository

The owner and repository addressed by the operation, written as `owner/repo`.

### Authenticated Access

Authenticated tracker access for the selected repositories.

### Failure

The operation and error, discrepancy or missing evidence that prevents a verified result. eg `failed: remove m2ux/workflow-server#950 -> m2ux/workflow-server#637: removeCloseIssueReferences: Resource not accessible by integration`

## Guidance

### Merge Permission

Delivery requires the user's authorization for the selected target and the harness capability to execute its mutation. A task merges into its [epic base](delivery-branches.md#epic-bases), and a [hot-fix](hotfix.md#delivery-unit) into its declared long-lived target, within the authorization and harness permission granted for that target. A target that requires an approving review is merged by its reviewer. An epic or initiative review pull request is the user's to merge, as [Read Target Review Requirements](#1-read-target-review-requirements) states.

### Initiative Review

The pull request that carries an initiative's whole work from one of its [initiative branches](delivery-branches.md#initiative-branches) into that branch's long-lived branch.

- Titled with the initiative's prefix and name, `[I07] Name`, its head the initiative branch and its base the long-lived branch.
- It opens on the [Unmerged](initiative.md#delivery-findings) finding, and links the initiative's issue, as [Issue Links](#issue-links) states. Its draft and ready states are [State](#state).
- Its body is the [Review Body](pull-request-body.md#review-body), its References citing each epic review pull request merged into the initiative branch.
- Each repository holding the initiative branch, as [Initiative Branches](delivery-branches.md#initiative-branches) states, has its own.
- It is the user's to review and merge, as [Merge Permission](#merge-permission) states. Its merge is one condition of the initiative's completion, which [Delivery State](initiative.md#delivery-state) states.
