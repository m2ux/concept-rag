# Agent Review

Published evidence of each review pass an agent made of one pull request, with its acceptance evidence.

## Operations

### Validate Agent Review

Read whether a freshly fetched pull request's head has passed its review from its published records, and provide [Review Eligibility](#review-eligibility) to the requester.

Command values follow [workspace](#workspace), [pull request json file](#pull-request-record), [review records file](#published-reviews), [checkout](#reviewed-checkout).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/agent_review.py --pr '[<pull-request-json-file>](#pull-request-record)' --agent-reviews '[<review-records-file>](#published-reviews)'`

- Add `--project '[<checkout>](#reviewed-checkout)'` where there is one, which shows a head that has only taken its base in, as [Currency](#currency) states. Without it such a head reads as stale.
- For an epic review with [Awaited Reviews](pull-request.md#awaited-reviews), add `--prerequisites` with the freshly fetched pull request JSON of each. The [Carried Bases](delivery-branches.md#carried-bases) among them are the ones the record names.
- Exit 0 means the head has passed. Exit 1 prints why it has not, with the review passes used, or that the pull request is held, with its open findings.
- Refresh both pull request tips immediately before each merge, ready, board and user-handoff action.

## Fields

### Review Record

One review pass. Each contains `pull_request` (the full GitHub URL), `head` and `base` (the full commit SHAs read), `base_ref` (the base branch's name), `url` (the published HTTPS record URL), `reviewer`, `authors`, `reviewed_at`, `scope`, `criteria`, `validation` and `findings`. The pull request body links the published record, which lives on the engineering branch, so publishing it leaves the head as it was read.

- `reviewer` names the agent that read, and `authors` lists each session or agent that wrote what it read. A record whose reviewer is one of its authors is refused, and one naming no author is no pass.
- `scope` describes what was read, with the inspected callers and each excluded observation with its scope evidence and arising issue link. `criteria` and `validation` describe the evidence inspected and its results.
- `findings` lists what the pass found, each with a `description` and `severity` (`blocking` or `nonblocking`), and is empty where it found nothing. The next record, and no edit of this one, shows a finding fixed.
- `settled`, on a record that finds nothing at the head where the one before it found something, states for each of those findings what shows it to be wrong or put it right outside the branch. Without it the findings stand.
- `prerequisites`, on an epic review, maps each of its [Carried Bases](delivery-branches.md#carried-bases) to the full head SHA its base holds, eg `{"i07/e00/main": "<sha>"}`.

The last record is authoritative.

### Currency

Whether the last [Review Record](#review-record) still describes the pull request, by what its review compares:

- **A task's or a hot-fix's pull request.**
  It is read for its change alone, so its record is current while it names the base branch and the head, or a head the current one descends from by nothing but merges of that base, each the one git makes without a conflict. The base moving on leaves it current, and a resolved conflict or a retarget does not.
- **Any other.**
  It is read as an integration into its target, so its record is current while it names the head and base SHAs and, for an epic review, exactly its carried bases with their heads.

### Open Finding

A finding of the last [Review Record](#review-record), whichever head that record names. A push therefore leaves it open until a later pass finds nothing. A pull request with no record has none, and a last record that cannot be read counts as one. `review_records.open_finding` implements it.

### Review Inputs

The fresh pull request metadata, delivered criteria and validation evidence supplied for review, with the [reviewed checkout](#reviewed-checkout), where the change is read and its findings are fixed, and the planning-record folder that takes the review record.

### Pull Request Record

One freshly fetched complete REST pull request JSON record, at its supplied local file path.

### Reviewed Checkout

The absolute path of the reviewed branch's own worktree, such as a unit checkout, holding the pull request's head and its fetched base branch. eg `.worktrees/i07/e00/w01-queue-plan`

### Published Reviews

The JSON list of published review records fetched from the linked planning record, at its supplied local path. Each pull request's records keep their published order, oldest first, whatever order its body links them in. A linked record that cannot be read stands as its pull request alone, `{"pull_request": "<url>"}`.

### Review Eligibility

The validation result, checked head and target SHAs, any missing, stale or unresolved evidence, and the review passes used or the hold with its open findings.

### Workspace

The absolute supplied checkout path holding the installed Work Planner scripts and sandbox helper.

## Guidance

### Review Scope

Findings cover defects introduced by the change, change-related defects and risks that compromise affected callers. A pre-existing defect remains in scope when the change exposes it or depends on its faulty behavior.

A finding is a defect that breaks a realistic run of the requested behavior or of an existing flow. The record's `scope` names each speculative edge case the review rejected, so the requester can report it.

An unrelated pre-existing observation is outside findings only when evidence establishes its earlier existence and independence from changed behavior and affected callers. That evidence identifies the observed problem, source revisions and relevant call-path comparison; it accompanies a linked arising issue in the record's `scope`, outside findings.
