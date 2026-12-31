# Work Planner Test Suite

Work Planner plans work as GitHub issues and keeps that plan true until the work lands. It scopes a problem, turns an approved proposal into initiatives and epics, breaks epics into tasks, places items on theme boards, delivers rows as pull requests, and records what landed. Everything it knows between runs lives in issue bodies, board fields and pull request records.

## What Is Under Test

- **The scripts.**
  The programs in `../scripts` read those issue bodies, board items and pull request records, and report what a run should change. Most modules here hold one script to the rules its own docstring states.
- **The prose.**
  Modes, protocols and artifacts are instructions an agent follows. The modules check their shape: resolving links, contextual command contracts, selected checkout inputs, planning-record publication, worktree placement and this catalogue.
- **Neither against a live tracker.**
  Issue, board and pull request state arrives in shapes pinned in [fixtures](fixtures.py). A test writes those shapes to a temporary directory and runs a script over them.

Both kinds sit in one folder. The script tests import the fixture module from beside them, and a single discovery command runs the lot; `scripts/` holds the programs the skill runs, not the checks on them.

## Why It Is Tested

- **A wrong reading becomes a wrong write.**
  A script reports what a mode should change, and the mode changes the tracker accordingly. A misread board item costs a misassigned issue, a wrong board field, or a branch cut from the wrong base on work already under way.
- **The instructions are the product.**
  Editing a mode or an artifact changes what every later session does. A link that no longer resolves, a step that stops naming its command, or a command missing an input is a defect no compiler reports.
- **A session is expensive.**
  The suite runs with no network, so a change is checked before a session spends tokens acting on a real tracker.

## Catalogue

One row per module, split by what it tests. The description is the module's docstring.

### Script Tests

These modules exercise the programs in `../scripts`, which the coverage table maps back from.

