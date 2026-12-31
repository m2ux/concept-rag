# Issue

A tracker issue: its identity, saved body, metadata, discussion and closure state. The caller supplies the populated body and the delivery decision.

## Operations

### Read Tracker Issue

The current issue, its saved body and discussion.

#### 1. Select Issue Response

[Fetch Tracker Issue](#fetch-tracker-issue) for the complete JSON, or Fetch Issue Body for its body.

Save an issue's body alone and provide [Issue Body](#issue-body) to the requester.

Run in the repository checkout.

Command values follow [owner](#repository), [issue number](#identity), [output body file](#output-files).

`gh api repos/[<owner>](#repository)/[<repo>](#repository)/issues/[<issue-number>](#identity) --jq .body > '[<output-body-file>](#output-files)'`

#### 2. Read Requested Discussion

Fetch Issue Comments when [Discussion Selection](#discussion-selection) requires the discussion.

Print an issue's comments and provide [Discussion](#discussion) to the requester.

Run in the repository checkout.

Command values follow [owner](#repository), [issue number](#identity).

`gh api --paginate repos/[<owner>](#repository)/[<repo>](#repository)/issues/[<issue-number>](#identity)/comments`

#### 3. Provide Read Tracker Issue

Provide [Issue Record](#issue-record) or [Issue Body](#issue-body) as requested, with [Discussion](#discussion) when selected.

### Save Tracker Issue

One populated body and its metadata, written to the tracker.

#### 1. Take Supplied Changes

Take [Issue Changes](#issue-changes) for [Identity](#identity) in [Repository](#repository), preserving each field the requester does not change for an existing issue.

#### 2. Check Assigned Labels

Check the assignments against [Label Names](#label-names); provide a missing-label result for any unavailable name.

#### 3. Create New Issue

For a new issue, Create Tracker Issue with the body's file, title and labels.

Create an issue from a body file with its title and labels, print its number, and provide [Identity](#identity) to the requester.

Command values follow [owner](#repository), [title](#issue-changes), [label](#label-names).

`gh api --method POST repos/[<owner>](#repository)/[<repo>](#repository)/issues -f title='[<title>](#issue-changes)' -F 'body=@[<body-file>](#issue-changes)' -f 'labels[]=[<label>](#label-names)' --jq .number`

- Run in the repository checkout.

- Repeat `-f 'labels[]=<label>'` for each supplied label.

#### 4. Change Existing Fields

For an existing issue, Patch Issue Body, Retitle Tracker Issue, Add Issue Labels, Remove Issue Label or Add Issue Assignee for the fields being changed.

**Patch Issue Body.**  Replace an issue's body from a file, unless its body changed after the change was read, and provide [Identity](#identity) to the requester.

Command values follow [workspace](#workspace), [owner](#repository), [body file](#issue-changes), [read record](#issue-changes).

`cd "[<workspace>](#workspace)" && python3 skills/work-planner/scripts/patch-body.py --issue [<owner>](#repository)/[<repo>](#repository)#[<issue-number>](#identity) --read '[<read-record>](#issue-changes)' --body '[<body-file>](#issue-changes)'`

- Require [Authenticated Access](#authenticated-access) before executing the command. The script calls `gh` itself, so the command runs outside `sbx`.
- Exit 0 prints the issue number once the body is written.
- Exit 1 with `changed:` writes nothing: the issue holds a body other than the one the change was derived from. Read the issue again, derive the change again from what it holds, and repeat the save.
- Exit 1 with `failed:` writes nothing and names the step and its error: an absent body file, a record that is unreadable or of another issue, or the tracker's error.

**Retitle Tracker Issue.**  Replace an issue's title and provide [Content](#content) to the requester.

Run in the repository checkout.

`gh api --method PATCH repos/[<owner>](#repository)/[<repo>](#repository)/issues/[<issue-number>](#identity) -f title='[<title>](#issue-changes)' --jq .title`

**Add Issue Labels.**  Add labels to an issue and provide [Label Names](#label-names) to the requester.

`gh api --method POST repos/[<owner>](#repository)/[<repo>](#repository)/issues/[<issue-number>](#identity)/labels -f 'labels[]=[<label>](#label-names)' --jq '.[].name'`

- Run in the repository checkout.

- Repeat `-f 'labels[]=<label>'` for each supplied label.

**Remove Issue Label.**  Remove one label from an issue and provide [Label Names](#label-names) to the requester.

Run in the repository checkout.

`gh api --method DELETE 'repos/[<owner>](#repository)/[<repo>](#repository)/issues/[<issue-number>](#identity)/labels/[<label>](#label-names)' --jq '.[].name'`

**Add Issue Assignee.**  Assign a login to an issue and provide [Assignee](#assignee) to the requester.

Run in the repository checkout.

`gh api --method POST repos/[<owner>](#repository)/[<repo>](#repository)/issues/[<issue-number>](#identity)/assignees -f 'assignees[]=[<login>](#assignee)' --jq '.assignees[].login'`

#### 5. Publish Required Comment

[Comment on Issue](#comment-on-issue) with [Comment](#comment) when the requester requires an answer, using the issue number and supplied text or file.

#### 6. Read Saved Issue

[Fetch Tracker Issue](#fetch-tracker-issue).

#### 7. Compare Saved Fields

Compare the saved fields with the intended body and metadata.

#### 8. Provide Save Tracker Issue

Provide [Issue Record](#issue-record) after the saved fields match the intended body and metadata.

### Comment on Issue

The supplied discussion text saved on one issue.

#### 1. Prepare Feedback Reply

When replying to feedback already folded into the body, compose a precise, factual reply addressing each point and mentioning the reviewer, with no thanks or filler. Name what the body now says, by criterion id where one carries it, or the issue that takes the point.

#### 2. Publish Supplied Comment

- Publish [Comment](#comment) on [Identity](#identity) in [Repository](#repository):
  - For a one-line comment, Post Inline Comment with the exact text.
  - For a longer comment, Post Comment File with the complete file.

**Post Inline Comment.**  Post one line of exact comment text, capture its URL, and provide [Comment](#comment) to the requester.

Run in the repository checkout.

`gh api --method POST repos/[<owner>](#repository)/[<repo>](#repository)/issues/[<issue-number>](#identity)/comments -f body='[<comment-text>](#comment)' --jq .html_url`

**Post Comment File.**  Post a complete comment file, capture its URL, and provide [Comment](#comment) to the requester.

Run in the repository checkout.

`gh api --method POST repos/[<owner>](#repository)/[<repo>](#repository)/issues/[<issue-number>](#identity)/comments -F 'body=@[<comment-file>](#comment)' --jq .html_url`

#### 3. Provide Comment URL

Provide the saved [comment](#comment) URL.

### Capture Issue Development

The issue's current content and its Development pull requests, as GitHub exposes them.

#### 1. Fetch Current Issue

[Fetch Tracker Issue](#fetch-tracker-issue) for the selected issue.

#### 2. Read Development Links

[Capture Issue Links](#capture-issue-links) with that file, saving `links-943.json` or the supplied path. An unreadable relation writes no snapshot, which blocks the caller; an empty array means the field was read and is empty.

#### 3. Provide Captured Files

Provide [Issue Record](#issue-record) and [Development Snapshot](#development-snapshot), or the unreadable relation.

### Confirm Repository Auto-Close

Whether the repository auto-closes issues whose linked pull requests merge, as the repository declares it or the user answers.

#### 1. Read Declared Setting

- A setting this session has confirmed for the repository is provided as it stands, and nothing is read or asked.
- [Find Remote Branch](delivery-branches.md#find-remote-branch) in the [project checkout](#project-checkout) with the [tooling branch](delivery-branches.md#tooling-branch); stop on failure.
- Where origin holds it, [Fetch Remote Branch](delivery-branches.md#fetch-remote-branch) in the project checkout with it; stop on failure. Then Read Auto-Close Declaration.
- Where origin holds none, the setting is unconfirmed.

Print the auto-close setting the repository declares and provide [Auto-Close Setting](#auto-close-setting) to the requester.

Command values follow [workspace](#workspace), [project checkout](#project-checkout).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/tooling.py auto-close --project '[<project-checkout>](#project-checkout)'`

- Exit 0 prints `disabled`, with the declaration's source on standard error.
- Exit 1 prints `unconfirmed:` where the repository declares nothing, and `fault:` for a declaration that states anything else, each with its source.

#### 2. Resolve Declared Setting

- Where it is `disabled`, take it as confirmed and ask nothing.
- For a fault, provide a blocker naming the file, commit and repository its source states, and leave the declaration as it stands.
- Where it is unconfirmed:
  - Read the setting for [Repository](#repository) using [Authenticated Access](#authenticated-access) where the API exposes it, and take a read value as the answer.
  - Where no API field carries it, put the setting to the user, saying that the answer disabled is committed to the tooling branch on origin, and take their explicit answer, meeting [Auto-Close Setting](#auto-close-setting).
  - Where the user answers that it is disabled, [Publish Declaration](delivery-branches.md#publish-declaration) in the project checkout with the declaration that field states. A failed publication is reported, and the answer holds for the session.

#### 3. Provide Confirmed Setting

- Provide the confirmed value. An unconfirmed setting is a blocker, and an enabled one leaves the caller to obtain authorization before the repository is reconfigured.

- GitHub's **Auto-close issues with merged linked pull requests** repository setting, which must be disabled before a delivery pull request is linked or merged, so that closure follows the criteria rather than the merge.

- The setting is confirmed per repository; it is not inferred from an issue that stayed open.
- No REST field and no GraphQL field of `gh` 2.46 carries it, so on such a host the user's explicit answer, once declared, is the only source.
- An enabled or unconfirmed setting blocks delivery links and merges until the setting is confirmed disabled. Changing the setting requires the user's explicit authorization.
- The setting gates the links and merges that precede closure; the closure gate takes no input from it.

### Select Tracker Number

The next unused number for one prefixed issue kind in the repository.

#### 1. Read Existing Titles

List Prefixed Titles for the supplied [Repository](#repository) and [Tracker Prefix](#tracker-prefix), covering all issue states.

List titles carrying one kind's prefix letter in all states and provide [Tracker Prefix](#tracker-prefix) to the requester.

Run in the repository checkout.

`gh api --paginate 'repos/[<owner>](#repository)/[<repository>](#repository)/issues?state=all&per_page=100' --jq '.[] | select(.title | test("^\\[[<prefix-letter>](#tracker-prefix)[0-9]{2}\\]")) | .title'`

#### 2. Read Highest Prefix

Read the highest prefix carrying that letter.

#### 3. Confirm Unused Number

Confirm the following number, or `00` when there is no prefix, remains unused before creation.

#### 4. Provide Confirmed Number

Provide the confirmed [Tracker Number](#tracker-number).

### Fetch Tracker Issue

Save one complete issue as JSON for the issue-reading scripts and provide [Issue Record](#issue-record) to the requester.

Command values follow [owner](#repository), [issue number](#identity).

`gh api repos/[<owner>](#repository)/[<repo>](#repository)/issues/[<issue-number>](#identity) > '[<issue-json-file>](#issue-record)'`

- Run in the repository checkout.
- Use [Output Files](#output-files) to select the destination.

### Check Issue Closure

Check the issue's criteria and the state of every pull request its Development field holds and provide [Closure Findings](#closure-findings) to the requester.

Command values follow [workspace](#workspace), [issue json file](#issue-record), [issue links file](#development-snapshot).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/closure.py --issue '[<issue-json-file>](#issue-record)' --development '[<issue-links-file>](#development-snapshot)'`

- The gate reads only those two files, each a field GitHub exposes.
- An issue the snapshot maps to an empty array adds no pull request requirement. An issue the snapshot holds no entry for, a missing or unreadable snapshot, or a snapshot of another repository's issues blocks as missing evidence.
- Exit 0 means the closure gate passes; normal delivery checks must also pass. Exit 1 reports blockers. The command performs no network calls or writes.

### Sweep Closure Evidence

List each closed issue with missing or unticked acceptance criteria or an unmerged Development pull request, include its state reason, and provide [Closure Findings](#closure-findings) to the requester.

Command values follow [workspace](#workspace), [issues json file](#issue-collection), [issue links file](#development-snapshot).

`cd "[<workspace>](#workspace)" && "[<workspace>](#workspace)/scripts/sbx" python3 skills/work-planner/scripts/closure-sweep.py --issues '[<issues-json-file>](#issue-collection)' --issue-links '[<issue-links-file>](#development-snapshot)'`

- The sweep audits every closed issue in the collection, so the collection sets its scope. [Check Issue Closure](#check-issue-closure) to each issue. Open issues and pull requests in the collection are skipped.
- `--issue-links` takes the issue-links file of the collection's repository alone; any other shape, or another repository's file, is refused as unreadable evidence.
- Each line names the issue, its state reason (`completed`, `not_planned`, or `unknown` when none is recorded) and its findings, under one of three labels:
  - `unsupported:` for an issue closed for any reason but `not_planned` whose evidence does not support it.
  - `unevaluable:` for a closed issue the file holds no link list for, which is missing evidence rather than an empty link set.
  - `not planned:` for an issue closed as `not_planned` whose evidence would not support completion; these follow the findings, listed for reference.

- The last line counts each label. Exit 0 means no issue is unsupported or unevaluable. Exit 1 means at least one is, or the evidence is unreadable. The command performs no network calls or writes.

### Close as Not Planned

Close an issue whose work another issue tracks and provide [State](#state) to the requester.

Command values follow [owner](#repository), [issue number](#identity).

`gh api --method PATCH repos/[<owner>](#repository)/[<repo>](#repository)/issues/[<issue-number>](#identity) -f state=closed -f state_reason=not_planned --jq .state`

- Run in the repository checkout.
- Base the transfer pointer on [Transfer Evidence](#transfer-evidence).

### Set Completed State

Close an issue with the completed reason, read its state, and provide [State](#state) to the requester.

Command values follow [owner](#repository), [issue number](#identity).

`gh api --method PATCH repos/[<owner>](#repository)/[<repo>](#repository)/issues/[<issue-number>](#identity) -f state=closed -f state_reason=completed --jq .state`

- Run in the repository checkout.
- Require [Closure Findings](#closure-findings), [Delivery Evidence](#delivery-evidence) before executing the command.

### Capture Issue Links

Write each issue's Development pull requests from the issue end of the relation, keyed by issue number, and provide [Development Snapshot](#development-snapshot) to the requester.

**REST gap:** REST exposes no read of the pull requests an issue's Development field holds.

Command values follow [workspace](#workspace), [issues json file](#issue-collection).

`cd "[<workspace>](#workspace)" && python3 skills/work-planner/scripts/links-by-issue.py --issues '[<issues-json-file>](#issue-collection)' --out '[<issue-links-file>](#development-snapshot)'`

- Run in the repository checkout.
- Require [Authenticated Access](#authenticated-access) before executing the command.
- Use [Output Files](#output-files) to select the destination.

- The snapshot names the repository its issues belong to. Each issue maps to every pull request its Development field holds, open, closed and merged, as repository, number and state, or to an empty array. Pull requests in the collection are skipped.
- Each batch of issues costs one `gh api graphql` call from a generated query file, so the command runs outside `sbx`, where `gh` reaches the tracker.
- A relation is unreadable when any page of it does not arrive whole: the tracker returns no node for its subject, names the subject in an error, or reports a further page it does not supply.
- Exit 0 means every relation was read. Exit 1 names each unreadable relation with the tracker's reason and writes nothing; the caller treats it as a blocker.
- A call the tracker refuses outright, such as a rejected credential, exits 1 with `GraphQL read failed:` and what `gh` reported, and writes nothing.

### Fetch All Issues

Save every issue in the repository and provide [Issue Collection](#issue-collection) to the requester. The scripts skip any pull requests among them.

Command values follow [owner](#repository).

`gh api --paginate "repos/[<owner>](#repository)/[<repo>](#repository)/issues?state=all&per_page=100" > '[<issues-json-file>](#issue-collection)'`

- Run in the repository checkout.
- Use [Output Files](#output-files) to select the destination.

### Fetch Closed Issues

Save every closed issue in the repository and provide [Issue Collection](#issue-collection) to the requester. The scripts skip any pull requests among them.

Command values follow [owner](#repository).

`gh api --paginate "repos/[<owner>](#repository)/[<repo>](#repository)/issues?state=closed&per_page=100" > '[<issues-json-file>](#issue-collection)'`

- Run in the repository checkout.
- Use [Output Files](#output-files) to select the destination.

### Fetch Selected Closed Issues

Save the named closed issues with one issue per line and provide [Issue Collection](#issue-collection) to the requester. Leave out any issue that is open or absent.

Command values follow [owner](#repository), [issue numbers](#audit-selection).

`gh api --paginate "repos/[<owner>](#repository)/[<repo>](#repository)/issues?state=closed&per_page=100" --jq '.[] | select([.number] | inside([[<issue-numbers>](#audit-selection)]))' > '[<issues-json-file>](#issue-collection)'`

- Run in the repository checkout.
- Use [Output Files](#output-files) to select the destination.

### Find Initiative Issue

Find an initiative by its title prefix, print its issue number, and provide [Identity](#identity) and [Tracker Number](#tracker-number) to the requester.

Command values follow [owner](#repository), [initiative prefix](#tracker-prefix).

`gh api --paginate "repos/[<owner>](#repository)/[<repo>](#repository)/issues?state=all&per_page=100" --jq '.[] | select(.pull_request == null) | select(.title | startswith("[<initiative-prefix>](#tracker-prefix)")) | .number'`

- Run in the repository checkout.

- `<initiative-prefix>` includes the initiative id and its enclosing brackets.

## Fields

### Identity

The issue has its repository, number and URL. A new issue has its repository before creation supplies its number and URL. eg `943`

### Content

The saved title, body and labels equal the supplied values.

### Discussion

The issue's comments, in saved order. A saved comment preserves the supplied text.

### State

The issue is open or closed with its recorded completion reason. Completed work satisfies its criteria and delivery checks; transferred work identifies the issue tracking it.

### Auto-Close Setting

The repository's boolean **Auto-close issues with merged linked pull requests** setting, recorded as enabled or disabled with its repository identity and the declaration or answer that confirms it; an unknown value is unconfirmed. [Confirm Repository Auto-Close](#confirm-repository-auto-close) establishes the value and the delivery gate.

- The user's answer that it is disabled is declared in `config/auto-close` on the repository's [tooling branch](delivery-branches.md#tooling-branch), whose whole content is the word `disabled`.
- An enabled setting is not declared, and a repository whose setting is enabled again has its declaration removed.
- `tooling.py` reads the declaration.

### Repository

The tracker repository owner and name. Commands use these supplied values as owner and repo, or repository. eg `m2ux/workflow-server`

### Project Checkout

Any checkout of [Repository](#repository), which locates the declarations its tooling branch holds. Where the host has none, the setting is unconfirmed and the user's answer holds for the session.

### Issue Record

The complete current tracker issue JSON at the supplied local path, carrying its [Identity](#identity), [Content](#content) and [State](#state). Where an operation takes an issue's JSON, a body derived from a record is supplied as that record with its body replaced. eg `issue-943.json`

### Output Files

The supplied local destinations for the requested issue, body, discussion, collection or Development evidence. eg `live-943.md`

### Closure Evidence Paths

The absolute local destinations for the current issue JSON and complete Development snapshot.

### Discussion Selection

Whether the supplied request needs the issue discussion.

### Issue Changes

The supplied complete body file, title and labels for creation, or the selected body, metadata and assignee changes for an existing issue, with an optional comment file. A body change to an existing issue carries the [Issue Record](#issue-record) the body was derived from, as the issue stood when that record was read. A body derived after a save of the issue is derived from the [Issue Record](#issue-record) that save provided, or from one read since. eg `body.md`, `issue-943.json`

### Assignee

The supplied login an existing issue is assigned to, and the issue's assignee logins once saved. eg `m2ux`

### Label Names

The supplied repository label names for creation, addition or removal. An assignment names an existing repository label.

### Comment

The supplied exact comment text, as one line or a complete local file, with the reviewer identity and addressed feedback for a reply. A posted comment also has its saved URL. eg `comment-text: Delivered by #950.`, `comment-file: comment-874.md`

### Delivery Evidence

The normal delivery result supplied by the caller, with its check results, criterion evidence and linked delivery records.

### Transfer Evidence

The supplied destination issue record, its destination reference and accompanying comment file.

### Authenticated Access

Authenticated access to the repository and its issue Development relations.

### Development Snapshot

A complete issue-links file with a `repository` identity and an `issues` object keyed by issue number. Each issue maps to all Development pull requests across repositories and states, or an empty array after a complete empty read. eg `links-943.json`, `{"repository": "owner/repo", "issues": {"943": [{"repo": "owner/repo", "number": 980, "state": "MERGED"}]}}`

### Issue Collection

One supplied tracker issue JSON or a collection of issue records. Pull request entries carry a pull_request field. eg `closed-issues.json`

### Audit Selection

The supplied issue numbers to audit, separated by commas, or the selection of every closed issue in the repository. eg `637, 943, 946`

### Closure Findings

The closure gate verdict or the sweep results, retaining each issue identity, state reason and finding, with execution failures identified. eg `unsupported: owner/repo#943 closed as completed: acceptance criteria are missing or unticked; owner/repo#980 not merged (closed) - Work Title`, `unevaluable: owner/repo#944 closed as completed: Development links not captured - Other Title`, `not planned: owner/repo#945 closed as not_planned: acceptance criteria are missing or unticked - Moved Title`, `1 unsupported, 1 unevaluable, 1 not planned`

### Tracker Prefix

The supplied kind prefix letter, initiative prefix or existing prefixed titles. An initiative prefix includes the initiative id and its enclosing brackets. eg `initiative-prefix: [I08]`, `prefix-letter: I`

### Tracker Number

The resolved two-digit tracker number, or an unresolved identity when lookup fails.

### Workspace

The absolute checkout holding the installed Work Planner scripts and sandbox helper.

### Issue Body

The current issue body as text, saved at the supplied local Markdown path when requested without the surrounding issue record.
