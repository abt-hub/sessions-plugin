---
name: handoff
description: End a session so a fresh one can resume — ONE `session_handoff` call against the sessions MCP server writes a POINTER, not a report (a lede of at most 1,200 characters that RANKS and CONNECTS, plus the ordered `next_start`), and in the same transaction appends chronicle entries, opens/closes/claims/releases/rewords ledger items, files a request against another project, records invariants, documents, attachments and deploy leases. Carry the newest `read_mark`; `changed_since` reports what other worktrees did meanwhile. Commit your code first. Use at the end of any non-trivial session before /clear; mid-session records go to `session_note`.
---

- No sessions book tools here (`session_pickup` under any server name; listed but not yet loaded
  counts as present): tell the operator to connect this project (plugin: `/sessions:connect`;
  otherwise the connect command from the sessions cabinet), and stop.

# Session Handoff — one call, one transaction

## Model
- `chronicle` = append-only history · `ledger` = the pending tail · `invariants` = standing
  facts · `documents` = long text belonging to ledger items · `leases` = one holder per deploy
  target, with a FIFO queue (a lease IS a lock; a ledger claim stays advisory)
- The handoff is a POINTER, derived and rewritten each session: a lede that RANKS and CONNECTS,
  plus `next_start[]`, the one ORDER these books carry. Two worktrees finishing the same day
  leave two handoffs and the next reader gets the newest, so put what must survive where it
  merges: chronicle, ledger, invariants
- This skill writes no file and commits nothing, except the fast-forward of Step 2c. Long session
  -> `session_note` as you go; a compaction takes back everything you hold

## Step 1: Have a read_mark
- Already wrote a `session_note` this session -> use the `read_mark` THAT call returned (every
  write returns a fresher one; the oldest mark reports your own rows back to you)
- Otherwise the `read_mark` of this session's `session_pickup`; none in context -> call
  `session_pickup` now. Late is fine: the mark is a baseline, not a lock
- `read_mark` is REQUIRED: a call without it is refused
- Wrong `project.name` in that result -> the token is the wrong one and every call lands in that
  project: report it and stop BEFORE writing. The repair is the operator's

## Step 2: Synthesize what shipped
- Base = `@{upstream}` if set, else the first commit of today's work; never assume `origin/main`
- Group commits into 2–5 themes: theme · files/services · live-verify result · status
- Commit (or stash) the code FIRST: `commits[]` cites commits, this call creates none
- Lede, at most 1,200 characters (longer is REFUSED, nothing written): where the work stands,
  what to do first, why in that order. NOT in it: what shipped (`chronicle[]`), what is pending
  (`ledger_open[]`), a plan or context (`documents[]`): records of this same call, so the text
  moves and nothing is retyped
- Check your work against `session_pickup`'s `ledger.open` and `ledger.requests`, and the rest
  when a block says `has_more: true` (`session_read what=ledger state=open`). Rows carry only an
  `extract` and `chars`: `session_read id=led_…` BEFORE closing one the extract does not settle
- Ask a question ONLY if ≥3 commits across ≥2 themes AND the lead is unclear

## Step 2b: Clean up your own leftovers — before the write
Yours AND your agents'. Remove only what you can SHOW is yours and abandoned; not provably yours
-> do not touch, REPORT in `upstream_note`. Collect first, then clean:
- Agents and background tasks: `TaskStop` by id every agent (Agent tool or inside a Workflow) and
  every background task (`run_in_background`) of this session with no "finished" notification;
  "report delivered" or "waiting on its own background work" does not mean gone. Exception:
  a gate, merge or deploy the handoff should wait for (a detached process of orchestrate's
  foreground wait: not stopped, awaited). "No task found" = already ended
- Cron: `CronList`, then `CronDelete` by id for your own pending jobs
- Processes: the session's when the command line (`ps -eo pid,ppid,lstart,args`, filtered with
  `grep -F` on the exact session-directory path plus `/`) has a data dir, socket or working path
  under it. The session directory is the `orchestrate` one, else the session's scratchpad, else
  your own `mktemp -d`. Stop by its own stop command or exact pid after checking nothing is
  connected to it; exception: a detached gate or deploy watch of orchestrate's foreground wait
  (its `.pid`, `.rc`, `.log` in the session directory) is awaited, not stopped; never
  `pkill`/`pgrep -f` by pattern (it matches a neighbour's gate and your shell). An orphan (parent
  pid 1) NOT under that directory is not provably yours: `upstream_note` with pid, path, start
  time
