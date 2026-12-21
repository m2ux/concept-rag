# Review Finding

One evidenced problem and its proposed solution.

## Operations

### Gather Independent Findings

The findings of reviewers who read a plan's drafts without the planner's review.

#### 1. Prepare Review Brief

- Compose the [Review Brief](#review-brief) from the supplied confirmed goal clauses, draft bodies, work items, file inventories and evidence, and the project's source at the revision that evidence names.
- For a first round, leave the planner's goal trace and findings out of it.
- For a further round, add the findings already settled and their resolutions, so each reviewer checks how they were applied and reports what remains.

#### 2. Dispatch Independent Reviewers

- Name each [Review Lens](#review-lens) the drafts call for.
- Dispatch one sub-agent in a fresh context for each lens, concurrently, with the Review Brief and that lens.
- Each reviewer reads the drafts against that source and changes nothing.
- Each returns its findings, most severe first, meeting [Finding Content](#finding-content): the draft's claim and the source that contradicts it, each quoted by a file and line the reviewer read.

#### 3. Provide Independent Findings

Provide the returned findings as a [Finding Set](#finding-set). Each is unverified until it is reported.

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

### Review Brief

What an independent reviewer is given: the confirmed goal clauses, the draft bodies with their work items and file inventories, the plan's evidence, and the project's source at the revision that evidence names. A first round's brief holds nothing of the planner's own review. A further round's brief adds the settled findings and their resolutions.

### Review Lens

One part of a plan a reviewer is confined to, named from the drafts: a part of the system their work changes, or the plan's delivery structure. A plan too small to divide takes one lens.
