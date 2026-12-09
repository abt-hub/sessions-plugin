---
name: sweep
description: Code-level cleanup with a coverage map — scan ONE area of a git repository for dead code, duplication and stale tests, report, and remove only what a SEPARATE, confirmed invocation approves. Evidence comes from the detectors the project declares in its own `scripts/sweep-tools.sh` and never from a guess about reachability: a symbol dispatched through a registry, reflection or a string lookup has no static caller BY CONSTRUCTION, so an empty search may only REFUTE a candidate and can never prove one dead. Coverage is one row per area in `docs/SWEEP_MAP.md`, staleness is counted in COMMITS and never in days, and the agent reads that map and discovers areas with plain git (no MCP server, no database); this project's INVARIANTS of kind `do_not_touch` outrank every finding. A SCAN records itself in the books by ONE `session_note` — the report as a `documents` record linked by `ledger_open_index` to the scan's own item, plus ONE `ledger_open` per SCAN and never per finding — and it writes no `chronicle` entry, because a scan changed nothing. A REMOVAL that happened is recorded by a second `session_note`: a `Refactor` entry, the scan's own item closed with its reason (which archives the report), and a `ledger_open` for anything deferred. Use when asked to clean up, prune, remove dead code, de-duplicate or drop stale tests in a NAMED area; never both scan and remove in one invocation.
---

- No sessions book tools here (`session_pickup` under any server name; listed but not yet loaded
  counts as present): tell the operator to connect this project (plugin: `/sessions:connect`;
  otherwise the connect command from the sessions cabinet), and stop.

# Sweep — dead code, duplication, stale tests

## Model
- This skill touches CODE and can destroy work. Everything below is the gates, and softening
  one is the only way to make it a loss
- SCAN and REMOVE are SEPARATE invocations. A scan never touches CODE or history — but it is
  not inert: it runs the project's detectors and its test suite, it writes the map row, and it
  files the report. Say that before running anything, and record `git status --short` FIRST so
  a detector that dirties the tree is visible and not blamed on you
- Evidence is produced by the project's own detectors. You NEVER decide "this looks unused":
  in a registry-driven codebase that guess is wrong by construction (Step 3)
- `docs/SWEEP_MAP.md` is the coverage map, one row per area, and it is a TRACKED file of the
  repository being swept. Staleness is counted in COMMITS: an area untouched since its last
  sweep needs no re-sweep, whatever the date says
- One area per invocation. A whole-repo sweep produces a report nobody can verify line by line

## Step 0: The repository, and the rules that outrank you
```bash
ROOT=$(git rev-parse --show-toplevel) || exit 1   # the tree you sweep; nothing else to resolve
git -C "$ROOT" status --short                     # BEFORE any detector runs
git -C "$ROOT" rev-parse --short HEAD             # the sha every row and report is named by
test -x "$ROOT/scripts/sweep-tools.sh" && echo "detectors: yes" || echo "detectors: none"
```
- There is no layout to find. The books live in a SQLite database behind the sessions MCP
  server, not in files under `$ROOT`, so nothing in this skill reads or writes one
- **The INVARIANTS are the do-not-touch list, and a sweep is exactly the operation they exist
  to stop.** `session_pickup` returns `invariants.active[]` as an INDEX of the `do_not_touch`
  rules — `{id, kind, title, subject}` and NEVER a body. Use this session's pickup if you
  have it; otherwise call `session_pickup` now, which is read-only and safe to repeat
- Every rule of kind `do_not_touch` outranks every finding below, whatever the detectors say
- The index does NOT tell you what a rule says. A rule whose `subject` is at, under, or beside
  the area you are about to sweep is read WHOLE — `session_read` with its `inv_` id — BEFORE
  you scan, not after a candidate has been proposed
- Why this beats the `PROJECT_STATE.md` do-not-touch list it replaces: a rule is one record
  with a `subject` that NAMES the path it is about, so the ones that bear on this area are
  picked out instead of read for; it arrives in front of you at every pickup instead of having
  to be remembered; and it is in the books, so it merges between worktrees rather than existing
  only in the checkout that happens to hold the file

## Step 1: Pick the area
The coverage map is read and compared by YOU with plain git, one short command per step.
Nothing here needs a server, a network or a database. If a step cannot run (not a git
repository, a command fails, a sha is unreadable), do not guess: report which step failed and
why, treat that row as NEEDS A SWEEP, and carry on with the rest.