| Module | What it guards |
| --- | --- |
| [test_advance_decisions](test_advance_decisions.py) | [board-queue](../scripts/board-queue.py) over captured Advance boards: a saved answer settles the queue, and missing or further evidence keeps it pending |
| [test_agent_review](test_agent_review.py) | Current integration review evidence gates board and user handoff |
| [test_align](test_align.py) | Alignment reports an unreadable test plan, a checked list among them, and reference visibility fixtures |
| [test_board](test_board.py) | The assignees [board](../scripts/board.py) gives an issue for its Status, and an initiative's Status once its criteria are ticked |
| [test_board_queue](test_board_queue.py) | The queue [board-queue](../scripts/board-queue.py) sets on a theme board |
| [test_closure](test_closure.py) | The closure gate passes on the issue and its Development links, the evidence GitHub exposes |
| [test_closure_sweep](test_closure_sweep.py) | The closure sweep lists each closed issue its criteria or Development links do not support |
| [test_command_contracts](test_command_contracts.py) | Documented commands preserve optional values, context and requested writes |
| [test_deliver](test_deliver.py) | The work [deliver](../scripts/deliver.py) finds available on a theme board, and the rows it reserves and releases; [deliver](../scripts/deliver.py) reaches each kind of work through the script registry and each shared rule through its single home |
| [test_deps](test_deps.py) | [deps](../scripts/deps.py) checks the task graph and proposes the rows that can share a pull request |
| [test_development_link](test_development_link.py) | Development links added and removed by [development-link](../scripts/development-link.py), and read back from both ends, with each board item a new link moved returned to its Status |
| [test_dispatch](test_dispatch.py) | Continuous dispatch from real delivery surveys and observed worker events |
| [test_epic_start](test_epic_start.py) | [epic_start](../scripts/epic_start.py): an initiative declaring it starts each epic from its reviewed prerequisites, or each task from the merged tasks it names, on a base carrying theirs, and any other initiative waits for the merge, as every script reads the one rule |
| [test_format](test_format.py) | [format](../scripts/format.py) on standalone issues |
| [test_hotfix](test_hotfix.py) | [hotfix](../scripts/hotfix.py): a hot-fix's identity, labels, target, board status, delivering pull requests and delivery unit state, each reached through the Kind interface the module supplies, which is all it exports |
| [test_initiative_branch](test_initiative_branch.py) | [initiative_branch](../scripts/initiative_branch.py): one merge target for an epic base, which every script reading it agrees on, declared or not |
| [test_kinds](test_kinds.py) | The script registry, [kinds](../scripts/kinds.py), maps each kind of work to its module and selects an item's kind from its title, each kind Work Kind's Registration lists has its own module, each registered module supplies the Kind interface, and no general script branches on a kind's name |
| [test_lane](test_lane.py) | Lane's raw-cell, assignment, consistency and admission contracts |
| [test_link_capture](test_link_capture.py) | The Development relation read from each end by [links-by-pull-request](../scripts/links-by-pull-request.py) and [links-by-issue](../scripts/links-by-issue.py), and the linked pull requests [linked-pull-requests](../scripts/linked-pull-requests.py) adds to a collection |
| [test_orphans](test_orphans.py) | [orphans](../scripts/orphans.py) keeps a proposal out of the hoist candidates and out of the initiative list, a declared throwaway out of both candidate groups, and an issue of each registered kind of work out of both, reaching the kind through the script registry |
| [test_patch_body](test_patch_body.py) | Bodies patched by [patch-body](../scripts/patch-body.py) only while the issue holds the body the change was read from |
| [test_priority](test_priority.py) | [priority](../scripts/priority.py): the rank a priority label gives, the label a number names, and the execution-order key, as Work Priority states them |
| [test_progress](test_progress.py) | [progress](../scripts/progress.py): one test per rule its docstring states |
| [test_pull_request_body](test_pull_request_body.py) | [pull_request_body](../scripts/pull_request_body.py): a pull request body checked against the Template, or against Review Body for an epic or initiative review, each finding naming its section, as Validate Pull Request Body states it |
| [test_renumber](test_renumber.py) | [renumber](../scripts/renumber.py) rewrites an initiative's epic numbers, or one epic's task numbers, across issue bodies |
| [test_revision_check](test_revision_check.py) | An instrument runs at the commit a branch or tag resolves to, and the run leaves no checkout |
| [test_review_cycle](test_review_cycle.py) | One review cycle holds every pull request: [review_cycle](../scripts/review_cycle.py) counts the passes its records hold, refuses one past the limit and any reviewer that wrote what it read, and passes only a head whose last pass found nothing; deliver.py offers no other pull request for merging, the cycle reads whether a head has only taken its base in, and [Review Cycle](../protocols/review-cycle.md) alone states the rule each runner links |
| [test_review_home](test_review_home.py) | Agent review has one home: which scripts may read it, that no kind of work reaches it, that dependencies point one way, and that outside its two documents a file names a pull request and uses the answer alone |
| [test_review_scope](test_review_scope.py) | An agent review record's scope notes waive no finding: each in-scope one leaves the head unpassed |
| [test_shared](test_shared.py) | The body helpers [body_text](../scripts/body_text.py) owns, the title tags [title_tags](../scripts/title_tags.py) owns, the completion and issue identity [issue_records](../scripts/issue_records.py) owns, and the title-tag, pull-request home and epic pull-request title patterns every script reaches through their one definition: each shared predicate and the epic-base parser has one implementation, and [sync](../scripts/sync.py) holds only sync reporting |
| [test_statuses](test_statuses.py) | The jurisdiction each mode's Status changes are held to, and the calls they render |
| [test_tooling](test_tooling.py) | tooling reads the auto-close declaration a project's tooling branch holds: confirmed disabled, unconfirmed where nothing is declared, and a fault naming the file for anything else |
| [test_sync](test_sync.py) | Done on a Work Breakdown row, ticked when the row is complete |
| [test_task_worktree](test_task_worktree.py) | Retained preparations validate and preserve real Git task worktrees |
| [test_templates](test_templates.py) | Body artifacts are the format checker's sole template source |
| [test_testplan](test_testplan.py) | [testplan](../scripts/testplan.py): the rows of a Test Plan section, whether the plan has passed, and the criteria it claims, as Test Plan states them |

