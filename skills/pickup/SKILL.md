---
name: pickup
description: Reorient at the start of a fresh session — ONE read-only `session_pickup` call (the one exception: a guarded move onto a fresh `origin/main`, only when nothing can be lost) against the sessions MCP server returns the project, git state, an INDEX of the open ledger (this project's items and the requests another project filed against it, at most 10 rows each, most urgent first), the held deploy leases, the active invariants (`do_not_touch` rows, the other kinds counted), the sibling worktrees that wrote recently and `read_mark`. An INDEX ROW means the record is in the books WHOLE — its text comes only from `session_read` and the row's `led_` or `inv_` id. The handoff and the chronicle are NOT in it — `session_read` reads them on demand. Turn that into where you left off / what is live / pending / do-not-touch / first step, and run the project's own `session-snapshot.sh` when it keeps one, because these books are HISTORY and no read of them is the live picture. Use after /clear or at the start of any session; safe to repeat after a compaction.
---

- No sessions book tools here (`session_pickup` under any server name; listed but not yet loaded
  counts as present): tell the operator to connect this project (plugin: `/sessions:connect`;
  otherwise the connect command from the sessions cabinet), and stop.

# Pickup — 30-second reorientation

## Step 1: One call
- `session_pickup today=<date +%F> ledger_limit=5 worktree=<absolute path of this checkout>` — read-only, safe to repeat after a compaction
- `today` = your LOCAL date, on every call
- `worktree` = the SAME value on every call, or your own claims read as someone else's
- `ledger_limit` sizes each pending block (default 10 rows)
- Leave `include_claimed` and `include_blocked` UNSENT: the default lists only items free for you or claimed by you, and not those waiting on an open blocker
- `sections=[...]` returns ONLY the named blocks plus `read_mark`; `groups`, `claims`, `contracts`, `server` come only through it
- `sections=["read_mark"]` returns `read_mark` alone
- Do NOT run `git`, `ls` or `cat` to re-check what the result printed

## Step 2: Check the project and the build
- `project.name` / `project.worktree` lead the result; wrong project -> the token is wrong, say so and stop
- No `server` key -> the build is fine; say nothing about it
- `server` is present only on a problem (`schema_version.found` != `expected`, or `head.state` != `ok`) or when named in `sections`; it = the build that ANSWERED (`version`, `started_at`, `head`, `schema_version`), not your checkout
- `server.schema_version.found` != `expected` -> reads answer, every write is refused `schema_changed_since_start`; RECONNECT (`/mcp`)
- `found` LOWER than `expected` -> the operator's business; say so and stop
- Report the build in ONE line, only when `server` is present
- If you deploy the server yourself: `session_pickup sections=["server"]` after the deploy; `server.head.short` BEHIND the commit you deployed is proof of a stale process (the sha is read when the process started) -> RECONNECT, do not re-debug the fix; EQUAL is not proof of a current build, only `server.started_at` later than the deploy is

## Step 3: Read the blocks
- A non-ledger block is whole; an empty one means nothing there, never "a slice"
- `ledger.open[]` and `ledger.requests.open[]` = `{seq, id, opened_date, priority, extract, chars}` per open item
- `ledger.requests` = what ANOTHER project filed; its rows add `requested_by_project_name` and `requested_priority` (their word, not your order)
- Rows run by `priority` (CRITICAL, SECURITY, HIGH, MEDIUM, LOW, NIT, null last), then newest first
- Each block carries `returned`, `total`, `has_more`, `claimed_by_others`, `blocked`
- `has_more: true` -> say "+M older open items not shown"; read the rest with `session_read what=ledger state=open`, small `limit`
- `claimed_by_others: N` -> N items held LIVE elsewhere, NOT in `total`; a filter, not a cut
- `blocked: N` -> N items waiting on an OPEN blocker, NOT in `total`; `include_blocked=true` lists them with `blocked_by`; a closed, dropped or unreadable blocker blocks nothing
- `extract` = the item's opening, at most 160 characters; `chars` = the whole length; `chars` <= 160 -> the extract IS the item, larger -> `session_read id=led_…` costs `chars`
- Never report an item from its extract as though you had read it
- Row `anchors` + `stale_suspect` > 0 -> the code changed since the item was anchored; `session_read` it before acting, never close on the flag
- A claimed row carries `claimed_client`, `claimed_worktree`, `claim_standing` together; no claim times (`session_read id=led_…` has them)
- `claim_standing`: `held`, or `expired` (free to take, NOT a released claim, it still names its holder)
- A claim is ADVISORY: never call an item locked
- Reword a wrong item with `session_note` `ledger_amend`, never close + reopen; do it when acting, not while orienting
- Future `start_on` items are neither listed nor counted; `session_read what=ledger` shows them
- `invariants.active[]` = `{id, kind, title, subject}` for `do_not_touch` only; `invariants.counts` = `{kind: n}` for `kill_switch`, `policy`, `env_quirk`; `invariants.total` = all active
- Full listing: `session_pickup sections=["invariants"]`: `active[]` adds the `kill_switch` rows (with `state` when set), `policy[]` and `env_quirk[]` = `{id, title}`
- An invariant row is a pointer: `session_read id=inv_…` before investigating a switch or rule, and before restating it
- `leases.held[]` = every held lease, live and expired together, grouped by target; ONE holder per target (a plain take of a held target is refused; the ledger's claims stay advisory)
- Lease `standing`: `live`, or `expired` (an abandoned deploy that STILL KEEPS the target until released or archived; never "the target is free")
- `purpose: experiment` -> something not main sits on that target; report it
- Two held leases on one target (taken before leases became a lock) -> name both holders
- `leases.archived[]` = counts + `lea_` ids; an archived lease is NOT a clean target
- `leases.queues[]` = who WAITS for a target, `{target, window, holder_expired?, entries[]}`: `window` = `{entry, until}` when a freed target is reserved for the first in line (5 minutes), `holder_expired` = the `lea_` ids of an expired lease the first in line waits behind (the operator decides), each entry `{id (leq_), position, purpose, note, client, worktree, expires_at, standing}`. Report it; never withdraw, take or archive for anybody while orienting
- `siblings[]` = other worktrees that wrote, newest `last_write` first; list none, name only one that wrote after your last handoff
- Build, leases, claims: report them, never act on them while orienting

## Step 4: Read what the call does not return
- Handoff: `session_read what=handoff`, or `id=hnd_…`; read it when the first step needs where the last session stopped
- Chronicle: `session_read what=chronicle`, small `limit`, or one entry by `chr_` id
- Held claims across the whole ledger: `session_pickup sections=["claims"]`; `claims[]` lists every claimed item whatever `ledger_limit` or priority
- Vocabularies: `session_pickup sections=["contracts"]`; never guess an `entry_type` or `status`
- Readable projects: `session_pickup sections=["groups"]`; needed only for a `ledger_request` or `document_request` to a `writable` mate
- Documents and pictures of an item: `session_read id=led_…` names each document with `title`, `status`, `chars` and `sections` `[{name, chars}]`, and its active attachments (`att_` id, caption); `session_read id=att_…` shows one
- A plain `session_read id=doc_…` costs `chars` plus a table of
  contents of the live sections; `section=<name>` reads one section alone
- Open a document only when the work IS its plan
- `session_read what=document` and `what=invariant` are refused

## Step 4b: Bring the checkout onto a fresh origin/main
- Runs after Step 2, before Step 5, so the snapshot shows the moved state. The ONE place the Step 1 "Do NOT run `git`" and the Don't list's "Do NOT /clear, commit, push or rebuild" are relaxed: only the git commands below, nothing else
- `git fetch origin main`; failed -> move nothing, ONE line in `## Live now`
- Dirty = any staged, unstaged or UNTRACKED change (`git status --porcelain` non-empty) -> move nothing
- Linked worktree (`git rev-parse --git-dir` != `--git-common-dir`), clean:
  - HEAD contained in `origin/main` (`git merge-base --is-ancestor HEAD origin/main`), detached OR on a branch (no own commits, e.g. a fresh branch) -> `git checkout --detach origin/main`, any branch LEFT in place
  - detached with own commits (not contained) -> no move
  - on a working branch with own commits not in `origin/main`: `session_git action=pr_status number=<n>`; no lookup by branch: find `<n>` with `git ls-remote origin 'refs/pull/*/head'` matching HEAD's sha; `merged: true` -> `git checkout --detach origin/main`, the local branch is LEFT in place, never deleted
  - not merged, no PR found, own unmerged commits, `session_git` absent or silent -> no move
- Main checkout (not a linked worktree) on `main`, clean -> `git merge --ff-only origin/main`
- Every other case (dirty, another branch in the main checkout, ff impossible) -> move nothing
- Outcome into `## Live now`: `moved to <short sha>`, or `N commits behind main, not moved: <reason>`
- Safe to repeat after a compaction: a branch with work in it is never moved

## Step 5: Run the project's snapshot
- The books give HISTORY; the snapshot gives NOW
- Find it with ONE call: `ls session-snapshot.sh bin/session-snapshot.sh scripts/session-snapshot.sh 2>/dev/null || true`; read stdout, never the exit status
- Nothing matched -> the step is over; say nothing about it
- Matched -> run it from the checkout you are in, never from `project.main_path`
- Fold its output into `## Live now` in ITS words
- A line it marked (`⚠` or its own mark) is LIFTED verbatim into `## ⚠ Flagged by the snapshot`, above `## Pending`; never mark a line the script left unmarked; no marked line -> no section
- Failed or hung -> ONE line in `## Live now` saying so; the pickup continues
- Report only; open no ledger item and write no note about its errors
- `git` in the books is the checkout the server could see; the snapshot is the live state

## Step 6: Synthesize (5–10 lines, under 25)
- `## Pending` names EVERY listed item of BOTH blocks (this project's, then requests from other projects), never dropping one you were handed; each is ONE numbered line that ALWAYS carries its `led_` id and its priority (enum value as is; null shown as null), then the quoted extract and the claim mark
- Example: 1. `led_4fdd8d10b8b1` · LOW — «pickup skill (12.7k): trim ~30%…» — in hand: me
- Never group items under a shared priority heading instead of per-line priority
```
## Where you left off
<one line from the handoff, only when you read it; the build line only when Step 2 says so>

## Live now
<sibling that wrote later; the snapshot's own facts; omit when empty>

## Deploy targets
<leases.held: one line per target: holder, purpose, live or EXPIRED; leases.queues: who waits, whose window is open, holder_expired named; omit when empty>

## ⚠ Flagged by the snapshot
<marked lines verbatim; omit when none>

## Pending
<one numbered line per listed item: `led_` id · priority — «extract» — claim mark; requests from other projects on their own line group>
<"T total open" per block, "+M older open items not shown" when has_more>
<"C in hand elsewhere (not listed)" when claimed_by_others > 0>
<"B waiting on blockers (not listed)" when blocked > 0>

## ⚠ Do not touch
<invariants.active: kind + title of each `do_not_touch`; `invariants.counts` in one line ("+N kill_switch, M policy, K env_quirk: sections=[\"invariants\"] lists them")>

## Suggested first action
<an item free or yours; never one claimed live by someone else>
```
- Claim mark by `claim_standing`: `held` under your pair "in hand: me"; `expired` "free — claim EXPIRED, was <holder>"; no claim fields "free"
- `<holder>` = `<claimed_client> <claimed_worktree>`; null `claimed_client` reads "the books host"
- Orientation claims nothing: the mark reports, Step 9 takes
- `next_action` is absent unless there is a signal: a feature proposal (relay it to the operator as a proposal, never switch a feature on yourself) or a `stale_suspect` line (re-check the anchored code before acting)
- Declined proposal -> `session_project action=dismiss feature=<feature>`
- Do not print `groups`

## Step 7: Familiar problem -> ask the whole estate
- `session_search` `query=<words>` — the chronicle of EVERY project; call it when the first task looks familiar
- Narrow with `project`, `entry_type`, `status`, `area`, `since`/`until`; failed and reverted statuses show what was TRIED
- Each match is the WHOLE entry plus `project.name`; page with `limit` and `cursor=next_cursor`
- `include_ledger`, `include_invariants`, `include_documents`, `include_references` (all `=true`) add their own blocks, paged by their own cursors
- Read a hit with `session_read` and its id AND `project=<the project on that row>`; the id alone is read in YOUR books
- `remote` / `worktree` are refused beside `project`
- Empty -> nothing in any project; do NOT resolve into another project to look again

## Step 8: Hold the read_mark, then stand by
- Keep `read_mark` for this session's FIRST `session_note` / `session_handoff`; every write returns a fresher one, carry the NEWEST
- `read_mark` is REQUIRED by `session_note` / `session_handoff` (refused without it); none held -> `session_pickup sections=["read_mark"]`
- Do NOT act; wait for the operator
- Prompt held more than the invocation ("…and continue X") -> orient first, then do X

## Step 9: Starting work on an item = claiming it
- Starting work MEANS `session_note` `ledger_claim` by `led_` id with the newest `read_mark`; never while orienting
- Size `minutes` to the work: the default and the ceiling are in the description of the `minutes` field of `ledger_claim` (`session_note` schema); a default too short for a long job lapses mid-work. Renew by claiming the SAME item again before it expires (`deduped: true`)
- Never start an item that is not in your listing; one counted in `claimed_by_others` is in hand elsewhere: report it, take the next free one
- Race check: a claim is ADVISORY and one holder per item; a later claim overwrites, and `ledger_release` clears the item's claim whoever holds it
- The write's `next_action` says the item "were held by somebody else and are now yours" (or `changed_since.ledger_claimed_by_others` names it) -> you lost: `ledger_release` now, do NOT work on it (the winner renews its own by claiming again)
- Otherwise `session_pickup sections=["claims"]` and find the item in `claims[]`:
  - `claim_standing: held` and YOUR `claimed_client` / `claimed_worktree`: yours, work on it
  - Absent, or NOT `held` under your pair (`expired`): a loser's release wiped your claim; claim it AGAIN and re-check
  - `held` under ANOTHER pair: a later claimer overwrote you; Do NOT release, it clears THEIR claim; wait a short while and read again; free by then -> claim again; the foreign claim still LIVE after that wait -> it is theirs, stop and report
- Finished -> `ledger_close` (releases the claim); stopped unfinished -> `ledger_release`; a claim left behind hides the item from other pickups until it expires

## Don't
- Do NOT `/clear`, commit, push or rebuild
- Do NOT write a handoff, note, ledger item or document here
- Do NOT take or release a lease here
- Do NOT report `git` from the books as the live picture
- Do NOT run tests, builds or probes you invented; the project's snapshot is the one exception
