# Acceptance Criteria

The verification state of an issue's acceptance criteria: what each criterion's instrument reported, against which revision, and which criteria that evidence lets a body tick.

## Operations

### Verify Selected Criteria

The verification evidence for a supplied set of criteria whose delivery is ready.

#### 1. Confirm Criterion Readiness

- Confirm [Delivery Evidence](#delivery-evidence) establishes readiness for the [Criterion Selection](#criterion-selection) in the [Issue Body](#issue-body).
- Provide evidence that fails readiness as a blocker for that criterion.

- A task criterion is ready to verify when its delivering pull request, open or merged, supplies readable evidence at the revision being checked. Epic criteria require their delivering rows to be delivered. An unreadable dependency leaves a criterion unready; tracker closure requires merged delivery.

#### 2. Run Named Instruments

- Run each criterion's named [instrument](#instrument) at the delivering pull request head for an open task, or its merged revision for delivered work.
- [Run at Revision](#run-at-revision) with the [project checkout](#project-checkout), that revision and the instrument.
- Record the [Instrument Result](#instrument-result) against the commit it reports.

- An instrument runs in a checkout of the project at the exact revision it is verifying, which the caller supplies. A checkout the caller is editing is not that revision, so a criterion verified against uncommitted work is unverified. A branch or tag is resolved to one commit before the run, and the checkout made for the run is removed after it whatever the instrument returns.

- A criterion is verified only on a passing run of its named instrument, recorded against the tested revisions as [Coverage Reports](issue-body.md#coverage-reports) define. A failed, unavailable or inconclusive instrument leaves it unverified, and an unverified criterion is not ticked.

#### 3. Provide Criterion Evidence

- Provide [Verification Evidence](#verification-evidence) identifying verified criterion ids with their evidence and each unresolved criterion with what is missing.
- Leave body publication and further planning to the caller.

### Tick Verified Criteria

The confirmed criteria and completed rows recorded in an epic or initiative body.

#### 1. Record Verified Criteria

- Record the criteria from [Issue Evidence](#issue-evidence).
- [Tick Criteria](work-kind.md#tick-criteria) for the issue's [Item Work Kind](work-kind.md#item-work-kind) with the verified criterion ids, the issue evidence and an epic's [initiative record](#initiative-record) or an initiative's [pull request records](#pull-request-records).

- A ticked criterion carries verification evidence. Epic criteria can derive that evidence from passed checks under [Test Evidence](epic-issue-body.md#test-evidence). Done on the row or table that cites it must follow [Tables](issue-body.md#tables) and [Work Breakdown](epic-issue-body.md#work-breakdown). A criterion refused as not ready to verify is provided unticked with what it is missing.

#### 2. Provide Body Disposition

Provide the [resulting body](#output-body) and any refused criteria to the caller for publication.

### Run at Revision

Run one instrument in a detached checkout at the commit resolved by a branch, tag or commit and provide [Instrument Result](#instrument-result) to the requester. The run creates and removes the checkout.

Command values follow [workspace](#workspace), [checkout](#project-checkout), [revision](#revision), [instrument command](#instrument).

`cd "[<workspace>](#workspace)" && python3 skills/work-planner/scripts/revision-check.py --project '[<checkout>](#project-checkout)' --revision '[<revision>](#revision)' -- [<instrument-command>](#instrument)`

- The instrument follows `--` and runs at the checkout’s top level.
- The first output line is `{"revision": <commit>, "checkout": <path>}`, the commit the result is recorded against. The instrument's output follows.
- The exit status is the instrument's, whatever it is. The checkout is removed after a pass or a failure; one it cannot remove is reported with its path and the instrument's status stands.
- Exit 125 is the helper's own failure, as `git bisect run` reserves it, with one standard error line naming the cause: a usage error, `revision not found:` or `checkout not created:` before any output, or `command not started:` after the first line, once the checkout exists. An instrument that itself exits 125 is told apart by that line's absence.
- Worktrees the run did not create are left as they are.
- The checkout is registered in the repository's git directory, which `sbx` leaves read-only for a linked worktree or another repository, so the helper runs outside `sbx`. An instrument that needs the sandbox carries its own `sbx` prefix.

## Fields

### Criterion

The id of one acceptance criterion in its owning issue body.

### Instrument Result

The first standard-output line is a JSON object with `revision`, the resolved commit SHA, and `checkout`, the temporary checkout path; subsequent standard output is the instrument's output. The result also carries the process exit status and standard error. Helper failure can omit the JSON header. The status and error cases are specified by [Run at Revision](#run-at-revision). eg `{"revision":"3f2a1c0d9b1e0000000000000000000000000000","checkout":"/tmp/criterion-check"}`

### Criterion Selection

The supplied [Criterion](#criterion) ids selected for verification or confirmed as verified for recording.

### Issue Evidence

The complete current issue JSON. For an epic it includes its current [pull request records and issue-link snapshot](epic-issue-body.md#pull-request-evidence), its [initiative record](#initiative-record) and any [Delivery Matches](epic-issue-body.md#delivery-matches) the caller holds; for an initiative it includes every linked epic record and its [pull request records](#pull-request-records).

### Initiative Record

The supplied current issue JSON of an epic's initiative, as [Initiative Record](initiative.md#initiative-record) defines it.

### Pull Request Records

The supplied current pull request records of an initiative, as [Pull Request Records](initiative-issue-body.md#pull-request-records) defines them.

### Delivery Evidence

The supplied delivery findings and delivering revisions for the selected criteria.

### Instrument

Each selected criterion's named command, test or check, with its command arguments. eg `<workspace>/scripts/sbx python3 -m pytest skills/work-planner/test -q`

### Project Checkout

The supplied checkout of the project in which the instrument is run. eg `/projects/workflow-server`

### Revision

The branch, tag or commit supplied for verification. eg `i11/e16/workspace`

### Verification Evidence

The selected criterion ids, their instrument results and tested revisions, with each unresolved criterion and its missing evidence.

### Output Body

The supplied local destination for the resulting body.

### Workspace

The absolute checkout holding the installed Work Planner helper.

### Issue Body

The supplied complete current issue body text containing the selected criteria.