### Prose Tests

These modules exercise the skill's instruction routes and document contracts.

| Module | What it guards |
| --- | --- |
| [test_board_status](test_board_status.py) | Board Status owns the proposed board change and the commands computing it, and Board Delivery and Hot-fix reach them with the decisions they gave, and a hot-fix's settlement assigns the user its Status takes |
| [test_checkouts](test_checkouts.py) | Checkout-sensitive commands consume linked input contracts |
| [test_documents](test_documents.py) | The installed prose API exposes complete inputs and directed reading paths, [Work Priority](../artifacts/work-priority.md), [Proposal](../artifacts/proposal.md) and [Test Plan](../artifacts/test-plan.md) each define what every other file reaching it links, [Proposals Board](../artifacts/proposals-board.md) alone selects and creates the proposals board, every document naming a config/ declaration reads it on the tooling branch, each call of Review Cycle names its checkout and record folder, [Repository Labels](../artifacts/repository-labels.md) names the source of a required label's colour and description, and [Align mode](../modes/align-mode.md) settles each delivery finding Sync Epic reports, each disposition stated once, with early ticks settled last and every Sync Epic call of Align and Sync mode linking the epic's [Delivery Matches](../artifacts/epic-issue-body.md#delivery-matches), and every Sync Epic call names the [pull request records and issue-link snapshot](../artifacts/epic-issue-body.md#pull-request-evidence) the sync requires, which a delivery session reads before its own |
| [test_initiative_branch_update](test_initiative_branch_update.py) | An initiative branch takes its long-lived branch through one operation, applied where the branch is reviewed, and each branch update aborts a conflicted merge and confirms a kept checkout clean |
| [test_kind_operations](test_kind_operations.py) | Each [Work Kind](../artifacts/work-kind.md) step links each supplying kind's operation and no Registration, each hot-fix operation has its linked callers, and no general step applies an unlinked kind operation |
| [test_merge_outcomes](test_merge_outcomes.py) | Merge instructions bind verified heads and select terminal or bounded recovery routes, and no route merges an epic review pull request |
| [test_modes](test_modes.py) | Mode summaries in each skill's `SKILL.md`, and in Align, Sync and Deliver mode, Task Merge and Issue Delivery each issue body derived from the issue's latest record |
| [test_plan_mode](test_plan_mode.py) | Plan Mode keeps a plan in one home: its planning record on the engineering branch, drafts from an Approved proposal, and routes each review resolution to the draft it changes |
| [test_plan_publication](test_plan_publication.py) | Plan publication validates confirmed saved epic and parent identities |
| [test_readme](test_readme.py) | The test folder's README names every module and every script, and its rows match what the folder holds |
| [test_worktrees](test_worktrees.py) | Every worktree the skill creates is placed by a field, and git places a relative path where the command runs |

[test_readme](test_readme.py) checks this catalogue rather than an artifact, so it sits here by the same rule: it reaches no script.

[fixtures](fixtures.py) holds no tests. It builds board items, issues and pull requests as the REST API returns them, and runs the scripts over them.

## Coverage

One row per script in `../scripts`, then one per document the tests read. The table is the reverse of the catalogue: it answers what exercises a given file. A row names modules alone; a run of the suite reports how many tests they hold.

### Scripts

| Script | Exercised by |
| --- | --- |
| [agent_review](../scripts/agent_review.py) | [test_agent_review](test_agent_review.py), [test_epic_start](test_epic_start.py), [test_review_cycle](test_review_cycle.py) |
| [align](../scripts/align.py) | [test_align](test_align.py) |
| [board](../scripts/board.py) | [test_board](test_board.py), [test_board_queue](test_board_queue.py), [test_deliver](test_deliver.py), [test_epic_start](test_epic_start.py), [test_initiative_branch](test_initiative_branch.py), [test_progress](test_progress.py), [test_shared](test_shared.py) |
| [board-queue](../scripts/board-queue.py) | [test_advance_decisions](test_advance_decisions.py), [test_board_queue](test_board_queue.py), [test_epic_start](test_epic_start.py), [test_review_cycle](test_review_cycle.py), [test_shared](test_shared.py) |
| [body_text](../scripts/body_text.py) | [test_shared](test_shared.py) |
| [closure](../scripts/closure.py) | [test_closure](test_closure.py), [test_command_contracts](test_command_contracts.py) |
| [closure-sweep](../scripts/closure-sweep.py) | [test_closure_sweep](test_closure_sweep.py) |
| [deliver](../scripts/deliver.py) | [test_deliver](test_deliver.py), [test_dispatch](test_dispatch.py), [test_epic_start](test_epic_start.py), [test_initiative_branch](test_initiative_branch.py), [test_review_cycle](test_review_cycle.py), [test_shared](test_shared.py) |
| [delivery-branches](../scripts/delivery-branches.py) | [test_task_worktree](test_task_worktree.py) |
| [deps](../scripts/deps.py) | [test_deps](test_deps.py) |
| [development](../scripts/development.py) | [test_link_capture](test_link_capture.py) |
| [development-link](../scripts/development-link.py) | [test_development_link](test_development_link.py) |
| [dispatch](../scripts/dispatch.py) | [test_dispatch](test_dispatch.py) |
| [epic](../scripts/epic.py) | [test_kinds](test_kinds.py) |
| [epic_reviews](../scripts/epic_reviews.py) | [test_agent_review](test_agent_review.py), [test_initiative_branch](test_initiative_branch.py) |
| [epic_start](../scripts/epic_start.py) | [test_epic_start](test_epic_start.py) |
| [format](../scripts/format.py) | [test_epic_start](test_epic_start.py), [test_format](test_format.py), [test_sync](test_sync.py) |
| [hotfix](../scripts/hotfix.py) | [test_hotfix](test_hotfix.py), [test_kinds](test_kinds.py) |
| [initiative](../scripts/initiative.py) | [test_kinds](test_kinds.py) |
| [initiative_branch](../scripts/initiative_branch.py) | [test_epic_start](test_epic_start.py), [test_format](test_format.py), [test_initiative_branch](test_initiative_branch.py) |
| [kinds](../scripts/kinds.py) | [test_board_queue](test_board_queue.py), [test_deliver](test_deliver.py), [test_dispatch](test_dispatch.py), [test_format](test_format.py), [test_hotfix](test_hotfix.py), [test_kinds](test_kinds.py), [test_orphans](test_orphans.py), [test_progress](test_progress.py), [test_review_home](test_review_home.py), [test_statuses](test_statuses.py), [test_sync](test_sync.py), [test_templates](test_templates.py) |
| [lane](../scripts/lane.py) | [test_lane](test_lane.py) |
| [lanes](../scripts/lanes.py) | [test_dispatch](test_dispatch.py), [test_lane](test_lane.py) |
| [linked-pull-requests](../scripts/linked-pull-requests.py) | [test_link_capture](test_link_capture.py) |
| [links-by-issue](../scripts/links-by-issue.py) | [test_link_capture](test_link_capture.py) |
| [links-by-pull-request](../scripts/links-by-pull-request.py) | [test_link_capture](test_link_capture.py) |
| [orphans](../scripts/orphans.py) | [test_orphans](test_orphans.py) |
| [patch-body](../scripts/patch-body.py) | [test_patch_body](test_patch_body.py) |
| [priority](../scripts/priority.py) | [test_board_queue](test_board_queue.py), [test_deliver](test_deliver.py), [test_hotfix](test_hotfix.py), [test_priority](test_priority.py), [test_progress](test_progress.py) |
| [progress](../scripts/progress.py) | [test_progress](test_progress.py), [test_shared](test_shared.py) |
| [pull_request_body](../scripts/pull_request_body.py) | [test_pull_request_body](test_pull_request_body.py) |
| [review_cycle](../scripts/review_cycle.py) | [test_agent_review](test_agent_review.py), [test_review_cycle](test_review_cycle.py), [test_review_scope](test_review_scope.py) |
| [renumber](../scripts/renumber.py) | [test_renumber](test_renumber.py), [test_shared](test_shared.py) |
| [revision-check](../scripts/revision-check.py) | [test_revision_check](test_revision_check.py) |
| [statuses](../scripts/statuses.py) | [test_board](test_board.py), [test_shared](test_shared.py), [test_statuses](test_statuses.py) |
| [sync](../scripts/sync.py) | [test_align](test_align.py), [test_initiative_branch](test_initiative_branch.py), [test_link_capture](test_link_capture.py), [test_shared](test_shared.py), [test_sync](test_sync.py) |
| [testplan](../scripts/testplan.py) | [test_align](test_align.py), [test_testplan](test_testplan.py) |
| [issue_records](../scripts/issue_records.py) | [test_board_queue](test_board_queue.py), [test_deliver](test_deliver.py), [test_epic_start](test_epic_start.py), [test_progress](test_progress.py), [test_shared](test_shared.py), [test_statuses](test_statuses.py) |
| [proposal](../scripts/proposal.py) | [test_kinds](test_kinds.py) |
| [standalone](../scripts/standalone.py) | [test_kinds](test_kinds.py) |
| [task](../scripts/task.py) | [test_kinds](test_kinds.py) |
| [templates](../scripts/templates.py) | [test_format](test_format.py), [test_templates](test_templates.py) |
| [title_tags](../scripts/title_tags.py) | [test_board_queue](test_board_queue.py), [test_deliver](test_deliver.py), [test_format](test_format.py), [test_progress](test_progress.py), [test_shared](test_shared.py) |
| [tooling](../scripts/tooling.py) | [test_format](test_format.py), [test_sync](test_sync.py), [test_tooling](test_tooling.py) |
| [work_item_files](../scripts/work_item_files.py) | [test_deps](test_deps.py) |

### Documents

| Document | Exercised by |
| --- | --- |
| `*/SKILL.md` | [test_modes](test_modes.py) |
| [README](README.md) | [test_readme](test_readme.py) |
| `SKILL.md` | [test_board_status](test_board_status.py), [test_checkouts](test_checkouts.py), [test_documents](test_documents.py), [test_review_cycle](test_review_cycle.py), [test_review_home](test_review_home.py) |
| `artifacts/` | [test_board_status](test_board_status.py), [test_checkouts](test_checkouts.py), [test_command_contracts](test_command_contracts.py), [test_documents](test_documents.py), [test_review_cycle](test_review_cycle.py), [test_review_home](test_review_home.py) |
| [pull-request](../artifacts/pull-request.md) | [test_merge_outcomes](test_merge_outcomes.py) |
| [epic-integration](../protocols/epic-integration.md) | [test_initiative_branch_update](test_initiative_branch_update.py), [test_merge_outcomes](test_merge_outcomes.py) |
| [task-pull-request-merge](../protocols/task-pull-request-merge.md) | [test_initiative_branch_update](test_initiative_branch_update.py), [test_merge_outcomes](test_merge_outcomes.py) |
| [hotfix](../artifacts/hotfix.md) | [test_kind_operations](test_kind_operations.py) |
| [work-kind](../artifacts/work-kind.md) | [test_kind_operations](test_kind_operations.py) |
| [epic](../artifacts/epic.md) | [test_plan_mode](test_plan_mode.py) |
| [delivery-branches](../artifacts/delivery-branches.md) | [test_initiative_branch_update](test_initiative_branch_update.py), [test_plan_mode](test_plan_mode.py), [test_worktrees](test_worktrees.py) |
| [planning-record](../artifacts/planning-record.md) | [test_plan_mode](test_plan_mode.py) |
| [review-finding](../artifacts/review-finding.md) | [test_plan_mode](test_plan_mode.py) |
| [configuration](../configuration.md) | [test_board_status](test_board_status.py), [test_checkouts](test_checkouts.py), [test_documents](test_documents.py), [test_review_cycle](test_review_cycle.py), [test_review_home](test_review_home.py) |
| [conventions](../conventions.md) | [test_board_status](test_board_status.py), [test_checkouts](test_checkouts.py), [test_documents](test_documents.py), [test_initiative_branch_update](test_initiative_branch_update.py), [test_review_cycle](test_review_cycle.py), [test_review_home](test_review_home.py) |
| [guidelines](../guidelines.md) | [test_board_status](test_board_status.py), [test_checkouts](test_checkouts.py), [test_documents](test_documents.py), [test_review_cycle](test_review_cycle.py), [test_review_home](test_review_home.py) |
| `modes/` | [test_board_status](test_board_status.py), [test_checkouts](test_checkouts.py), [test_documents](test_documents.py), [test_review_cycle](test_review_cycle.py), [test_review_home](test_review_home.py), [test_worktrees](test_worktrees.py) |
| [plan-mode](../modes/plan-mode.md) | [test_plan_mode](test_plan_mode.py), [test_plan_publication](test_plan_publication.py) |
| [propose-mode](../modes/propose-mode.md) | [test_plan_mode](test_plan_mode.py) |
| [align-mode](../modes/align-mode.md) | [test_modes](test_modes.py) |
| [sync-mode](../modes/sync-mode.md) | [test_initiative_branch_update](test_initiative_branch_update.py), [test_merge_outcomes](test_merge_outcomes.py), [test_modes](test_modes.py) |
| [hoist-mode](../modes/hoist-mode.md) | [test_plan_mode](test_plan_mode.py) |
| [deliver-mode](../modes/deliver-mode.md) | [test_merge_outcomes](test_merge_outcomes.py), [test_modes](test_modes.py) |
| [issue](../artifacts/issue.md) | [test_modes](test_modes.py), [test_tooling](test_tooling.py) |
| [issue-delivery](../protocols/issue-delivery.md) | [test_modes](test_modes.py) |
| [task-merge](../protocols/task-merge.md) | [test_modes](test_modes.py) |
| [proposal](../artifacts/proposal.md) | [test_plan_mode](test_plan_mode.py) |
| `protocols/` | [test_board_status](test_board_status.py), [test_checkouts](test_checkouts.py), [test_documents](test_documents.py), [test_review_cycle](test_review_cycle.py), [test_review_home](test_review_home.py), [test_worktrees](test_worktrees.py) |
| `references/` | [test_board_status](test_board_status.py), [test_checkouts](test_checkouts.py), [test_documents](test_documents.py), [test_review_cycle](test_review_cycle.py), [test_review_home](test_review_home.py) |
| [rules](../rules.md) | [test_board_status](test_board_status.py), [test_checkouts](test_checkouts.py), [test_documents](test_documents.py), [test_review_cycle](test_review_cycle.py), [test_review_home](test_review_home.py) |

A folder row stays as code text because a link to a directory resolves to nothing a reader can open. [README](README.md) is this folder's own file, so [test_readme](test_readme.py) is the one row whose subject is the catalogue itself.

## Keeping It Current

- **All three tables are checked.**
  [test_readme](test_readme.py) fails when a module, script or document has no row, when a row names something absent, and when a cell disagrees with the file it describes.
- **A table follows its scripts.**
  A module that gains or loses a script import must move to the matching table, since the check reads the row's table against what the module reaches.
- **Fix the row the check names.**
  The check reports the row and the file to add or remove. A description is read from its module's docstring, so correcting the prose there keeps the two one statement.

## Running the Suite

Run every module from the skill directory:

```bash
cd "<workspace>/skills/work-planner" && "<workspace>/scripts/sbx" python3 -m unittest discover -s test
```

Run one module by name:

```bash
cd "<workspace>/skills/work-planner" && "<workspace>/scripts/sbx" python3 -m unittest discover -v -s test -p test_format.py
```

A module that reaches `gh` runs outside the sandbox. No module docstring repeats these commands; this section is their only home.