1. **Read the map.** It is `docs/SWEEP_MAP.md` under `$ROOT`, always inside the repository.
```bash
test -f "$ROOT/docs/SWEEP_MAP.md" && cat "$ROOT/docs/SWEEP_MAP.md" || echo "MAP none"
```
   - A data row is a table line under the `| Area | Swept at | Date | Verdict | Exempt |`
     header. Read columns by their header, not by position. A row with a different cell count
     than the header (a stray `|` in a cell) is MALFORMED: say so and do not guess at it. A dash
     in Exempt is no exemption
2. **Is the map missing here but present in MAIN?**
```bash
git -C "$ROOT" worktree list --porcelain | awk 'NF==0{exit}1'   # the whole first record: the MAIN worktree is always listed first
```
   - `MAP none` and `docs/SWEEP_MAP.md` exists in that MAIN path (a record that carries a
     `bare` line does not count) -> not "never swept": the map is tracked, so this branch predates the map. Rebase
     or merge — do NOT write a second map, because two maps of one repository merge into a
     conflict nobody can resolve by reading
   - `MAP none` otherwise -> no area has been swept; go to item 7
   - A map with the header and no rows -> "no areas recorded yet", a map just created; go to item 7
3. **Exempt?** For each row: Exempt cell non-empty -> exempt, report its reason, STOP for this
   row. An area name that is a glob (`generated/**`) with an Exempt reason covers every area it
   matches
4. **Generated?** Generated trees are exempt even with no row:
```bash
git -C "$ROOT" check-ignore --no-index -q -- "$AREA" && echo generated   # ignored, even if committed
git -C "$ROOT" check-attr linguist-generated -- "$AREA"                   # ": set" = generated
```
5. **Still there?** `test -e "$ROOT/$AREA"` fails -> the row outlived the code: it needs a map
   edit, not a sweep. No sha in the row -> NEEDS A SWEEP (no commit recorded)
6. **Stale?** Run these for the row's `$SHA`:
```bash
git -C "$ROOT" rev-parse --verify --quiet "$SHA^{commit}" >/dev/null || echo "sha not in this repository"
git -C "$ROOT" diff --name-only "$SHA..HEAD" -- "$AREA"    # files changed since
git -C "$ROOT" rev-list --count "$SHA..HEAD" -- "$AREA"    # commits touching it since
```
   - The commands are `git check-ignore`, `git check-attr`, `git rev-parse --verify`, `git diff
     --name-only` and `git rev-list --count`, each run from inside `$ROOT` (the `-C "$ROOT"`
     above does that); run every one of them, a skipped step is a silent gap
   - Unknown sha (rebased, or a typo) -> NEEDS A SWEEP. Any file listed -> NEEDS A SWEEP: report
     "N commits touching it since, M files changed". No file listed -> current, even if commits
     touched it (add-then-revert leaves nothing to sweep). Staleness is counted in COMMITS and
     files, never days
   - Report one line per area: `<area>  swept at <sha> (<date>), verdict <v>  ->  current |
     NEEDS A SWEEP (<reason>) | exempt (<reason>) | row outlived the code`, then a total:
     N areas mapped, S need a sweep, C current, E exempt
7. **Discover areas** (to seed a map, or to find areas missing from it):
```bash
git -C "$ROOT" ls-files | awk -F/ 'NF>1{print $1}' | sort -u   # top-level directories git tracks
git -C "$ROOT" ls-files | grep -E '(^|/)(go\.mod|package\.json|pyproject\.toml|setup\.py|Cargo\.toml|pom\.xml|build\.gradle(\.kts)?|Gemfile|composer\.json|CMakeLists\.txt|mix\.exs)$'
```
   - A directory holding an ecosystem manifest is an area, and so are the siblings along its
     ancestors. With no manifest anywhere, the top-level source directories are the areas. `.`
     is an area only when nothing finer exists. Never offer the directory that holds the map
     (`docs/`). Generated trees (item 4) are auto-exempt (generated): they need no row
   - Language of an area: `git -C "$ROOT" ls-files -- "$AREA" | sed 's|.*/||' | sed -n 's/.*\.//p' | sort | uniq -c | sort -rn | head -3`
   - Detected areas with no map row, and not generated, glob-exempt or the map's own directory,
     are "absent from the map": list them once, do not nag

Then decide:
- When there is no map yet: `session_skill name=sweep section=new-map`, read it whole and follow it
- ONLY THEN: a map exists and no row needs a sweep -> nothing is stale, say it and STOP. But
  "no map at all" is not "clean" (a repository with no map is not clean): say in words which of the three states it is (no map / a map
  with no rows / every area current)