- Containers: `docker ps` beside the ps check; yours only when `docker inspect` shows the session
  directory's path in mounts, name or arguments, and only those are stopped. Others:
  `upstream_note` with id, image, start time. No docker: one line, move on
- Scratch directories: remove yours by EXACT name. NEVER a glob over `/tmp` (`rm -rf /tmp/tmp.*`):
  it deletes a neighbouring gate's live files
- An `orchestrate` session directory: only when the conversation names its exact path AND
  nothing runs from it (no process, agent or background task naming it; a gate, merge or deploy
  still running means wait). Delete it by exact name, kept agent subdirectories with it. One the
  conversation does not name is not touched. Say in the answer that it was removed, or why not
- Own branches (created or pushed for this session's PR): `git fetch origin`; merged when the tip
  is an ancestor of `origin/main` OR its PR is MERGED (squash and rebase merges leave the tip
  off `origin/main`). On the sessions git server a squash never puts the tip into `origin/main`:
  find the PR with `git ls-remote origin 'refs/pull/*/head'` (the line whose sha is the tip),
  then `session_git action=pr_status number=<n>` must say merged
- A merged own branch is deleted without asking: locally (`git switch --detach origin/main`
  first, then `git branch -D <branch>`) AND on origin (`session_git action=branch_delete`, or
  `git push origin --delete <branch>`); merged worktrees of this session the same way. Name every
  deleted branch in `upstream_note`
- Never delete an unmerged branch, `main`, or a branch checked out in another worktree (`git
  worktree list`): unmerged work is what the handoff points at. A merged origin branch this
  session did NOT create is not yours: list it in `upstream_note`
- Deploy leases: `lease_release[]` after a GREEN deploy; after a red or unknown one do NOT release
  (the target is not known clean, the lease must keep saying so)
- Ledger claims are settled in Step 3. Do the stops and removals first, then write the books:
  never let them claim a cleanup the machine does not show

## Step 2c: Fast-forward a lagging default branch of the main checkout — before the write
Worktrees share the main checkout's default branch and a bare `pytest` tests that SHARED source,
so a lagging one silently changes what tests run. Plain git: a fast-forward, nothing else, no
question to the operator
- `git fetch origin`. No `origin` or the fetch fails: one line in `upstream_note`, skip the step
- Default branch: `git symbolic-ref --short refs/remotes/origin/HEAD` minus `origin/`; never
  hardcode `main`. Unset: `git ls-remote --symref origin HEAD` (read-only; never `git remote
  set-head`), parse `ref: refs/heads/<branch>\tHEAD` and say in `upstream_note` where the branch
  came from. Both fail: report and skip
- Main checkout: the first `worktree` entry of `git worktree list --porcelain` (the current
  repository when there are no linked worktrees)
- Lag: `git -C <main> rev-list --count <branch>..origin/<branch>`; 0 -> "up to date"
- Lag > 0 -> `git -C <main> merge --ff-only origin/<branch>`, only in the main checkout, never
  inside a linked worktree, and ONLY when `git -C <main> branch --show-current` prints `<branch>`
  AND `git -C <main> status --porcelain` is empty. Note the old and new sha (`rev-parse --short`)
- Any unsafe condition (dirty tree, another branch or detached HEAD, diverged): touch nothing,
  report it
- `upstream_note`: "default branch <branch> of <main> was behind N, <old> -> <new>", or why not
  updated, or "up to date"

## Step 3: ONE `session_handoff` call
- Document: `theme`, `lede` (required), `themes[]`, `commits[]`, `next_start[]`, `key_files[]`,
  `upstream_note`. `next_start[]` is the ordered first steps for the next session, the one thing
  no other book holds: a step written only in the lede must be re-derived. A refused long lede
  names the books the rest belongs in: move it there, never shorten by deleting
- Books, same call: `chronicle[]`, `ledger_open[]`, `ledger_request[]`, `ledger_close[]`,
  `ledger_claim[]`, `ledger_release[]`, `ledger_amend[]`, `invariants[]`, `documents[]`,
  `document_link[]`, `document_unlink[]`, `attachments[]`, `attachment_archive[]`,
  `attachment_caption[]`, `lease_take[]`, `lease_release[]`, `lease_archive[]`, `lease_withdraw[]`;
  for group mates
  `references[]` `{title, body, source_sha, source_path?}` and `reference_withdraw[]` `{id, note}`
- `today`: your LOCAL date from `date +%F`, on every call (within a day of the server's UTC date,
  else refused). `read_mark`: from Step 1. `remote` is an optional guard:
  `git remote get-url origin`, after `ssh -G -T <host>` resolves an alias; refused as
  `remote_mismatch` when not the token's project.
  `worktree`: this checkout's absolute path when you drive more than one
- At most 200 records per write (this call or a `session_note`), counted across all the book
  arrays plus `themes[]` + `commits[]` + `next_start[]` + `key_files[]`. Over -> refused, nothing written: split in two and carry the first
  call's fresh `read_mark` into the second
- Vocabularies: `session_pickup sections=["contracts"]`; never invent a value (a refusal returns
  `allowed` and every problem at once)

### `chronicle[]` — one entry per LOGICAL change
- `entry_type`, `area`, `theme`, `description` (what, why, key files; in full), `status`;
  `entry_date` only for a change shipped on another day. Not one per commit
- Dedupe is on `entry_date | entry_type | area | theme`, not the description: keep `theme` stable
  for one event
- Correcting an earlier entry -> a new entry with `corrects_id`; history is never edited

### `ledger_open[]` / `ledger_close[]`
- Before every item in `ledger_open[]`: duplicate check, 2-4 short natural-language queries on its
  text, one call per query: `session_search mode=hybrid project=<own> include_ledger=true
  ledger_state=open_closed`; plus 1-2 `mode=literal` key-term queries, all `chronicle_view=index`
  (`dense.status` not `complete` / `partial`: literal token queries; say so). An open card about
  the same thing -> `ledger_amend[]` it, open nothing
- Open every "what was NOT done" item with no card: `text`, `priority`. A loose end of an
  existing card's own outcome is a `Remaining:` amend of that card, not a new item. Never re-open
  an item that is only reworded: amend it
- `long_lived: true` for an item you MEAN to carry; `start_on` (`YYYY-MM-DD`) hides work meant
  for later from `session_pickup` until then; `blocked_by` [`led_…`, ≤8 open items] hides it
  while a blocker is open
- An item ABOUT code carries `anchors[]` (≤8 `{path, symbol?, sha}`; `sha` a full 40/64-hex
  commit, never `HEAD`; `symbol` spelled as `session_knowledge` prints it). A flag from one is a
  suspicion, never a verdict; a deduped open writes no anchors
- Close when the outcome is reached (rule below): exactly ONE of `id` or `text`, plus
  `resolution`. Prefer the `led_` id: a close by text misses on one drifted character. Abandoned
  without being done -> `state` = the dropped one (`contracts`, `ledger.state`), never the
  finished one
- When closing a `ledger_request` you filed elsewhere, an `untrusted: true` item, one of two merged items or an `UMBRELLA —` card: `session_skill name=handoff section=close-special`, read it whole and follow it

### `ledger_claim[]` / `ledger_release[]` — advisory marks on the ITEM
- A claim reserves nothing and refuses nobody: it says "I am on `led_…`". Use the `led_` id (`text`
  only for an item this call opens). `minutes` 1..1440 (default 240), honest and short: past it the
  item reads EXPIRED, the signal of an abandoned task. Re-claiming your own renews it
- The holder is your `(client, worktree)` pair, never an argument. `ledger_release[]` is the item,
  `lease_release[]` the deploy target; the wrong id prefix is refused. Closing already releases
- Releasing somebody else's claim is legal; the books do not record who, so say it in
  `chronicle[]` if it matters

### Claims and loose ends at the end of a session
- Find your claims with `session_pickup sections=["claims"]`: `claims[]` rows whose
  `claimed_client` and `claimed_worktree` are yours (the default pickup lists the top 10 per
  block). A claim left behind hides the item from other holders' pickups until it expires
- DONE = merged AND rolled out AND verified, as the card or its DECISIONS ask -> `ledger_close[]`
  with `resolution`. A merged PR with rollout, verification or a promised follow-up pending is
  NOT done
- DONE also closes every `led_…` the DECISIONS mark closed by this task, same call, `resolution`
  naming the task card
- Every session: record every loose end (merged but not rolled out, unverified deploy, promised
  follow-up PR, a bug found on the way, commits or PRs with no card) by ownership:
  - the card's OWN outcome -> `ledger_amend[]` of the card with `edits` (`old` = a sentence that
    occurs once, `new` = the same plus a line starting `Remaining:`); the card stays open
  - not the card's, or no card -> `ledger_open[]` (after the duplicate check above)
  - another project's -> `ledger_request[]`
