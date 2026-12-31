# Review Finding

One evidenced problem and its proposed solution.

## Operations

### Gather Independent Findings

The findings of reviewers who read a plan's drafts without the planner's review.

#### 1. Prepare Review Brief

Compose the [Review Brief](#review-brief) for the supplied [Review Round](#review-round) from the supplied inputs.

#### 2. Dispatch Independent Reviewers

- Name each [Review Lens](#review-lens) the drafts call for.
- Dispatch one [Independent Reviewer](#independent-reviewer) for each lens, concurrently, with the Review Brief, that lens and these instructions:
  - Read the drafts against the source the brief names, and change nothing.
  - Return findings, most severe first, each meeting [Finding Content](#finding-content): the draft's claim and the source that contradicts it, each quoted by a file and line read.
  - For a further round, check how each settled finding was applied and report what remains.

#### 3. Provide Independent Findings

Provide the returned findings as a [Finding Set](#finding-set), empty where the reviewers returned none, or the [Review Blocker](#review-blocker). Each finding is unverified until it is reported.

### Report Review Finding

The verified findings presented for resolution.

#### 1. Populate Verified Findings

- For each item in [Finding Set](#finding-set):
  - Verify the problem against the source in [Finding Evidence](#finding-evidence).
  - If evidence is missing or contradictory, provide that finding for the caller to resolve.
  - Populate the finding with its source quotation.
  - It must meet [Finding Content](#finding-content) and [Decision State](#decision-state).
  - Retain [Finding Result](#finding-result) with the finding and any pending decision.

##### Verified Finding Set

- Resolve any evidence gap before reporting a finding.
- After all items are verified, group the findings by area.

#### 2. Resolve Pending Decisions

- Put each pending decision to the user, one question at a time.
- Wait for the answer.
- Record the confirmed answer on the finding, meeting [Decision State](#decision-state).
- A confirmed resolution is held to the row and criterion counts it stated. A draft exceeding them returns to the user before any save.
- Provide [Finding Result](#finding-result) with each confirmed resolution for application to its selected issue kind. A pending decision is provided without applying a change.

## Fields

### Finding Content

Each finding has an area, severity, one problem/solution pair and a source quotation with file and line. The source establishes the stated problem. Findings are grouped by area when presented together.

A solution that adds, splits or refines rows states the count of rows and criteria it produces, measured against the body it changes. It groups work by concern, one row across several files, and gives a file its own row only where files collide.

### Decision State

A finding identifies whether it needs a user decision and records any supplied answer. An unanswered decision remains pending.

### Finding Evidence

The supplied area, severity, problem, proposed solution, source text and file:line, decision requirement and any confirmed answer.

### Finding Set

The supplied findings with their area, severity, problem, proposed solution and source evidence.

### Finding Result

The verified findings and their confirmed resolutions or pending decisions, retaining evidence gaps.

### Independent Reviewer

Who reads work for findings: one sub-agent in a fresh context that wrote none of what it reads. Where the harness provides no sub-agent dispatch, nobody else reads in its place: provide that absent capability as a [Review Blocker](#review-blocker) and stop.

### Review Brief

What an independent reviewer is given for one [Review Round](#review-round).

- The confirmed goal clauses, the draft bodies with their work items and file inventories, and the plan's evidence.
- The source of each repository the drafts' work changes, at the revision that evidence names. Where the evidence names no revision, it is the source at each long-lived branch's head, and the brief names the revision read.
- A first round's brief holds nothing of the planner's own review. A goal trace or a finding the planning record holds is left out of the evidence it carries.
- A further round's brief adds the settled findings and their resolutions.

### Review Round

Whether a round is the first read of a plan's drafts or a further one. eg `first`, `further`

### Review Blocker

The capability a round could not use, provided in place of its findings. eg `no sub-agent dispatch`

### Review Lens

One part of a plan a reviewer is confined to, named from the drafts: a part of the system their work changes, or the plan's delivery structure. A plan too small to divide takes one lens.
