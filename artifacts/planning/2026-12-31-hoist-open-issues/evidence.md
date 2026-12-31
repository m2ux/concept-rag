# Evidence and Decisions

Code was read at `main`, commit `88da0881`.

## Placement

| Source issue | Placed in |
| --- | --- |
| #46 Plural representations | I00 E01 Term Matching |
| #48 Chunking strategy | I00 E02 Passage Splitting, with its accuracy baseline in I00 E00 |
| #51 Diagram awareness | I00 E03 Visual Content |
| #64 Agent test pass rates | I01 E00 Agent Measures and I01 E01 Tool Contracts, with its search-ranking part in I00 E00 and I00 E01 |
| #44 Tool-use learning | I01 E01 Tool Contracts |
| #67 TOON format | I01 E02 Result Format |
| #77 Supply-chain hardening | I02 E00 Dependency Gate |

## Decisions

- **Three initiatives.** Search quality, agent behaviour and dependency safety have separate goals, and none needs another to be useful.
- **No initiative branch.** Each epic is useful alone, so each merges into `main` after its review.
- **Tasks start early.** Single tasks link the epics, so a task starts once the task it needs is merged into that task's epic base (`Epic start: merged`).
- **Supply-chain work is not a hot-fix.** The scan of 5 August 2026 found no malicious version, so the work prevents a defect and fixes none.

## Evidence

### Plurals (#46)

- The query expander keeps each word as typed and looks up no base form itself.
- WordNet does return the base form of a noun as one of its synonyms. It enters the query at 0.36 of the typed word's weight: 0.6 in the WordNet service, then 0.6 in the expander. The gap is therefore smaller than the issue states.
- Keyword scoring gives half credit when a document word begins with the query word. "pattern" matches "patterns", and "patterns" does not match "pattern".
- Irregular plurals share no prefix, so "criterion" gets no keyword credit from "criteria".
- The project already installs WordNet through Python, so a second lemmatizer package is not needed unless the time limit rules WordNet out.

### Chunking (#48)

- The splitter uses 500 characters and an overlap of 10. The code has moved since the issue was written and is now at `hybrid_fast_seed.ts` lines 2397 to 2400.
- Late chunking needs an embedding model that reads a whole document. The server uses a word-hashing service, and the other providers named in the code raise "not yet implemented". Late chunking is not a candidate.
- Generated context needs a model call for each chunk, which may break the limit of 20 percent on seeding time. The comparison settles it.

### Diagrams (#51)

- Pull request #65 adds 7,471 lines over 43 files. It is 56 commits behind `main` and conflicts in three files: `docs/tool-selection-guide.md`, which `main` deleted, `src/application/container.ts` and `src/domain/models/index.ts`. Its last commit is dated 4 January 2026.
- On that branch a concept search returns image ids, and a new `get_visuals` tool fetches visuals and filters them by type. The search across all chunks returns none.
- The issue asks for photographs. The later diagram plan and its decision record exclude them, and the later decision stands.
- The issue names all-MiniLM-L6-v2 as the embedding model. The code uses the word-hashing service, so descriptions are embedded with that.

### Agent tests (#64)

- The suite skips itself when the test database is missing. The sample documents it is built from are ignored by git.
- The tier check runs every scenario again and does not reuse the individual results.
- Each tier holds three scenarios.
- The recorded rates are from December 2025. The default model is now `google/gemini-3-flash-preview`, so the rates are measured again before anything is compared with them.

### Tool guidance (#44)

- The linked collection holds 24 skills. The one on tool design applies to this server, and is the guide the tools are reviewed against.

### Result format (#67)

- The issue has no body. It is read as a request to return tool results in TOON.
- JSON without spacing is added to the comparison, since it needs no new package.

### Supply chain (#77)

- The lockfile holds none of the attacked packages, and the overrides block names LanceDB alone.
- `README.md`, `SETUP.md` and `CONTRIBUTING.md` give `npm install`.

## Left Out

- `save-exact=true` and pinning workflow actions to commits, both marked optional in #77.
- Hosted embedding providers, the subject of pull request #3. No open issue asks for them. They would open late chunking and are likely to change every retrieval score, so they need a decision of their own.
