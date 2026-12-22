# Work Kind

Each kind of work, as its [Registration](#registration) lists it, and the operations several kinds supply: each step links each supplying kind's operation by name, then the general route for any other kind.

## Operations

### Populate Body

One issue body populated to its kind's template, providing the [Body](issue-body.md#body) at the output path.

#### 1. Select Population Route

- Use the [Operation Inputs](#operation-inputs): the body's scope, evidence and design, any current body and the output path, for the [Item Work Kind](#item-work-kind).
- For a proposal, [Populate Proposal Body](proposal-body.md#populate-proposal-body) with them.
- For an initiative, [Populate Initiative Issue Body](initiative-issue-body.md#populate-initiative-issue-body) with them.
- For an epic, [Populate Epic Issue Body](epic-issue-body.md#populate-epic-issue-body) with them.
- For a standalone issue, [Populate Standalone Body](standalone-body.md#populate-standalone-body) with them.
- For a hot-fix, [Populate Hot-fix Body](hotfix-body.md#populate-hot-fix-body) with them.
- For any other kind, populate the template its body artifact's Fields state from them, meeting [Body](issue-body.md#body), at the output path.
- Provide the populated body.

### Validate Body

One issue body checked against its kind's template and conditions, providing [Format Findings](issue-body.md#format-findings) and any corrected body.

#### 1. Select Validation Route

- Use the [Operation Inputs](#operation-inputs): the issue record, its fetched related context, the project checkouts whose declarations the kind's checks read and the output files, for the [Item Work Kind](#item-work-kind).
- For a proposal, [Validate Proposal Body](proposal-body.md#validate-proposal-body) with them.
- For an initiative, [Validate Initiative Body](initiative-issue-body.md#validate-initiative-body) with them.
- For an epic, [Validate Epic Body](epic-issue-body.md#validate-epic-body) with them.
- For any other kind, [Validate Issue Body](issue-body.md#validate-issue-body) with them and the [kind conditions](issue-body.md#kind-conditions) its body artifact's Fields state.
- Provide the findings and corrected body the applied operation provides.

### Tick Criteria

One body's verified criteria and completed rows ticked, providing the resulting body and each criterion refused as not ready to verify.

#### 1. Select Tick Route

- Use the [Operation Inputs](#operation-inputs): the issue record, its fetched delivery evidence, the verified criterion ids and the output path, for the [Item Work Kind](#item-work-kind).
- For an initiative, [Tick Initiative Criteria](initiative-issue-body.md#tick-initiative-criteria) with them and the initiative's [pull request records](initiative-issue-body.md#pull-request-records).
- For an epic, [Tick Epic Criteria](epic-issue-body.md#tick-epic-criteria) with them, the current [pull request records and issue-link snapshot](epic-issue-body.md#pull-request-evidence) and the epic's [initiative record](epic-issue-body.md#initiative-record).
- For any other kind, provide the body unchanged: its criteria are ticked as its delivery is recorded.
- Provide the resulting body and refused criteria the applied operation provides.

## Fields

### Work Kind Definition

An issue type the [Registration](#registration) lists, with the artifacts holding it. A kind supplies a body operation where its rules depart from the general route. Each operation in [Operations](#operations) states the inputs every kind's operation for it accepts and the result it provides.

### Registration

Each kind of work with what it is, then each artifact holding it, followed by the name of each [Operations](#operations) entry that artifact supplies, linked to that operation. An artifact supplying none lists no name.

- **Proposal**  States the problem and the goal, with no Work Breakdown.
  - [Proposal](proposal.md)
  - [Proposal Body](proposal-body.md)  [Populate Body](proposal-body.md#populate-proposal-body), [Validate Body](proposal-body.md#validate-proposal-body)
- **Initiative**  States a goal and lists its epics.
  - [Initiative](initiative.md)
  - [Initiative Issue Body](initiative-issue-body.md)  [Populate Body](initiative-issue-body.md#populate-initiative-issue-body), [Validate Body](initiative-issue-body.md#validate-initiative-body), [Tick Criteria](initiative-issue-body.md#tick-initiative-criteria)
- **Epic**  Lists its tasks in a Work Breakdown table.
  - [Epic](epic.md)
  - [Epic Issue Body](epic-issue-body.md)  [Populate Body](epic-issue-body.md#populate-epic-issue-body), [Validate Body](epic-issue-body.md#validate-epic-body), [Tick Criteria](epic-issue-body.md#tick-epic-criteria)
- **Task**  One pull request's worth of work.
  - [Task Body](task-body.md)
- **Standalone issue**  Work outside any initiative.
  - [Standalone Body](standalone-body.md)  [Populate Body](standalone-body.md#populate-standalone-body)
- **Hot-fix**  A fix to a long-lived branch beside all queued work.
  - [Hot-fix](hotfix.md)
  - [Hot-fix Body](hotfix-body.md)  [Populate Body](hotfix-body.md#populate-hot-fix-body)

### Operation Names

A kind's operation takes the Work Kind operation's name with the kind's name after its verb. eg `Populate Hot-fix Body` `Validate Proposal Body`

### Item Work Kind

The registered kind of the issue an operation runs for, or, for a body not yet saved, the kind the caller selects. eg `Epic`

### Operation Inputs

The inputs the caller supplies, as the selected operation names them, passed whole to the kind's operation or the general route.