- Areas marked Exempt, and areas item 4 calls generated, are NOT candidates
- Operator named an area explicitly -> sweep that one, even if the map calls it fresh. But NEVER
  one the map marks Exempt or item 4 calls generated: read the exemption's reason back to
  them and ask them to remove the row first. A tired "just sweep the tenants" is not a licence

## Step 2: Evidence — the project's detectors
- `scripts/sweep-tools.sh` present -> `"$ROOT/scripts/sweep-tools.sh" <area>`. It is the SSOT of
  findings for this area: which detector runs, and what it excludes, is the project's decision
  and not yours
- Not present -> you CANNOT find anything. Say exactly that: "no detectors declared — I can
  verify candidates you name, I cannot find them", and stop looking. This is the common case,
  and it is the branch where a model most wants to substitute its own reading for evidence
- In that state the only admissible candidate is one the OPERATOR nominated by name. You may
  still record an observation ("these two files look alike"), but label it
  `observation, not a finding` — it is never eligible for Step 6 and never enters the report's
  candidate lists
- Do NOT install, add or run a detector the project has not declared, and do NOT substitute
  your own grep for one
- A class of finding the project's own lint already reports on every commit (unused imports,
  unused locals) is lint noise, not a sweep finding: mention it once, do not itemise it

## Step 3: The registry hazard — the dominant false positive
- Registry dispatch means a symbol is reached BY NAME, not by a call site: a registering
  decorator, a dict of name -> class, a plugin loaded through reflection, a handler named in
  config, a profile or capability table
- Such a symbol has no static caller BY CONSTRUCTION. Every detector reports it as dead. It is not
- Search for the REGISTRATION KEY read off the decorator or registry entry, not only the symbol
  name: `@register("stripe") class StripeAdapter` dispatches on `stripe`, and no variant of
  `StripeAdapter` will ever find it. Search its variants too (snake, kebab, dotted, quoted), and
  in NON-code files — yaml, json, toml, sql, templates, fixtures, config
- Run BOTH commands, every time. `grep` is often shell-aliased to a gitignore-aware tool, and a
  generated tree is exactly what gets ignored — a bare `grep -rn` has been measured returning
  ZERO hits for a key present in five files:
```bash
git -C "$ROOT" grep -n -- "$KEY" || true                                  # tracked files
command grep -rn --binary-files=without-match -- "$KEY" "$ROOT" || true   # everything on disk
```
- `session_knowledge` does NOT replace these two commands here: the code index covers only the
  default branch and never sees generated or gitignored trees, so it can miss the very hit
  that refutes a candidate. `session_code` `action=callers` is a hint only, for the same
  reason: it lists the committed callers of a name by name, so keep both greps
- **An empty result is NOT proof of deadness.** For live registry code an empty result is the
  EXPECTED output. It downgrades the candidate to "needs someone who knows the dispatch"; it
  never promotes it to removable
- The generated tree is gitignored and absent from disk -> its keys are unsearchable, so dead
  code cannot be established in this repository at all. Report that and propose no deletions
- An import that exists only for its side effect registers everything in that module at import
  time. Removing "the unused import" silently unregisters the lot, and nothing fails until runtime
- A false positive that keeps coming back -> propose an Exempt row with its reason, not a deletion

## Step 4: Classify — three findings, three different gates
**Dead code** — propose only when ALL THREE hold:
1. detector evidence naming file, line and symbol
2. a POSITIVE reachability answer — a detector that understands this project's registries, or
   the operator stating the symbol is unreachable. The Step 3 search only ever REFUTES: a hit
   kills the candidate, an empty result proves nothing and leaves gate 2 unmet
3. the test suite was GREEN before. A red baseline gives no signal: STOP and report that instead

**Duplication** — NEVER merged automatically:
- Output a proposal: the two sites, the proposed target, what each caller would have to change
- The operator decides. A wrong merge couples two things that were only coincidentally alike,
  and the coupling is discovered much later, by a change that needed only one of them
- Generated and per-tenant trees hold near-identical files by design — excluded, see "Never sweep"

**Stale tests** — the strictest gate of the three:
- A test nobody runs may be the only surviving record of a bug someone paid for
- Removal requires the code under test to be GONE (show it), or an explicit operator decision
  naming that test
- `skip` / `xfail` / commented out is evidence someone DEFERRED it, not that it is stale
- Never delete a failing test to make a suite green. Report it as a finding

