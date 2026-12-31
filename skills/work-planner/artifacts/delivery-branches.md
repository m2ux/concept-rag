# Delivery Branches

The long-lived branches, initiative branches, epic bases and task branches used for delivery.

## Operations

### Prepare Delivery Bases

The branches a task pull request targets.

#### 1. Read Long-Lived Branches

[Fetch Remote Branch](#fetch-remote-branch) in the [project checkout](#project-checkout) with the [tooling branch](#tooling-branch), then [List Long-Lived Branches](#list-long-lived-branches) with `--project` set to the checkout.

#### 2. List Existing Epic Bases

[List Epic Bases](#list-epic-bases) in the project checkout for [Epic Identity](#epic-identity).

#### 3. Resolve Missing Branch Configuration

If the listing reports the names unevaluable, or lacks one of the [Changed Branches](#changed-branches), [Declare Long-Lived Branches](#declare-long-lived-branches) in the project checkout with those branches before creating delivery branches; stop on failure.

#### 4. Require Confirmed Prerequisites

Require the caller's confirmed [prerequisite evidence](#prerequisite-evidence) before creating a base. The board status alone supplies no such evidence.

#### 5. Create Missing Epic Bases

- Read each merge target from the [initiative record](#initiative-record).
- For each base of a [Changed Branches](#changed-branches) long-lived branch that the [List Existing Epic Bases](#2-list-existing-epic-bases) listing lacks, with confirmed [Prerequisite Evidence](#prerequisite-evidence):
  - [Publish Missing Branch](#publish-missing-branch) in the project checkout with its [merge target](#merge-target) as [source branch](#source-branch), such as `main`, or `i07/main` for an initiative declaring that [initiative branch](#initiative-branches), and the [Epic-Base Name](#epic-base-name) as [new branch](#new-branch), such as `i07/e00/main`, meeting [Epic Bases](#epic-bases).
  - Retain the [Branch Result](#branch-result) or [Failure](#failure) it provides.

- For each base, created here or kept, that has [Carried Bases](#carried-bases), lacks one of its [Prerequisite Heads](#prerequisite-heads), or lacks an [output](#producer-outputs) its merge target holds and an undelivered row of its epic names, [Update Epic Base](#update-epic-base) with the project checkout, that base and the [initiative record](#initiative-record). A failure it provides leaves that base unprepared, and no task starts on it.

#### 6. Provide Prepare Delivery Bases

Provide [Epic-Base Names](#epic-base-names) after preparation, or [Failure](#failure) when preparation cannot complete.

### Publish Missing Branch

One epic base, [initiative branch](#initiative-branches) or [tooling branch](#tooling-branch) present on origin, published from its source branch where origin lacks it.

#### 1. Find Destination Branch

[Find Remote Branch](#find-remote-branch) in the [project checkout](#project-checkout) with the [new branch](#new-branch); stop on failure.

#### 2. Publish Missing Destination

- Keep a destination the listing names as it stands.
- For a [Missing Destination](#missing-destination):
  - [Fetch Remote Branch](#fetch-remote-branch) in the project checkout with the [source branch](#source-branch); stop on failure.
  - After a successful fetch, publish the delivery branch in the project checkout with that source, the new branch and any required [Prerequisite Evidence](#prerequisite-evidence).

Create a remote epic base, initiative branch or tooling branch from the fetched source branch and provide [Branch Result](#branch-result) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [new branch](#new-branch).

`git push origin 'origin/[<source-branch>](#source-branch):refs/heads/[<new-branch>](#new-branch)'`

- Run in the [Project Checkout](#project-checkout).
- Require [Missing Destination](#missing-destination) before executing the command, and [Prerequisite Evidence](#prerequisite-evidence) for an epic base.

#### 3. Provide Published Branch

Provide [Branch Result](#branch-result) with the kept or published branch, or [Failure](#failure).

### Declare Long-Lived Branches

The long-lived branches of a repository a plan delivers to, declared where the repository does not name them.

#### 1. Read Declared Names

- [Find Remote Branch](#find-remote-branch) in the [project checkout](#project-checkout) with the [tooling branch](#tooling-branch); stop on failure.
- Where origin holds it, [Fetch Remote Branch](#fetch-remote-branch) in the project checkout with it; stop on failure. Then [List Long-Lived Branches](#list-long-lived-branches) with `--project` set to the checkout.
- Names that hold each of the [Changed Branches](#changed-branches) are provided as they stand, and nothing is asked.

#### 2. Confirm Proposed Names

- For names that are unevaluable or lack a changed branch, report their source and what is missing.
- Propose the names already declared, the repository's default branch and the changed branches, meeting [Branches](#branches), and ask the user to confirm or change that list, saying that the confirmed list is committed to the tooling branch on origin.
- Without that confirmation, publish nothing and provide [Failure](#failure).

#### 3. Publish Confirmed Names

[Publish Declaration](#publish-declaration) in the project checkout with the confirmed names as [Branches](#branches) states them; stop on failure. Then List Long-Lived Branches again.

#### 4. Provide Declared Names

Provide [Branch Names](#branch-names), or [Failure](#failure).

### Publish Declaration

One declaration the user confirmed, held by the [tooling branch](#tooling-branch) on origin.

#### 1. Find Tooling Branch

- [Find Remote Branch](#find-remote-branch) in the [project checkout](#project-checkout) with the tooling branch; stop on failure.
- Where origin holds none, ask the user to confirm that it is created from the repository's default branch:
  - Without that confirmation, create nothing and provide [Failure](#failure).
  - Once confirmed, [Publish Missing Branch](#publish-missing-branch) in the project checkout with the default branch as [source branch](#source-branch) and the tooling branch as [new branch](#new-branch); stop on failure.

#### 2. Commit Declaration File

[Fetch Remote Branch](#fetch-remote-branch) in the project checkout with the tooling branch, write the [Declaration Body](#declaration-body), then Put Declaration File.

Commit one declaration file to the tooling branch on origin and provide [Branch Result](#branch-result) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [owner](#repository), [declaration path](#declaration), [declaration body file](#declaration-body).

`gh api --method PUT 'repos/[<owner>](#repository)/[<repo>](#repository)/contents/[<declaration-path>](#declaration)' --input '[<declaration-body-file>](#declaration-body)' --jq .commit.sha`

- The commit is made on origin, so no checkout of the tooling branch is needed and none is changed.
- GitHub refuses a write to a file the body does not name the current blob of, so a declaration made meanwhile stands. A refusal is a [Failure](#failure).

#### 3. Provide Published Declaration

Fetch Remote Branch again with the tooling branch, so its next reading holds the declaration, and provide [Branch Result](#branch-result) with the commit, or [Failure](#failure).

### Update Initiative Branch

The current long-lived branch merged into an initiative branch.

#### 1. Resolve Initiative Branch

Take the long-lived branch the supplied [Initiative Branch Name](#initiative-branch-name) integrates from the [initiative record](#initiative-record), and the initiative branch checkout's path from that name, meeting [Initiative Branches](#initiative-branches).

#### 2. Fetch Current Initiative Branch

[Fetch Remote Branch](#fetch-remote-branch) in the [Project Checkout](#project-checkout) with that initiative branch; stop on failure.

#### 3. Prepare Initiative Branch Checkout

- For an absent initiative branch checkout, [Add Branch Worktree](#add-branch-worktree) in the project checkout; stop on failure, which a branch checked out elsewhere returns.
- [Check Clean Checkout](#check-clean-checkout) in the initiative branch checkout, whose own branch is that initiative branch. For any status but a [Clean Checkout](#clean-checkout), leave the checkout as it stands and stop, providing a [Failure](#failure) that names the change, branch state or operation in progress found, which the user clears.
- [Merge Remote Branch](#merge-remote-branch) in the initiative branch checkout with that initiative branch, which brings a checkout kept from an earlier run to the fetched branch; stop on failure, after [Abort Merge](#abort-merge) there for a conflict.

#### 4. Fetch Long-Lived Branch

[Fetch Remote Branch](#fetch-remote-branch) in the initiative branch checkout with its long-lived branch, such as `main`; stop on failure.

#### 5. Merge Long-Lived Branch

- [Merge Remote Branch](#merge-remote-branch) in the initiative branch checkout with the long-lived branch name, such as `main`, to merge `origin/main`.
- On a conflict, [Abort Merge](#abort-merge) in the initiative branch checkout, which leaves its branch at the head it held before the merge, with a clean tree. A conflict stops the update and is reported.

#### 6. Publish Updated Initiative Branch

- After a successful merge:
  - [Push Checked-Out Branch](#push-checked-out-branch) in the initiative branch checkout.

- After the push, provide [Branch Result](#branch-result) with the updated branch, or [Failure](#failure).

### Update Epic Base

The current merge target and each carried base merged into an epic base.

#### 1. Resolve Epic Target

Take the [merge target](#merge-target) from the [initiative record](#initiative-record) and the epic base checkout’s path from [Epic-Base Name](#epic-base-name), meeting [Epic Bases](#epic-bases).

#### 2. Fetch Current Epic Base

[Fetch Remote Branch](#fetch-remote-branch) in the [Project Checkout](#project-checkout) with that epic base; stop on failure.

#### 3. Prepare Epic Base Checkout

- For an absent epic base checkout, [Add Branch Worktree](#add-branch-worktree) in the project checkout; stop on failure, which a base checked out elsewhere returns.
- [Check Clean Checkout](#check-clean-checkout) in the epic base checkout, whose own branch is that epic base. For any status but a [Clean Checkout](#clean-checkout), leave the checkout as it stands and stop, providing a [Failure](#failure) that names the change, branch state or operation in progress found, which the user clears.
- [Merge Remote Branch](#merge-remote-branch) in the epic base checkout with that epic base, which brings a checkout kept from an earlier run to the fetched base; stop on failure, after [Abort Merge](#abort-merge) there for a conflict.

#### 4. Fetch Merge Target

[Fetch Remote Branch](#fetch-remote-branch) in the epic base checkout with the merge target, such as `main` or `i07/main`; stop on failure.

#### 5. Merge Current Target

- [Merge Remote Branch](#merge-remote-branch) in the epic base checkout with the target branch name, such as `main`, to merge `origin/main`.
- On a conflict, [Abort Merge](#abort-merge) in the epic base checkout, which leaves its base at the head it held before the merge, with a clean tree. A conflict stops the update, leaves the pull request open and is reported.

#### 6. Merge Carried Bases

- For each of the base's [Carried Bases](#carried-bases), which the epic's [Prerequisite Records](epic.md#prerequisite-records) give, the epic furthest back in the chain first:
  - [Fetch Remote Branch](#fetch-remote-branch) in the epic base checkout with that carried base, such as `i07/e00/main`; stop on failure.
  - [Merge Remote Branch](#merge-remote-branch) in the epic base checkout with its name.
  - On a conflict, [Abort Merge](#abort-merge) in the epic base checkout. A conflict stops the update before the push, leaves the pull request open and is reported.

#### 7. Publish Updated Epic Base

- After every merge succeeds:
  - [Push Checked-Out Branch](#push-checked-out-branch) in the epic base checkout.

- After the push, provide [Branch Result](#branch-result) with the updated branch, or [Failure](#failure).

### Update Task Branch

The current base merged into a unit's task branch.

#### 1. Fetch Current Task Base

[Fetch Remote Branch](#fetch-remote-branch) in the [unit checkout](#unit-checkout) with [Base Branch](#base-branch), such as `i07/e00/main`.

#### 2. Stop on Fetch Failure

Stop on failure.

#### 3. Merge Current Task Base

- [Merge Remote Branch](#merge-remote-branch) in the unit checkout with the base name, such as `i07/e00/main`, to merge `origin/i07/e00/main`.
- On a conflict, [Abort Merge](#abort-merge) in the unit checkout, which leaves the task branch at the head it held before the merge, with the work it held. A conflict stops the update, leaves the pull request open and is reported.

#### 4. Publish Updated Task Branch

- After a successful merge:
  - Push Task Branch in the unit checkout with [Task Branch](#task-branch) as destination.

Push the head of the checkout it runs in to its named remote task branch and provide [Branch Result](#branch-result) to the requester, or [Failure](#failure) if the operation fails.

`git push origin 'HEAD:refs/heads/[<task-branch>](#task-branch)'`

- Run in the [Unit Checkout](#unit-checkout).
- Require [Successful Merge](#successful-merge) before executing the command.

- After the push, provide [Branch Result](#branch-result) with the updated branch, or [Failure](#failure).

### Create Pull Request Worktree

The detached worktree where the graph reads the reviewed change.

#### 1. Fetch Verified Review Head

Fetch Review Head in the [project checkout](#project-checkout) of the repository the pull request changes, passing its number; stop on failure.

Fetch one pull request head into FETCH_HEAD and provide [Checkout Commit](#checkout-commit) to the requester, or [Failure](#failure) if the operation fails.

Run in the [Project Checkout](#project-checkout).

Command values follow [pull request number](#pull-request-number).

`git fetch origin pull/[<pull-request-number>](#pull-request-number)/head`

#### 2. Resolve Fetched Review Commit

[Read Checkout Revision](#read-checkout-revision) on the project checkout for `FETCH_HEAD`.

#### 3. Check Verified Head

If the fetched commit differs from [Verified Head](#verified-head), provide a changed-head finding before creating a worktree.

#### 4. Place Review Worktree

Take the worktree path from the [pull request number](#pull-request-number), meeting [Review Worktrees](#review-worktrees).

#### 5. Check Existing Review Worktree

- If that worktree already exists:
  - [Read Checkout Revision](#read-checkout-revision) in that review checkout for `HEAD`.
  - Read Checkout Status there.

Report branch or detached-HEAD state and tracked and untracked changes in one checkout and provide [Checkout Status](#checkout-status) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [checkout](#checkout).

`git -C '[<checkout>](#checkout)' status --porcelain --branch`

- For an existing worktree, reuse it only at the verified head and when its status reports detached HEAD with no tracked or untracked changes.
- Otherwise retain it and select an unused path suffixed with the verified commit.

#### 6. Add Detached Review Worktree

For an unused path, Add Review Worktree in the project checkout with that path and the verified commit.

Create a detached worktree at the fetched review head and provide [Worktree Result](#worktree-result) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [worktree path](#worktree-path), [head commit](#verified-head).

`git worktree add --detach '[<worktree-path>](#worktree-path)' [<head-commit>](#verified-head)`

- Run in the [Project Checkout](#project-checkout).

- The path resolves against the directory the command runs in, so supply it as [Review Worktrees](#review-worktrees) anchors it rather than relative to a linked worktree.

#### 7. Confirm Review Checkout Head

[Read Checkout Revision](#read-checkout-revision) in the selected review checkout for `HEAD` to confirm its commit.

#### 8. Provide Review Checkout

Provide [Worktree Result](#worktree-result) with the selected detached worktree path and head, or [Failure](#failure) with the discrepancy before measuring.

### Read Delivery Branches

The configured long-lived branches and existing epic bases.

#### 1. Fetch Tooling Branch

[Fetch Remote Branch](#fetch-remote-branch) in the [project checkout](#project-checkout) with the [tooling branch](#tooling-branch); stop on failure.

#### 2. Read Declared Branch Names

[List Long-Lived Branches](#list-long-lived-branches) with the supplied [checkout](#project-checkout), retaining unevaluable names with their source.

#### 3. List Current Epic Bases

[List Epic Bases](#list-epic-bases) in the project checkout for [Epic Identity](#epic-identity).

#### 4. Provide Delivery Branches

Provide [Branch Names](#branch-names) and [Epic-Base Names](#epic-base-names), or [Failure](#failure) with any missing configuration.

### List Epic Bases

Print one epic's base branch names with one name per line and provide [Epic-Base Names](#epic-base-names) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [epic branch prefix](#epic-identity).

`git ls-remote --heads origin 'refs/heads/[<epic-branch-prefix>](#epic-identity)/*' | cut -f2 | sed 's|refs/heads/||'`

- Run in the [Project Checkout](#project-checkout).

- A base is `<epic-branch-prefix>/<name>` whose `<name>` is a [long-lived branch](#branches), named as [Epic Bases](#epic-bases) states.
- The prefix has the form `i<initiative-number>/e<epic-number>`. **Example:** `i07/e00`; a corresponding base is `i07/e00/main`.

### Find Remote Branch

Print one branch's name when origin holds it, and nothing when it does not, and provide [Remote Branch](#remote-branch) to the requester, or [Failure](#failure) if the operation fails.

`git ls-remote --heads origin 'refs/heads/[<branch>](#remote-branch)' | cut -f2 | sed 's|refs/heads/||'`

- Run in the [Project Checkout](#project-checkout).

### List Long-Lived Branches

Print the long-lived branch names with one name per line and provide [Branch Names](#branch-names) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [workspace](#workspace), [checkout](#project-checkout).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/sync.py --names --project '[<checkout>](#project-checkout)'`

- The names are the ones [Branches](#branches) declares. Standard error carries their source: the configuration path, the commit and the repository.
- An absent, empty or unreadable statement, or a tooling branch resolving to no commit, prints `unevaluable:` with the source and why, and exits 1.

### Fetch Remote Branch

Fetch one source branch from origin and provide [Branch Result](#branch-result) to the requester, or [Failure](#failure) if the operation fails.

Run in the [Checkout](#checkout).

Command values follow [source branch](#source-branch).

`git fetch origin '[<source-branch>](#source-branch)'`

### Merge Remote Branch

Merge one fetched remote branch into the branch of the checkout it runs in and provide [Branch Result](#branch-result) to the requester, or [Failure](#failure) if the operation fails.

Run in the [Checkout](#checkout).

Command values follow [source branch](#source-branch).

`git merge --no-edit 'origin/[<source-branch>](#source-branch)'`

- Every worktree of a repository shares one stash list, so a delivery session that stashes names its entry with a message no other session's entry carries, and acts on that entry alone.

- **Found.**
  An entry is found by its message, never by its position in the list.
- **Restored.**
  An entry is restored with `git stash apply` on that entry's commit, never with a bare `git stash pop`, which takes whichever entry tops the list.
- **Dropped.**
  The session that made an entry drops it once restored, by the `stash@{<n>}` reference its message holds at that moment, since `git stash drop` takes no bare commit.
- eg `git stash push -m "i11/e10/w29 before base merge"`, then `git stash list --format='%H %gd %s'` to find the entry, `git stash apply <entry-commit>`, and `git stash drop "stash@{<n>}"`.

### Abort Merge

End the conflicted merge in the checkout it runs in, returning its branch to the head and the tree it held before the merge, and provide [Branch Result](#branch-result) to the requester, or [Failure](#failure) if the operation fails.

Run in the [Checkout](#checkout).

`git merge --abort`

### Check Clean Checkout

Report the branch, each tracked and untracked change and any merge, rebase or other operation in progress of the checkout it runs in and provide [Checkout Status](#checkout-status) to the requester, or [Failure](#failure) if the operation fails.

Run in the [Checkout](#checkout).

`LC_ALL=C git -c status.short=false status --untracked-files=all`

- A [Clean Checkout](#clean-checkout) opens with `On branch` and the checkout's own branch, reads `nothing to commit, working tree clean` and names no merge or other operation in progress.
- A merge in progress reads `You have unmerged paths` or `All conflicts fixed but you are still merging`, whatever its tree holds.
- The command pins git's untranslated long form, whatever the user's locale and `status.short` hold.

### Push Checked-Out Branch

Push the branch checked out where it runs to its configured upstream and provide [Branch Result](#branch-result) to the requester, or [Failure](#failure) if the operation fails.

`git push`

- Run in the [Checkout](#checkout).
- Require [Successful Merge](#successful-merge) before executing the command.

### Check Task Worktree

Validate one retained task checkout without changing its files or branch and provide [Verified Task Worktree](#verified-task-worktree), or [Failure](#failure) if validation fails.

Command values follow [workspace](#workspace), [project checkout](#project-checkout), [unit worktree](#worktree-path), [task branch](#task-branch), [preparation head](#preparation-head).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/delivery-branches.py --project '[<project-checkout>](#project-checkout)' --worktree '[<unit-worktree>](#worktree-path)' --branch '[<task-branch>](#task-branch)' --head '[<preparation-head>](#preparation-head)'`

- The checkout must meet [Prepared Task Worktrees](#prepared-task-worktrees). A mismatch retains its files and branch and blocks reuse.
- A relative worktree path resolves against the project checkout that created it.

### Add Task Worktree

Create a task branch and worktree at the fetched base and provide [Worktree Result](#worktree-result) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [worktree path](#worktree-path), [task branch](#task-branch), [base](#base-branch).

`git worktree add '[<worktree-path>](#worktree-path)' -b '[<task-branch>](#task-branch)' 'origin/[<base>](#base-branch)'`

- Run in the [Project Checkout](#project-checkout).
- Require [Prerequisite Evidence](#prerequisite-evidence) before executing the command.

- The path resolves against the directory the command runs in, so supply it as [Task Branches](#task-branches) anchors it rather than relative to a linked worktree.

### Add Branch Worktree

Create the worktree for an existing epic base or initiative branch and provide [Worktree Result](#worktree-result) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [worktree path](#worktree-path), [branch](#worktree-branch).

`git worktree add '[<worktree-path>](#worktree-path)' '[<branch>](#worktree-branch)'`

- Run in the [Project Checkout](#project-checkout).

- The path resolves against the directory the command runs in, so supply it as [Epic Bases](#epic-bases) or [Initiative Branches](#initiative-branches) anchors it rather than relative to a linked worktree.

### Fetch Branch Protection

Save the target branch protection response and provide [Target Requirements](#target-requirements) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [owner](#repository), [target branch](#target-branch), [branch protection file](#output-files).

`gh api 'repos/[<owner>](#repository)/[<repo>](#repository)/branches/[<target-branch>](#target-branch)/protection' > '[<branch-protection-file>](#output-files)'`

### Fetch Active Branch Rules

Save every active rule for the target branch and provide [Target Requirements](#target-requirements) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [owner](#repository), [target branch](#target-branch), [branch rules file](#output-files).

`gh api --paginate 'repos/[<owner>](#repository)/[<repo>](#repository)/rules/branches/[<target-branch>](#target-branch)' > '[<branch-rules-file>](#output-files)'`

### Read Checkout Revision

Resolve one revision to its commit in the selected checkout and provide [Checkout Commit](#checkout-commit) to the requester, or [Failure](#failure) if the operation fails.

Command values follow [checkout](#checkout), [revision](#revision).

`git -C '[<checkout>](#checkout)' rev-parse '[<revision>](#revision)^{commit}'`

## Fields

### Tooling Branch

The branch whose `config/` folder holds every declaration a project makes to this skill: `workspace`. Every run reading a declaration reads it at one revision, the tooling branch's remote head `origin/workspace`, in the repository its checkout locates, whatever branch it evaluates. Which worktree the checkout is, what its working files hold and what any other branch carries choose nothing.

- Fetch `workspace` before the read, so its remote head is current.
- `tooling.py` reads each declaration at that revision.
- eg [Branches](#branches), [Required Criteria](epic-issue-body.md#required-criteria) and [Auto-Close Setting](issue.md#auto-close-setting).

### Branches

The project's long-lived branch names, declared in `config/branches` on its [tooling branch](#tooling-branch), one name per line.

- The [planning-records branch](#planning-records-branch), an epic base, an initiative branch and a task branch are not among them.
- Epic bases, initiative branches, review pull requests, task targets and hot-fix targets are evaluated against those names. An epic base, an initiative branch, and the long-lived branch either is cut from, need not carry the statement.

- eg `docker`, `main`, `workflows` and `workspace` in workflow-server's `config/branches`.

### Declaration

The path under `config/` and the exact content of one declaration the user confirmed, as the field that owns it states.

- eg `config/auto-close` holding `disabled`.

### Declaration Body

The local JSON file a declaration is committed from:

- `message`, the commit message, and `branch`, the [tooling branch](#tooling-branch).
- `content`, the base64 text of the whole file, ending in a newline.
- `sha`, for a file the tooling branch already holds, the blob it holds there.

### Planning-Records Branch

The [planning-records branch](../configuration.md#planning-records) takes direct pushes and is never reviewed.

- A change to it, a planning record or a file a work item declares on it, is committed in the engineering worktree and pushed.
- It has no epic base, task pull request or review pull request, so an epic's review pull requests cover its other long-lived branches alone.
- A unit changing that branch alone opens no pull request: its rows link the pushed commit, which delivers them.
- The task session pushes these files itself, and the remote's notice that the push bypassed a branch rule is its expected result.

### Epic Bases

The epic's base-branch collection, one branch per changed long-lived branch.

- Each long-lived branch an epic changes, other than the [planning-records branch](#planning-records-branch), which takes direct pushes, has a base branch, named for the initiative, the epic and that branch, and rooted in its [merge target](#merge-target). It is created once the epic meets [Epic Start](epic.md#epic-start).
- eg `i07/e00/main` for an epic base cut from `main`, or from `i07/main` where the initiative declares that branch.
- The base's last segment is its long-lived branch, whose merge target it merges and is merged into.
- A base holds each of its [Prerequisite Heads](#prerequisite-heads).
- Each base is worked in one worktree, named by the base under the [worktree directory](#worktree-directory).
- eg `i07/e00/main` merges `main` and is checked out at `.worktrees/i07/e00/main`.
- Every pull request delivering the epic's tasks targets that epic base.
- Each base merges into its merge target through its epic review pull request. When the epic counts as delivered is [Delivered Epic](epic.md#delivered-epic). Another epic still incomplete holds no base back unless its review is one of this one's [Awaited Reviews](pull-request.md#awaited-reviews).

### Carried Bases

The unmerged bases of other epics an epic base holds: those of its epic's [Awaited Reviews](pull-request.md#awaited-reviews) for the same long-lived branch in the same repository. eg `i07/e01/main` carries `i07/e00/main` until E00's review merges.

- A change to a carried base is merged into each base carrying it, by [Update Epic Base](#update-epic-base).
- An epic carries none once every epic it is built on has merged, and takes their work from its merge target.
- `initiative_branch.carried` implements it.

### Held Work

When a branch holds the work a merged pull request carried: its head at the merge, or the commit its merge made, which is all a squash merge leaves, is an ancestor of the branch as the remote holds it. An open pull request's work is held by its head alone. `board.holds` implements it.

### Prerequisite Heads

The commits an epic base must hold before a task starts on it, where [Epic Start](epic.md#epic-start) lets an unmerged prerequisite start the epic: the head of each of its [Carried Bases](#carried-bases) reached through the prerequisites initiative rows name, and the base each merged one had for the same long-lived branch in the same repository, held as [Held Work](#held-work) states. A prerequisite can take a change and merge between two updates of the base, which leaves the base without it until the next. `deliver.uncarried` checks them. A carried base only a task row names adds none, since [Task Start](epic.md#task-start) asks for the task's own output.

### Initiative Branches

An initiative's optional integration branch for one long-lived branch, through which its whole work reaches that branch in one merge. Its declaration, name and validity are [Initiative Branch](initiative-issue-body.md#initiative-branch).

- It lives in each repository where the initiative's epics change that long-lived branch. Each such repository holds its own, cut from that long-lived branch, and its own [initiative review](pull-request.md#initiative-review) into it.
- An initiative declaring none has no initiative branch, and its epic bases merge into their long-lived branches.
- Each of its epic bases for that long-lived branch is cut from it, and its epic review pull request targets it.
- Each repository's initiative review merges it into its long-lived branch; when that review opens is the [Unmerged](initiative.md#delivery-findings) finding, and when the initiative completes is [Delivery State](initiative.md#delivery-state).
- Epic review pull requests and its initiative review change it, and it takes its long-lived branch by a merge.
- That merge is worked in one worktree, named by the branch under the [worktree directory](#worktree-directory).
- eg `i07/main` merges `main` and is checked out at `.worktrees/i07/main`.
- `initiative_branch.repositories` gives the repositories an initiative changes.

### Merge Target

The branch an epic base is cut from and merges into: the [initiative branch](#initiative-branches) the [initiative record](#initiative-record)'s `Branch:` lines name for the base's long-lived branch, its last segment, or that long-lived branch while they name none. The base's name alone does not give it. `initiative_branch.merge_target` implements it. eg `main`, or `i07/main`

- A base has merged once it has merged into its merge target, through its epic review pull request, or into its long-lived branch, whatever its merge target.

### Review Worktrees

The detached checkout path for a reviewed pull request, named by its repository-local number under the `pr` folder of the [worktree directory](#worktree-directory).

- eg `.worktrees/pr/950` for pull request 950.

### Task Branches

A collection of task-branch, base-branch and worktree-path triples for the unit. Each task branch is cut from the epic base for the long-lived branch the unit changes, named for its initiative, epic and first task in lowercase separated by slashes, and hyphenated with a slug of at most four words from its Description when one exists: `i01/e02/w04-write-defaults`. The unit's pull request is opened from this branch into that base.

- **Changed branches.**
  A unit changes the long-lived branches named in its rows' [File Inventories](work-item.md#file-inventory). A unit of an epic with one base changes that base for files on branches other than the [planning-records branch](#planning-records-branch). Files on the planning-records branch are pushed directly.
- **Unplanned rows.**
  A free row linking no work item is unplanned: its session writes the work item after dispatch. Its unit changes every epic base, and the session opens a pull request only from each branch its work changes.
- **Several long-lived branches.**
  A unit whose rows name more than one long-lived branch takes one task branch per epic base it changes, cut from that base, since the bases share no history. Each is the unit's branch with the base's long-lived branch as its last slug word, and opens its own pull request into its own base.
- eg `i01/e02/w04-write-defaults-main` from `i01/e02/main` and `i01/e02/w04-write-defaults-workflows` from `i01/e02/workflows` for a unit changing `main` and `workflows`.
- **Hot-fix.**
  A hot-fix works on the branch its [Branch](hotfix.md#branch) names.

Each worktree is named by its branch under the [worktree directory](#worktree-directory).

### Worktree Directory

The folder holding every worktree the skill places: `.worktrees` at the root of the repository's main working tree. `deliver.WORKTREES` names it.

### Prepared Task Worktrees

A retained task worktree is registered to the project repository, on its recorded task branch and full preparation head, with no tracked or untracked changes.

### Preparation Head

The full commit recorded immediately after the task checkout is created.

### Verified Task Worktree

The validated repository registration, worktree path, task branch and preparation head, with clean tracked and untracked state.

### Epic Identity

The initiative and epic identifier, with an epic branch prefix of `i<initiative-number>/e<epic-number>`. eg `i07/e00`

### Changed Branches

The long-lived branches the unit changes or, for a plan, those its rows change in the repository, other than the [planning-records branch](#planning-records-branch).

### Prerequisite Evidence

The caller’s confirmed evidence that each prerequisite epic lets the epic start, as [Epic Start](epic.md#epic-start) states, with the epic's [Carried Bases](#carried-bases), and, for a merge target that is an [initiative branch](#initiative-branches), the [Branch Result](#branch-result) naming that branch published in the repository.

### Source Branch

The source branch name without the `origin/` prefix.

### Initiative Record

The supplied current issue JSON of the epic's initiative, as [Initiative Record](initiative.md#initiative-record) defines it.

### Epic-Base Name

The full epic-base branch name. eg `i07/e00/main`

### Initiative Branch Name

The full initiative branch name. eg `i07/main`

### Worktree Branch

The existing epic base or initiative branch a worktree is created for. eg `i07/e00/main`, `i07/main`

### New Branch

The full name of the epic base, initiative branch or [tooling branch](#tooling-branch) a publication creates. eg `i07/e00/main`, `i07/main`

### Task Branch

The destination task branch name. eg `i07/e00/w01-queue-plan`

### Base Branch

The fetched base from which the task branch is rooted. eg `i07/e00/main`

### Worktree Path

The caller-composed lasting path, resolved against the checkout running the command and placed under the [worktree directory](#worktree-directory). eg `.worktrees/i07/e00/w01-queue-plan`

### Pull Request Number

The repository-local pull request number. eg `950`

### Verified Head

The literal verified head commit used to read a reviewed change.

### Target Branch

The long-lived or initiative target branch whose current protection and active rules govern readiness. eg `main`

### Output Files

Destination paths for the requested protection and active-rule responses. eg `branch-protection-file: protection.json`, `branch-rules-file: branch-rules.json`

### Branch Names

The configured long-lived names, with the configuration path, commit and repository identifying their source on standard error.

### Epic-Base Names

The full existing epic-base names, one per line.

### Branch Result

The created, fetched, merged or published branch and successful command result.

### Worktree Result

The selected checkout path, branch or detached head, and base where applicable.

### Target Requirements

The complete branch-protection and active-rule responses.

### Checkout Commit

The commit a selected checkout’s revision resolves to.

### Checkout Status

Branch or detached-HEAD state, all tracked and untracked changes, and a merge or other operation in progress where the status names one.

### Workspace

The checkout holding the installed skill, its scripts and tests.

### Repository

The owner and repository addressed by the operation, written as `owner/repo`.

### Project Checkout

The project repository checkout supplied for branch and delivery reads or writes.

### Unit Checkout

The task branch checkout supplied for this unit.

### Checkout

The supplied repository checkout in which a git operation acts; callers name the project, initiative branch, epic base, unit or review checkout for that call.

### Revision

The fetched commit or revision evaluated by the run. eg `origin/i07/e00/main`

### Failure

The operation and error, discrepancy or missing evidence that prevents a verified result.

### Missing Destination

A destination branch origin lacks: a listing of origin's heads, run in the [project checkout](#project-checkout), names no branch of its name. A failed listing evidences nothing, and a destination the listing names exists.

### Remote Branch

The full name of one branch looked up on origin, and the listing's output: that name when origin holds it, empty when it does not. eg `i07/main`

### Clean Checkout

A checkout on its own branch whose [Checkout Status](#checkout-status) holds no tracked or untracked change and no merge or other operation in progress. A detached head, another branch and a stopped rebase are each not clean.

### Successful Merge

The successful result of merging the fetched source into the checked-out branch.

## Guidance

### Initiative Branch Choice

The recommended branch decision for an initiative's body. A long-lived branch whose epics' work must reach it together, in one merge, takes an [initiative branch](#initiative-branches); one where each epic's work stands on its own as it merges takes none.

### Producer Outputs

When an output a task row of another epic delivered is available to the row naming it, which [Task Start](epic.md#task-start) asks for. `board.Outputs` and `board.Board.integrated` implement it.

- **The output.**
  Each merged pull request the producer row links carries its merge commit, on the long-lived branch its base names. Each commit the row links is an output on the [planning-records branch](../configuration.md#planning-records), which takes direct pushes and has no epic base.
- **Available.**
  A linked commit is an ancestor of the remote planning-records branch. A product output is an ancestor of the consumer epic's base on its branch, as the remote holds it at the evaluated commit, or, while the consumer has no base there, of the initiative branch its [initiative record](#initiative-record) declares for that long-lived branch, else of the long-lived branch itself. A pull-request output another repository holds is available once it has reached its long-lived branch or, for a consumer of the producer's initiative, the [initiative branch](#initiative-branches) that initiative declares for it: delivered there, or carried there by an integration pull request merged after it. An output carried into a declared initiative branch reaches the long-lived branch once that repository's initiative review merges after it.
- **Carried on.**
  Once the epic review or initiative review carrying a product output has merged after it, a branch that holds that review, as [Held Work](#held-work) states, holds the output too, and the output is available where the consumer's branch does. Neither the branch nor the checkout need hold the output's own commit.
- **Not available.**
  A merge into the producer's own base alone, while the consumer's base does not carry it, a merge into a ref that is neither an epic base, an [initiative branch](#initiative-branches) nor a long-lived branch, such as a task branch, an output recording no merge commit, a commit the checkout holds neither itself nor a merge carrying it, a planning commit absent from the remote planning-records branch, and a consumer product base moved to a commit without the output each leave the row waiting.
- **Not gates.**
  The producer epic's other rows and its closure.
- **Record.**
  Each reading names the producer row, the delivery, the output commit, the consumer revision and commit, the answer, and the review that carried the output where its merge is what the branch holds. The integration, review and human-approval gates on each epic stand apart from it.
- eg `#944 W02: E00:W01 #9 3f2a1c0d9b1e available at origin/i07/e01/main 8c4d2e7a1f30`.
