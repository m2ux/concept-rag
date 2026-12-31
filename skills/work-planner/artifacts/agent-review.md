# Agent Review

Published evidence of each review pass an agent made of one pull request, with its acceptance evidence.

## Operations

### Fetch Published Reviews

The reviews of the supplied open pull requests, saved as the one file a script reads them from.

#### 1. Fetch the Branches

[Fetch Remote Branch](delivery-branches.md#fetch-remote-branch) in the project checkout with the head and the base branch of each supplied pull request of its repository.

#### 2. Save the Records

Fetch every review record the bodies of their fresh pull request records link, and provide [Published Reviews](#published-reviews).

### Validate Agent Review

Read whether one pull request has passed its review and provide [Review Eligibility](#review-eligibility) to the requester.

Command values follow [workspace](#workspace), [pull request json file](#pull-request-record), [published reviews file](#published-reviews).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/agent_review.py --pr '[<pull-request-json-file>](#pull-request-record)' --agent-reviews '[<published-reviews-file>](#published-reviews)'`

- First [Read Pull Request State](pull-request.md#read-pull-request-state) for the pull request and [Fetch Published Reviews](#fetch-published-reviews) for it in the project checkout.
- For an epic review with [Awaited Reviews](pull-request.md#awaited-reviews), add `--prerequisites` with the freshly fetched pull request JSON of each. The [Carried Bases](delivery-branches.md#carried-bases) among them are the ones the record names.
- Exit 0 means the pull request has passed. Exit 1 prints why it has not.
- The answer holds for the head and target it read, so ask it immediately before the merge, ready, board or user-handoff action it admits.

## Fields

### Review Record

One review pass. Each contains `pull_request` (the full GitHub URL), `head` and `base` (the full commit SHAs read), `base_ref` (the base branch's name), `url` (the published HTTPS record URL), `reviewer`, `authors`, `reviewed_at`, `scope`, `criteria`, `validation` and `findings`. The pull request body links the published record, which lives on the engineering branch, so publishing it leaves the head as it was read.

- `reviewer` names the agent that read, and `authors` lists each session or agent that wrote what it read. A record whose reviewer is one of its authors is refused, and one naming no author is no pass.
- `scope` describes what was read, with the inspected callers, what the reviewer returned on each finding of the pass before, and each excluded observation with its scope evidence and arising issue link. `criteria` and `validation` describe the evidence inspected and its results.
- `reviewed_at` is when the pass was made, in ISO 8601, eg `2026-12-31T09:00:00Z`.
- `findings` lists what the pass found, each with a `description` and `severity` (`blocking` or `nonblocking`), and is empty where it found nothing. The next record, and no edit of this one, shows a finding fixed.
- `prerequisites`, on an epic review, maps each of its [Carried Bases](delivery-branches.md#carried-bases) to the full head SHA its base holds, eg `{"i07/e00/main": "<sha>"}`.

The last record is authoritative. One made before an earlier one is out of order, so the pull request has not passed until the order is put right.

### Currency

Whether the last [Review Record](#review-record) still describes the pull request, by what its review compares:

- **One whose head gathers others' work, an [epic base](delivery-branches.md#epic-bases) or an [initiative branch](delivery-branches.md#initiative-branches).**
  It is read as an integration into its target, so its record is current while it names the head and base SHAs and, for an epic review, exactly its carried bases with their heads.
- **Any other.**
  It is read for its change alone, so its record is current while it names the base branch and the head, or a head the current one descends from by nothing but merges of that base, each the one git makes without a conflict. The base moving on leaves it current, and a resolved conflict or a retarget does not.

### Open Finding

A finding of the last [Review Record](#review-record), whichever head that record names. A push therefore leaves it open until a later pass finds nothing. A pull request with no record has none, and a last record that cannot be read or is out of order counts as one.

### Review Inputs

What the caller of a review supplies: the pull request, the delivered criteria with their validation evidence, and the [reviewed checkout](#reviewed-checkout), where the change is read and its findings are fixed.

The review record goes in the unit's record folder. For an epic or initiative review it goes in the [planning folder](planning-record.md#planning-folder) of the review pull request's own record, whose reference is its number: the one holding its architecture overview where one is published, and otherwise the folder its first record creates.

### Pull Request Record

One freshly fetched complete REST pull request JSON record, at its supplied local file path.

### Reviewed Checkout

The absolute path of the reviewed branch's own worktree, such as a unit checkout. eg `.worktrees/i07/e00/w01-queue-plan`

### Published Reviews

The one JSON file the reviews of the pull requests a requester reads are saved in, at its supplied local path. eg `reviews.json`

- `project` is the absolute path of the project checkout holding each pull request's fetched head and base branches.
- `records` is the list of their published [Review Records](#review-record). Each pull request's records keep their published order, oldest first, whatever order its body links them in, and each record of a linked file that holds several is an entry of its own. A linked record that cannot be read stands as its pull request alone, `{"pull_request": "<url>"}`.
- Every entry names its pull request by its full GitHub URL. A file with any other entry is refused, and no pull request in it has passed.

### Review Eligibility

Whether a pull request has passed its review: the last [Review Record](#review-record) is [current](#currency), complete and linked from the body, it found nothing, and the pull request is not held. With it stand the head and target SHAs it was read at and, where it has not passed, the one line saying why, with the review passes used or the hold with its open findings. `review_cycle.py` implements it.

### Workspace

The absolute supplied checkout path holding the installed Work Planner scripts and sandbox helper.

## Guidance

### Review Scope

Findings cover defects introduced by the change, change-related defects and risks that compromise affected callers. A pre-existing defect remains in scope when the change exposes it or depends on its faulty behavior.

A finding is a defect that breaks a realistic run of the requested behavior or of an existing flow. The record's `scope` names each speculative edge case the review rejected, so the requester can report it.

An unrelated pre-existing observation is outside findings only when evidence establishes its earlier existence and independence from changed behavior and affected callers. That evidence identifies the observed problem, source revisions and relevant call-path comparison; it accompanies a linked arising issue in the record's `scope`, outside findings.