- A claimed item not done -> also `ledger_release[]` it by `led_` id, with the reason (what is
  left, why the work stopped) in the report to the operator and in `next_start`. Applies to an
  item you mean to continue next session and to an own claim that expired during the session.
  Never let a claim silently expire, and never renew a claim to cover the gap
- An item another client or tree holds with a LIVE claim (`claim_standing: held`, a pair not yours)
  is never closed by you: stop and ask the operator. A `next_start` step naming one marks it
  "held by <holder>" (its `claimed_client` / `claimed_worktree`)

### `ledger_amend[]` — reword an item and KEEP ITS AGE
- When the call carries `ledger_amend[]`: `session_skill name=handoff section=ledger-amend`, read it whole and follow it

### `ledger_request[]` — a defect in ANOTHER project, filed on its tail
- When the call carries `ledger_request[]`: `session_skill name=handoff section=ledger-request`, read it whole and follow it

### `invariants[]`
- When the session established or ended an invariant: `session_skill name=handoff section=invariants`, read it whole and follow it

### `documents[]` and links — long text the ledger must not hold
- When the session has text that outlives it and is too long to read at every pickup (plan, design, context), or the call carries `documents[]`, `document_link[]` or `document_unlink[]`: `session_skill name=handoff section=documents`, read it whole and follow it