## Step 5: Report — the scan ends here
```
## Sweep scan — <area> @ <short sha>
Detectors: <scripts/sweep-tools.sh | none — manual, narrower>   Baseline tests: <green|red|not run>

### Dead code candidates (N)
- <file:line> <symbol> — detector: <what it said>; reachability: <what was searched, what was found>
### Duplication — proposals only (N)
- <A> ↔ <B> (<n> lines) — proposed target: <…>; risk if merged: <…>
### Stale test candidates (N)
- <test> — code under test: <present | gone since <sha>>
### Exempt, not re-proposed (N)
- <symbol> — <reason, quoted from the map>
```
- Every `session_note`: carry the newest `read_mark` (`session_pickup sections=["read_mark"]` if you hold none).
- When the scan found something: `session_skill name=sweep section=persist-findings`, read it whole and follow it
- Then write the map row (Step 7) and STOP. A scan changes no code, ever
- Nothing found -> say "clean", write the row, and open NO item: there is nothing to decide. A
  recorded clean sweep is what stops the next session from redoing this one. File no report
  either: a document needs an open item to belong to, and the map row is the record of a clean
  sweep

## Step 6: Remove — a SEPARATE invocation
- When this invocation is a REMOVAL: `session_skill name=sweep section=remove`, read it whole and follow it

## Step 7: Record it — the map row, then ONE `session_note`
- **A SCAN takes the map-row half of this step and NOTHING below it.** Its books were written at
  Step 5 — the report and the one item — and the heading above is written for the removal, which
  is the invocation that has a chronicle entry to file. Read this step as two halves and take
  the one your invocation is: a scan that also ran the `session_note` block below would file a
  chronicle entry for a scan, which the last line of this step forbids
- `docs/SWEEP_MAP.md`: one row per area swept, a targeted `Edit`, never a bulk rewrite
- "Swept at" is the sha the SCAN ran at (`git -C "$ROOT" rev-parse --short HEAD`), not the date
- Verdict is one of the three words the map's own header defines — `clean`, `proposed`,
  `removed`. Do not invent a fourth
- A removal UPDATES the row its scan wrote, in place: verdict `removed`, and "Swept at" moved
  to the sha of the LAST removal commit. Leaving the scan's sha there would report the area as
  stale on the strength of the sweep's own commits, and the next session would re-sweep exactly
  what this one just swept
- "Exempt" is written ONLY on an explicit operator decision and ALWAYS carries its reason,
  e.g. `permanent — reached by name through the adapter registry`. Never on your own judgement
- Commit the row. It is a tracked file: uncommitted, it dirties the tree for everyone, and it
  aborts the next invocation's backup gate
- When this invocation is a REMOVAL: `session_skill name=sweep section=record-removal`, read it whole and follow it
- A SCAN produces no chronicle entry. A scan is not history: it changed nothing

## Never sweep
- Generated, per-tenant and vendored trees. They are auto-exempt (generated)
  from git itself (Step 1, item 4) — an ignored path, or one `.gitattributes` marks generated — so this holds with
  no map and no `sweep-tools.sh`. But git only knows what git was told: BEFORE reporting any
  finding in an area, name which mechanism excludes the generated trees here — the auto-exempt (item 4)
  check, a glob Exempt row such as `generated/**`, or `scripts/sweep-tools.sh`. NONE of the three ->
  STOP and ask for the Exempt row. Do not scan on the strength of remembering
- A directory where the project parks deprecated code on purpose: parked is a decision, not rot
- Areas the map marks Exempt
- Anything reachable through a registry, reflection or a string lookup
- Anything a `do_not_touch` invariant names, and anything the operator has said is frozen

## Don't
- Do NOT grep for "looks unused" and call it evidence — that is the detector's job
- Do NOT scan and remove in one invocation
- Do NOT merge duplicates yourself, however obvious the target looks
- Do NOT delete a test to make a suite green, and do NOT delete one whose subject still exists
- Do NOT install or configure tooling the project has not declared
- Do NOT bulk-rewrite `docs/SWEEP_MAP.md`, and do NOT write an Exempt row without the operator
- Do NOT restate an invariant from its index row — read the body by its `inv_` id, because
  writing `(kind, title)` again REWRITES the body and CLEARS the subject it does not carry
- Do NOT write the handoff from here: this is `session_note`'s ground. `/handoff` ends the session
- Do NOT `git push` or `/clear` yourself, and do NOT edit `CLAUDE.md`
