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
- A `ledger_request` YOU filed into another project and no longer need: `ledger_close` with
  `project=<that project>`, `id`, `state` = the dropped one, `resolution` (required). Refused
  with `ledger_item_claimed` while the owner holds a live claim; by `id` only; reaches only
  what you filed
- An item with `untrusted: true` (filed through an intake key) is closed or dropped WITH
  `reply_to_requester`: plain text for the outside user, 1-2000 chars, no internal detail; it is
  sent to them. `resolution` stays internal. On any other item `reply_to_requester` is refused
- A merge of two items is amending one onto the other's wording and closing the OTHER in the same
  call (two open items may not carry one text)
- Closing an `UMBRELLA —` card: prune its list via the operator (nobody present: leave it open);
  drop a card with a live foreign claim; then close it and every `led_…` it lists in the same
  call, each `resolution` naming the umbrella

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
- Reword by `led_` id with `edits: [{old, new}]` (each `old` occurs exactly once, else
  `edit_not_found` / `edit_ambiguous`), or `text`, which REPLACES whole. Never close and re-open
  to reword: that resets `opened_at`, `opened_date`, `handoffs_seen` and mints a new id
- Reschedule with only `id` + `start_on`. Re-anchor with `id` + `anchors` and NO `text` (replaces
  the whole set, `[]` clears). `blocked_by` the same: replaces the set, `[]` clears
- Re-prioritise with only `id` + `priority` (the `ledger_open` values), or `clear_priority: true`
  to set it to null; both together are refused. The old value comes back in the top-level
  `priority_superseded: [{id, priority}]`. With `project=` it changes your `requested_priority`
  on the item you filed there, never their `priority`. Id, age, claim and document links stay
- The replaced wording comes back in `superseded` and is kept in NO book: put it in a
  `chronicle[]` entry of the same call if it matters
- Order in one call: release -> close -> AMEND -> open -> claim. A release reads the OLD wording, a
  claim the NEW; closing the item you amend in the same call cannot work (closed items cannot be
  reworded): one verb per item per call. By `led_` id the wording does not matter
- With `project`, it corrects a `ledger_request[]` YOU filed on THEIR tail (their exact name; only
  items your project filed there, only while open): use it instead of a second "ignore the first
  one". The owner is not told and sees it at their next pickup

### `ledger_request[]` — a defect in ANOTHER project, filed on its tail
- `project` (its exact name from `session_project action=list`, or its remote URL), `text` that
  stands alone (the owner has no other context), `priority` (your word, it does not order their
  tail). Naming THIS project is refused. A label reaching no project or two refuses the WHOLE
  payload, nothing written: take the name before building the call
- `deduped: true` = they already had it open: correct, do not reword and retry. No reply verb:
  read what they decided with `session_read` and `project=`

### `invariants[]`
- Only when the session established or ended one: `kind`, `title`, `body`, optional `subject`
  (repository-relative path), optional `state` (kill_switch only)
- Look for an existing one first: `session_pickup sections=["invariants"]` (pointers) or
  `session_search include_invariants=true`; `session_read` the `inv_` id before restating
- `(kind, title)` is the identity: same fact = same pair; restating updates it, never doubles it
- `body` is replaced whole: carry the old text over; never write one from the title alone
- `subject` is replaced too: omitted = cleared; carry the old one over
- Fact about a live system: put the date and who confirmed in `body`
- `kill_switch` `title` names the switch, not its state; the state goes to `state`
  (≤80 characters, with a date; over -> refused, never cut; other kinds -> refused)
- Restating a `kill_switch` that holds a `state`: send `state` (the current one, or `""` to
  clear); omitted -> `state_required`, nothing written. Not needed when retiring. `null` =
  omitted
- Retire with `status: retired` and a `retired_reason` (≥10 characters) saying WHY it stopped
  holding. A wrong kind cannot be moved: retire it and re-record it, same call

### `documents[]` and links — long text the ledger must not hold
- For text that outlives the session and is too long to read at every pickup (plan, design,
  context for another machine). A task that fits a line is a `ledger_open[]` item; a standing rule
  an invariant
- `title` + `body` (3..60000 characters; over -> refused, never truncated: file the rest as
  `section="<name>"` records of the same document, ≤20, main body first), or `edits` instead of
  `body`. `title` IS the identity: the same title rewrites the document, so reuse it exactly
