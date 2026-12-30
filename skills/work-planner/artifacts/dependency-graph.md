# Dependency Graph

The task edges an initiative's epics declare, and the row numbers that graph permits.

## Operations

### Check Dependencies and Numbering

The task graph and the row numbers it permits, checked and renumbered across the supplied bodies.

#### 1. Check Supplied Task Graph

- Use local drafts from [Graph Inputs](#graph-inputs) when reviewing unpublished work.
- For published issues, [Read Tracker Issue](issue.md#read-tracker-issue) for the initiative and each epic body.
- [Check Dependencies](#check-dependencies) with the initiative body, every epic body and every supplied work-item file.

#### 2. Resolve Graph Findings

- For each finding, [Check Plan Change Autonomy](plan-change.md#check-plan-change-autonomy) with the supplied allowance.
- Take an automatic correction.
- Settle a held finding as [Held Change](plan-change.md#held-change) states.
- Name the producing row for each consumed output, meeting [Edges](#edges), replacing an epic a task row names with the rows the task consumes.
- Read tasks for implied consumption edges.
- Answer every open candidate unit as [Joins](#joins) states.
- Account for every contending pair through [Component Contention](#component-contention).
- Resolve backward references by moving work to the epic owning its inputs, or removing duplicate work already owned there. Work claimed twice has one owner and a boundary in both bodies.

#### 3. Apply Confirmed Numbering

- Renumber the confirmed maps, preserving the numbers [Numbering Map](#numbering-map) protects.
- For a confirmed epic map, Renumber Epics with current pull request records and every affected body.

**Renumber Epics.**  Renumber an initiative's epics across supplied body files and provide [Rewritten Bodies](#rewritten-bodies) to the requester.

Command values follow [workspace](#workspace), [initiative number](#renumber-inputs), [pull request records file](#pull-request-records).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/renumber.py --initiative [<initiative-number>](#renumber-inputs) --prs '[<pull-request-records-file>](#pull-request-records)' --map [<epic-number-map>](#renumber-inputs) '[<body-file>](#renumber-inputs)'`

- The map is a comma-separated list of `<old-number>:<new-number>` pairs. Pass each body file as a separate argument; append `--outside` followed by each outside-initiative file when supplied.
- Files are rewritten in place. Outside files change only references carrying this initiative's prefix; links retain their targets. A source absent from the files, a collision or a number already named by a pull request is refused.

- For a confirmed task map, Renumber Tasks with the initiative and epic identities, owning epic body, confirmed old-to-new task-number map and every affected body file.

**Renumber Tasks.**  Renumber one epic's tasks in the supplied files according to the given map and provide [Rewritten Bodies](#rewritten-bodies) to the requester.

Command values follow [epic body file](#dependency-files).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/renumber.py --initiative [<initiative-number>](#renumber-inputs) --epic [<epic-number>](#renumber-inputs) --own '[<epic-body-file>](#dependency-files)' --tasks [<task-number-map>](#renumber-inputs) '[<affected-body-file>](#renumber-inputs)'`

- `<task-number-map>` is a comma-separated list of `<old-number>:<new-number>` pairs. Pass each affected body file as a separate argument.

- It renumbers `<epic-id> Wxx` and `<epic-id>:Wxx` everywhere, and bare `Wxx` inside that epic's own body. **Example:** for `E01`, the qualified forms are `E01 Wxx` and `E01:Wxx`.
- The map assigns each old task number a distinct new number. A source absent from the files or a duplicate destination is refused.
- Append `--outside` followed by each explicitly authorized outside-initiative body file when supplied; only this initiative's prefixed references change there.
- Only rows no pull request names may be renumbered. Inspect the rewritten files before publishing them.

- Re-sort rewritten tables.
- Inspect every reported range.
- Search prose for references the script cannot see.
- After each edge or numbering change, [Check Dependencies](#check-dependencies) with the refreshed initiative and epic bodies and every supplied work-item and split-unit record file. Repeat that operation until it reports no problem.
- Record the printed longest chains and each printed contending pair in the planning record.
- Provide [Graph Result](#graph-result) with the checked bodies, proposed [Epic Priority](work-priority.md#epic-priority) map and unresolved findings; do not publish a failed renumbering.

### Check Dependencies

Check the task dependency graph across the supplied epics, include the initiative's Depends on cells when `I=` is supplied, and provide [Graph Result](#graph-result) to the requester.

Command values follow [workspace](#workspace).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/deps.py 'I=[<initiative-body-file>](#dependency-files)' '[<epic-id>](#dependency-files)=[<epic-body-file>](#dependency-files)' '[<epic-id>](#dependency-files):[<task-id>](#dependency-files)=[<work-item-file>](#dependency-files)' 'R=[<record-file>](#dependency-files)'`

- Keep `I=` for the initiative. Repeat the `<epic-id>=<epic-body-file>` argument once per epic, the `<epic-id>:<task-id>=<work-item-file>` argument once per work item, and `R=<record-file>` once per record.
- The command runs in `<workspace>`, and each file sits in a planning record or a working directory beyond it. Supply the paths as [Dependency Files](#dependency-files) defines them.

- Initiative edges must follow the [whole-epic prerequisite rule](initiative-issue-body.md#work-breakdown); narrower dependencies stay in the task graph.
- It also reports dependencies listed twice or already implied, Joins pairs that do not name each other or that a dependency links, and a joined unit covering more than six criteria.
- It refuses a joined unit that fails the [lane condition](#joins), naming each row and its lane, and exits nonzero. The computation invokes [Validate Lane Unit](lane.md#validate-lane-unit) internally with each derived unit’s epic body and complete ids.
- It prints each open [candidate unit](#joins), one its rows do not join and no `R=` record line names exactly, with both resolutions, so neither is the cheaper answer, and each direct edge a join drops. An `R=` file it cannot read is a problem.
- It prints each candidate split by rule with its reason, and asks no record line for it.
- An entry that [cannot resolve](#edges) is a problem naming the entry as written, and the run exits nonzero. Its second clause says what this run could not find, which is the epics it was given.
- It prints each pair of rows in different epics whose work items share a declared file, with the files they share, meeting [Component Contention](#component-contention), and names the rows it was given no work item for, so a partial report says what it passed over.
- A task row naming an epic rather than the rows it consumes is a problem, as [Edges](#edges) states. That row still reaches the epic's rows, so a body carrying the retired form is reported once rather than taking its initiative's gates down with it.
- It reads the [File Inventory](work-item.md#file-inventory) adjacent to each supplied work item and reports unreadable work items and absent, unreadable or invalid inventories.
- It prints the proposed [Epic Priority](work-priority.md#epic-priority) of each epic, largest first.
- Its supplied inputs are published body text or local drafts.

- The map proposes one positive integer for each epic supplied, derived from the whole-epic edges and the files its rows declare. Epics sharing a number form one of the [Priority Sets](work-priority.md#priority-sets), so the number asserts they can run in parallel, and it holds a set only where both of these do.

- **Prerequisite depth establishes when an epic may start.**
  An epic with no prerequisite epic, one whose tasks are not yet written among them, carries the largest number, and each other epic takes one less than the smallest its prerequisites carry.
- **Component contention establishes whether it can.**
  An epic holding a row that contends with a row of an epic of the same depth takes the number below that depth, and the epics depending on it follow it down, as [Component Contention](#component-contention) states.

## Fields

### Scope

One initiative, its epics and their task rows.

### Source

The initiative body and every epic body it links, published or as local drafts.

### Edges

The collection of producer-to-consumer task-row references. A task edge names the producing row for each output the depending row consumes. An edge a task's prose implies is carried explicitly.

- **An edge names rows, never an epic.**
  A row naming an epic gates its task on every row of that epic, including the rows it consumes nothing from, which is how a [whole-epic edge](#whole-epic-edges) the rows do not justify reaches the initiative.
- **A task consuming from every row of an epic names the producing row for each output.**
  An edge another in the cell already implies is dropped, so a prerequisite chain is named by its last row, and the whole-epic reach is what the rows establish either way.
- **An edge to another epic's row waits for that row's outputs.**
  When the dependent row starts is [Task Start](epic.md#task-start); the producing epic's other rows and its closure gate nothing.
- **An entry that cannot resolve is a permanent condition, not a prerequisite to come.**
  An entry naming no row and linking no issue, naming an issue the run was not given, or naming a row the epic it points to does not carry, cannot resolve. No delivery makes it resolvable. [Unresolvable Entries](#unresolvable-entries) states what each reader of the cell does with it.

### Whole-Epic Edges

The collection of initiative-table epic dependency references. An initiative Depends on cell takes the epics it derives, as [Work Breakdown](initiative-issue-body.md#work-breakdown) states. It derives one only where every row of the dependent epic requires every row of the prerequisite, through the task edges alone: a task row names rows, so no cell can assert a whole epic that the rows do not already establish.

- **The edge is the coarsest gate the plan has.**
  It holds every row of the dependent epic until [Epic Start](epic.md#epic-start) admits the prerequisite, not until the row it consumes merges, and it drops the dependent a [priority](work-priority.md#epic-priority) number, so the board keeps it out of Ready while the prerequisite runs.
- **Its cost is why it is derived and never written.**
  A narrower dependency stays in the task graph, where it gates the row that consumes the output rather than the epic around it.

### Joins

The candidate joined units, each a set of task ids in one epic. Undelivered rows of one epic whose [File Inventories](work-item.md#file-inventory) share an entry form a candidate unit, named once with every file its rows share. One pull request writes that file once, where separate ones each rebase on the last. Rows sharing no declared file need no accounting.

- **A joined unit has one lane.**
  Joined rows must meet [Unit Consistency](lane.md#unit-consistency).
- **A candidate is answered once.**
  Its rows name each other in Joins, or one line of a record names exactly its rows and why they stay split. A line naming only some of its rows, or rows besides, accounts for none.
- **Each resolution asserts its own outcome.**
  Naming the rows in Joins asserts one pull request; the record line says why there are several.
- **A direct edge inside a candidate is the edge a join drops.**
  The joined pull request orders the commits that edge ordered.
- **Some candidates are split by rule.**
  A candidate whose rows cover more than six criteria, or with a path between two of them through a row outside it, cannot join and needs no record line.

### Numbering Map

A comma-separated list of `<old-number>:<new-number>` pairs assigning each old number one distinct new number. A number a pull request already names is preserved, and a row a pull request names is not renumbered. Every source is present in the supplied files, and no two sources share a destination.

### Graph Inputs

The supplied initiative and epic bodies or local drafts, work-item files for tasks that have them, current pull request records, any confirmed numbering maps, caller allowance when present and explicitly authorized outside-initiative files.

### Dependency Files

The initiative body file, each epic id and body file, each task id and work-item file, and each record file accounting for split candidate units. Files are absolute paths. eg `I=/drafts/live-936.md`, `E00=/drafts/live-943.md`, `E01=/drafts/live-937.md`, `E00:W01=/drafts/e00/w01.md`, `E01:W01=/drafts/e01/w01.md`, `R=/records/joins.md`

### Renumber Inputs

The initiative number, epic number for task renumbering, owning epic body for task renumbering, confirmed numbering map and affected body files, with explicitly authorized outside-initiative files when supplied. eg `initiative-number: 07`, `epic-number: 1`, `task-number-map: 7:3,3:5`, `affected-body-file: live-*.md`, `epic-number-map: 6:0,0:1`, `body-file: live-936.md live-943.md`

### Pull Request Records

The supplied current complete pull request records, one JSON object per nonempty line at the local file path. eg `prs.json`

### Graph Result

The checked bodies, proposed [Epic Priority](work-priority.md#epic-priority) map and unresolved dependency, numbering, component or lane findings, including the printed chains and contending pairs.

### Rewritten Bodies

The supplied bodies rewritten in place, with reported ranges and unresolved renumbering findings.

### Workspace

The absolute supplied checkout path holding the installed Work Planner scripts and sandbox helper.

## Guidance

### Component Contention

Two task rows in different epics contend when their [File Inventories](work-item.md#file-inventory) share an entry. Concurrent epics are two bases and two pull requests, so one file written from both is a merge conflict.

- Rows of one epic are out of scope: they land on one base, in the order Depends on and [Joins](#joins) set, so one file written twice is a rebase on that base rather than a conflict between two of them. [Joins](#joins) proposes them as one unit.
- A contending pair is answered by the number that separates its epics, or by moving the rows into one epic.

### Unresolvable Entries

Each reader of a `Depends on` cell names an [entry that cannot resolve](#edges) as written, keeps the row it gates where it stands rather than placing it as work still to come, and exits nonzero. Each states that outcome in its own contract:

- [Check Dependencies](#check-dependencies) reports it as a problem.
- [Compute Board Queue](board-queue.md#compute-board-queue) proposes no move for the row, as [Unresolvable Dependencies](board-queue.md#unresolvable-dependencies) states.
- [Compute Available Work](delivery-plan.md#compute-available-work) prints it on an `unresolvable` [report line](delivery-plan.md#report-lines).