### `attachments[]`, `attachment_archive[]`, `attachment_caption[]` — pictures only
- When the call carries `attachments[]`, `attachment_archive[]` or `attachment_caption[]`: `session_skill name=handoff section=attachments`, read it whole and follow it

### `lease_take[]` / `lease_release[]` / `lease_archive[]` / `lease_withdraw[]` — one holder per target, a queue
- When the call carries `lease_take[]`, `lease_release[]`, `lease_archive[]` or `lease_withdraw[]`: `session_skill name=handoff section=leases`, read it whole and follow it

## Step 4: Report what the write returned
- Dedupe is REPORTED, not retried: every record returns `id` and `deduped`; say how many already
  existed. Never reword and retry a deduped record (that files one event twice) and never retry
  the whole call because part of it deduped
- `ledger_close[]` with `id: null` -> matched nothing, NOT closed. Name which ones and close them by
  `led_` id in a `session_note` BEFORE you finish, or they stay on the tail for good
- `lease_release[]` with `id: null` -> NOT released: every worktree still reads the target as
  occupied by you. Name which ones and release by `lea_` id in a `session_note` BEFORE you finish
- `lease_take[]` rows with a `leq_` id -> QUEUED, not held: say so, with the position. A session that
  ends while queued withdraws first (`lease_withdraw[]`). `lease_withdraw[]` with `id: null` ->
  nothing ended: name it
- Other `id: null` rows (claim, release, amend, link) changed nothing: name them
- error `schema_changed_since_start` -> NOTHING was written; the books were migrated under this
  process. Reconnect and repeat the IDENTICAL call: do not reword, split, or run `migrate`

## Step 5: Report `changed_since` — the point of the mark
- `changed_since` absent -> no other worktree wrote since your `read_mark`
- When `changed_since` is present: `session_skill name=handoff section=changed-since`, read it whole and follow it

## Output (one line)
- "Session handoff recorded (`hnd_…`): N chronicle entries, N opened, N closed. Ready for `/clear`."
- Append, when they apply:
  - "document `<title>` written (`doc_…`, N chars)"; "N documents archived with their items"
  - "another worktree wrote first: …" when `changed_since` named something
  - "N closes matched nothing — still open: …"
  - "released `<target>`"; "N releases matched nothing — still held: …"
  - "queued for `<target>` at position N (`leq_…`)"; "N withdrawals matched nothing"
  - "claimed N / released N"; "took N items from another holder" (name the holders)
  - "filed N against `<project>`" (that tail is one this session never sees again)
  - "session dir `<path>` removed" or "kept: <why>" when the conversation named an `orchestrate`
    session directory

## Don't
- Do NOT `/clear` or `git push` yourself
- Do NOT split the write across several calls, or hold records back for a second one
- Do NOT paste a document's text, or the session report, into `lede`, a chronicle `description` or
  a ledger item: the lede is the one record another worktree's handoff supersedes
- Do NOT edit or delete history; correct with `corrects_id`