- A NEW title needs an OPEN item of this project: `ledger_ids` (`led_` ids) or `ledger_open_index`
  (0-based positions in this call's `ledger_open[]`), else `document_link_required`; ≤8 links per
  record, none on a `section` record. File the plan BEFORE its item closes (`link_item_not_open`)
- `document_link[]` / `document_unlink[]` `{doc_id, led_id}` move a document between items without
  resending it; links run BEFORE unlinks, so `[link B]` + `[unlink A]` works even off its only link
  (the LAST link is otherwise refused, `last_document_link`)
- Closing the last open item archives its documents (text kept; `documents_archived` names them).
  `documents[]` has no `status` field
- `document_request[]` (`session_note` only) files a document into another project

### `attachments[]`, `attachment_archive[]`, `attachment_caption[]` — pictures only
- `attachments[]`: `attached_id` (existing `chr_`/`led_`/`doc_`/`hnd_`), `media_type`, `caption`. Answer: per picture `id` + `upload_url` + `expires_at` (15 min). Then `curl -T <file> <upload_url>`. Invisible until uploaded. Expired -> attach again. Max 10 per call, 5 MB each, png/jpeg/gif/webp. A log or diff is a document
- `attachment_caption[]` `{id: att_…, caption}` replaces a caption
- `attachment_archive[]` `{id: att_…, note ≥10 chars}` only takes the picture off future pickups;
  `session_read` still returns it and its caption, so when the caption itself leaked something ALSO
  send `attachment_caption[]`. There is no un-archive

### `lease_take[]` / `lease_release[]` / `lease_archive[]` / `lease_withdraw[]` — one holder per target, a queue
- `lease_release[]` is the ordinary end-of-session record: ONE of `id` (the `lea_` id from
  `leases.held`) or `target`, plus `note` on what ended up there. One entry per lease: the same
  `target` twice releases ONE lease and the repeat is `id: null`; with a live `release` over an
  older `experiment` add `purpose`, or the NEWEST held lease is released
- `lease_take[]` at the end is unusual and deliberate (a deploy still in flight): `target`,
  `purpose` (`release` or `experiment`), `minutes` 1..1440 (default 30, honest and short), `note`.
  NEVER to record a finished deploy: that is a `chronicle[]` entry. ALWAYS send `worktree`: the
  holder of a lease is (client, worktree)
- A plain `lease_take[]` of a target that is held (live OR expired and not released/archived) or
  reserved for another's grant window is REFUSED `lease_target_busy`, and the WHOLE handoff rolls
  back with it (nothing is written; the corrected call is safe to repeat). A release and a plain
  take of one target in one call is refused too when somebody is queued. So a handoff never
  carries a plain take of a target you have not just seen free
- `queue: true` (+ `queue_minutes` 1..1440, default 120) waits in the target's FIFO queue instead:
  free target -> you hold it; busy -> the row's `id` is a `leq_`, with `queue`, `subscription` and
  `wait_command`. NEVER queue at the end of a session: nobody is left to run the wait, and a queue
  entry is not a handoff. Queue in a `session_note` mid-session (orchestrate does)
- `lease_withdraw[]` `{id: leq_…, note?}` leaves the queue (yours, or one found abandoned;
  attributed). `id: null` -> matched nothing (unknown or already ended)
- `lease_archive[]` `{id: lea_…, note ≥10 chars}` puts away an EXPIRED lease without claiming the
  target is clean: for somebody else's old lease you cannot check, where a release would be a
  lie. Never for your own finished lease (release it)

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
- Present -> only its non-empty sections are there; report, in a line or two:
  - `ledger_closed_by_others[]` — items you thought open, closed elsewhere
  - `ledger_opened_by_others[]` — items added since your read (requests another project filed land
    here too); `state` says whether it is already closed
  - `ledger_amended_by_others[]` — items REWORDED or re-prioritised elsewhere since your read:
    `id`, `seq`, new `extract`, `chars` and `priority` (and `requested_priority` on a request that
    has one), who (`amended_worktree` / `amended_client`). `session_read` the `led_`
    id before acting on a wording you read earlier. Your own amends are not listed
  - `ledger_claimed_by_others[]` — items somebody TOOK in hand since your read, with the holder and
    `claim_standing` (`held` or `expired`). Takings only: releases and renewals do not appear, so
    `expired` is not proof its holder is gone
  - `chronicle_added_by_others` — `count` plus the newest themes
  - `handoff_written_by_others` — another worktree's handoff is now the latest, with its id
  - `invariants_changed[]` — may name one you set earlier yourself (no worktree column)
- The other sections exclude your own `(worktree, client)` pair; a change in the SAME second as
  your read is not reported. Your write landed anyway (last-writer-wins): open what is named with
  `session_read` before calling your handoff the whole story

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
