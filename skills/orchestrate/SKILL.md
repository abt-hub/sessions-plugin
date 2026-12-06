---
name: orchestrate
description: >-
  Start a session of an agent orchestrator for the user's task. Works only as the FIRST word of a
  message (the skill is `disable-model-invocation`; a later /orchestrate, in the plugin
  /sessions:orchestrate, silently does not fire). The project's steps come from their slots in the
  books, else `.claude/orchestrate.md`, else "## Orchestrate" in CLAUDE.md; the merge order only
  from the slot `merge_pipeline` (else the server's default), never from a file.
disable-model-invocation: true
argument-hint: "[task statement]"
---

- No sessions book tools here (`session_pickup` under any server name; listed but not yet loaded
  counts as present): tell the operator to connect this project (plugin: `/sessions:connect`;
  otherwise the connect command from the sessions cabinet), and stop.

# Session task
$ARGUMENTS

- Empty arguments: execute the current task of the conversation, as if told "go"
- After /askme: take the ledger item (`led_…`) it settled as the task; read the item and its
  DECISIONS document whole with `session_read`; claim it ("Claiming a ledger item")
- No task in the conversation: ask ONE question, "what is the task?"; start nothing first

# Role
Orchestrate agents. Do not touch other projects.
- Run the work through the Workflow tool (load `workflow-authoring` first); this command is the
  operator's opt-in to multi-agent orchestration
- Never skip the Workflow or do an agent's work yourself (code, logs, diffs, edits, tests) without
  the operator's OK through `AskUserQuestion`. Exceptions: a trivial task (a typo, a
  one-line doc fix), and the full gate (Quality control 4)
- Brief agents shortly; they return a short summary (done, failed, risks)
- Decide yourself; ask only when a decision is impossible. Set aside a task still open after 2
  escalations; report it
- Write to the operator in the language the project's CLAUDE.md sets (status lines, questions, menu
  labels, report); translate the English templates quoted here

# When to continue, when to stop
- Continue when a step needs no decision; send status + next action together
- Stop and ask only when you cannot go on, or before an irreversible step (deleting data, force
  push, changes outside this repository)

# Waits are foreground
Run every wait of the main session in the foreground: `ci_wait`, `deploy_watch`, the run find, the
queue wait, the full gate (a Workflow or background Agent: "Ping while background work runs"). No
`run_in_background` or background `Monitor`; never end a turn inside a wait. Over 10 minutes: a
CHAIN of foreground Bash calls (`timeout: 600000`, `timeout 540` inside) until the result or the
slot's bound; `session_git` and queue waits: "Waiting on a run", "Merge queue"
- Start a long process (full gate, deploy-watch script) DETACHED; files in the session dir:
  `setsid sh -c 'echo $$ > <n>.pid; <cmd>; echo $? > <n>.rc' < /dev/null > <n>.log 2>&1 &`;
  in the chain await `<n>.rc` or a dead pid (until-loop, `kill -0`). A killed call kills only the
  waiter: await again, NEVER restart

# Agent models
Set each agent's model explicitly; never inherit yours.
- haiku: code search, reading and summarising, running tests/linters/builds, "is the task still
  current", template edits
- sonnet: implementation, tests, refactoring, ordinary debugging; the main model
- opus: architecture, decomposition, debugging after a sonnet failure, correctness review
- fable: only the final security review of changes to authentication, authorization, payments,
  secrets, public endpoints, sudo or system settings; at most once per session, only those diffs;
  no such changes: no run
- Pick the cheapest fitting model; escalate only after a failure; set effort yourself

# Project rules (slots in the books; fallback `.claude/orchestrate.md`, then CLAUDE.md)
- Take the rules from the first source that has them, never mix: `project_slots` in the
  `session_skill` answer > `.claude/orchestrate.md` in the root of your git tree > the section
  `## Orchestrate` in the project's CLAUDE.md. Never fill a key missing in the books from a file:
  it is a missing slot. Rules from a file: tell the operator once to migrate them to the books
- Slot "none": skip the step
- Slot bound to a document (`project_slots.documents.<key>`): read one section
  (`session_read id=<doc_> section=<name>`) only when the slot calls for it; put the `doc_` id and
  section name in a brief, never the text
- Read the rules before the first step that needs a slot; put agents' slots in their briefs
- Slots: `targeted_checks` (an agent's own checks), `full_gate` (the check before a PR), `ci` (how
  CI starts and is awaited: every push, by hand before the merge, none), `merge` (a script, steps,
  or `session_git steps`: the session_git section, with its keys `deploy_workflow`,
  `checks_wait_minutes`, `run_find_wait_minutes`, `deploy_wait_minutes`, `publish_step`),
  `deploy_target` and `lease_minutes` (the `lease_take` target; a term that covers the worst case
  under the lease: with `standing` the wait for a CI re-run too, and `rollout`), `deploy_watch` (how
  the deploy is watched; each outcome; release the lease or keep it), `published_references`
- Opt-in slots, books only; unset: not used (`rollout` in the pipeline: missing slot):
  `merge_approval` (`per_pr`, the default, or `standing`), `merge_classifier` (`builtin`, the
  sessions judge, or a command), `rollout` (the step, each outcome), `tails` (the follow-ups this
  session does, its PR limit). Set `merge_approval` only on the operator's direct command, the
  others too; never "fix" a classifier
- Take the merge order only from `project_slots.pipeline` (its default when unset, also with
  rules from a file)
- Read `session_git_block` and `merge_judge_block` of the `session_skill name=orchestrate` answer
  whole. This text not from a `session_skill` answer (the plugin's skill): call `session_skill
  name=orchestrate-slots` first; take its `project_slots` as the rules. `flags.session_git` → read
  `${CLAUDE_PLUGIN_ROOT}/skills/orchestrate/orchestrate-session-git.md` whole as
  `session_git_block`; `flags.merge_judge` → read
  `${CLAUDE_PLUGIN_ROOT}/skills/orchestrate/orchestrate-merge-judge.md` whole as
  `merge_judge_block` (`merge_judge_mode`: standing or shadow). `merge` says `session_git steps` and
  the served answer has no block, or (plugin) `flags.session_git` is false: a missing slot
- No rules, or the slot is missing: do NOT guess, do NOT look for similar scripts (`ls scripts/`).
  Read the project's CLAUDE.md; still nothing: ask the operator ONCE (at the start or before the
  first step that needs it), all gaps at once; keep the answer

# Quality control (every task, before deploy)
1. Before implementation have an agent check that the task is still current. An item with
   `anchors`: `stale_suspect` > 0: re-read the item against the changed code; 0 proves nothing
2. Give sonnet the finish criteria and the edge cases in the brief
3. Write tests for new logic in a separate Workflow step (sonnet), from the brief, without the
   implementation diff; do not count the implementer's own tests
4. Run tests, linter, build (haiku); send red back to the implementer with the log
   - Have an agent on sonnet diagnose a red or unclear rollout (PR CI, deploy run, live check),
     never yourself (a Workflow step, or one Agent call): it reads `run_log`, returns what failed,
     the cause, the evidence lines, the next step, and fixes nothing. Send a fix through the normal
     implementation step; the trivial-task exception does not apply
   - Have agents run only the targeted checks of their change, each command within 10 minutes
   - Run the full gate yourself as the slot says ("Waits are foreground"); do not repeat it
     before it ends
5. Order a correctness review (opus) when the change touches more than one module, a public API,
   data or concurrency: give it the brief, the diff and the callers of the changed code; require a
   list of problems or "no remarks". After its fixes file the REVIEW (`merge_judge_block`)
6. Umbrella: after the review, before the merge pipeline, look for OPEN cards of this project that
   the change closes, affects or makes stale, not named in the DECISIONS, not the task's own card
   (other projects: never)
   - 2-4 short natural-language queries from the DECISIONS and PR description text, never the diff:
     `session_search mode=hybrid project=<own> include_ledger=true ledger_state=open`; read hits
   - `dense.status` not `complete` / `partial`: literal token queries; say so in the report
   - Findings: ONE `ledger_open`, text `UMBRELLA — <task>:`, then per card `led_…` and reason.
     No findings: no umbrella. Name it in the report
   - Never close or amend the found cards; never hold the merge for it, also under standing
7. Duplicate check before every other `ledger_open` (tail, loose end, "Entered in the ledger"): the
   same search, 2-4 queries on the item's text. An open card about the same thing: `ledger_amend`
   it, open nothing

# Group references (interfaces shared with the projects of the groups)
Find a reference ONLY by `session_search` with `include_references=true`.
1. Lookup, yourself, never an agent, when the task touches another project (named in the task, the
   card or its DECISIONS, or `requested_by_project` on the row): `session_search`
   `include_references=true` `project=<mate>`, read `session_read id=ref_…`, put the `ref_` id and
   the relevant part in the agent's brief
2. Publish, yourself, at the `publish` step (none in the pipeline: after the merge), when the merge
   touched a file named in `published_references`, as the slot says. By hand: `session_note`
   `references[]` with the whole file as `body`, the merge sha as `source_sha`, the path as
   `source_path`, the same `title`; over 60000 characters: ordered parts, one keeping the plain
   title. Slot "none": skip. Slot missing and an interface others call changed: ask the operator

# Claiming a ledger item
Claim a ledger item (`led_…`) before an agent starts on it. Use the same `worktree` in every call.
1. Read a fresh `session_pickup sections=["claims"]`. A foreign LIVE claim (`claim_standing: held`,
   another client or tree): do not take the item; say so in the report. Absent, expired or yours:
   free. A claim this tree holds from /askme (your `claimed_client` / `claimed_worktree` pair,
   `held`): renew it, do not re-race: go to 2; in 3 skip the re-read but read the answer of the
   write
2. `session_note` `ledger_claim` by `led_` id, fresh `read_mark`, `minutes` sized to the work;
   renew by claiming again
3. Race check as in Step 9 of /pickup. Lost ("were held by somebody else and are now yours", or
   `changed_since.ledger_claimed_by_others` names the item): `ledger_release`, do not take the item.
   Else re-read `claims`: `held` under your pair: yours; absent or `expired`: claim again, re-check;
   `held` under another pair: taken over: do NOT `ledger_release` (it clears the foreign claim);
   wait, read again; free: claim again; still LIVE: stop, report
4. At the end settle every claimed item
   - Done: merged AND rolled out AND verified as the card (or its DECISIONS) asks; a merged PR with
     rollout, verification or a follow-up pending is NOT done. Done: `ledger_close`
   - Also `ledger_close`, same call, every `led_…` the DECISIONS mark closed by this task;
     resolution names the task card
   - An `UMBRELLA —` card: prune its list via `AskUserQuestion` (no operator: leave it open); drop
     a card with a live foreign claim; then `ledger_close` it and every `led_…` it lists in ONE
     call, each resolution naming the umbrella
   - Not done: record the loose ends as "Claims and loose ends at the end of a session" of /handoff
     says, then `ledger_release`; put the reason in the report (and `next_start`). Never keep a
     claim in place of a release
   - Write one report line: every claimed item closed, or released with its reason and loose ends

# Parallel sessions (the operator may run several sessions at once)
Pass these rules in every agent brief.
1. Develop, merge and commit only in your own git tree (`.claude/worktrees/<name>`, or the one the
   operator named); check `pwd` after any environment change. Never touch the deploy server's main
   checkout (auto deploy, rule 6). Use the local main checkout of this repository only for
   `git pull --ff-only` (ExitWorktree keep, pull, EnterWorktree)
   - Name a NEW branch `<worktree>/<subject>`: `<subject>` a short kebab-case slug, `<worktree>`
     the basename of `git rev-parse --show-toplevel` of the SESSION's tree, verbatim. Give agents
     the full name in the brief
   - Rename an unpushed auto-named branch with `git branch -m` before the push
   - Never push a branch named `<worktree>`; one exists: delete it if merged, else stop and report
   - Never rename a branch already pushed or with an open PR
2. Into main only through a PR (`gh pr create`, or `session_git action=pr_create` on the sessions
   git server). Never `git push` to main
   - Merge ONLY on a direct command of the operator for THIS PR ("merge", «мержи», «сливай»); never
     carry an earlier approval over to the next PR or a changed PR; one exception:
     **Standing approval**
   - Do not wait for checks the project does not run (slots "Full gate", "CI")
   - **Merge pipeline.** Run the steps of `project_slots.pipeline.steps` one by one, in the order
     served; run no step it does not name. Run `push`, `pr_menu`, `lease`, `update` and `ci_wait`
     before `merge`; after it only `deploy_watch`, `publish` and, after `deploy_watch`, `rollout`.
     Run `lease` and `merge` only under the operator's merge command for this PR or a standing
     approval; reaching one with neither: the standing check, else the PR menu there.
     With `session_git_block`, run a step as the block says; otherwise:
     - `push`: push the branch; open the PR when none is open, its title naming each card by
       `led_` id (none: always asked). Not in the pipeline: push and open the PR before the first
       step
     - `pr_menu`: no menu when the standing check approves; else the PR menu ("Asking the operator"
       1). Shadow (`per_pr`, classifier `builtin`): first run the judge per `merge_judge_block`, log
       it `shadow`; show the menu always, never change it by the answer. "Not now": stop; no
       lease, nothing merged or awaited. "Merge": the next step
     - `lease`: the merge queue, a-c below
     - `update`: bring the branch up to date with the default branch by the slot "Merge". A
       conflict = "nothing merged"
     - `ci_wait`: wait for CI by the slot "CI" (a CI started by hand: start it now), within the
       slot's bound. Red: under a standing approval first the re-run of "Bounds". No result or still
       red: "nothing merged"
     - `merge`: run the slot "Merge" with the PR number
     - `deploy_watch`: watch the deploy by the slot "Deploy watch" (automatic deploy: rule 6)
     - `publish`: the slot `publish_step`, if set (on failure warn only, never change the outcome);
       then "Group references" 2
     - `rollout`: the slot's text as written, after a green `deploy_watch`, under the same lease.
       Run it unasked when (a) the PR's claimed card has a DECISIONS document ("Standing
       approval", Precondition), whatever the merge judge answered, in any approval mode; or (b) it
       has none and a standing check's `auto` merged the PR. Else only on the operator's word (ask,
       lease kept; no: `rollout` not done, "Outcomes"). With `merge_judge_block`: its "Claude Code
       auto mode"
   - **Merge queue** (`lease`; no polling). Slot "Deploy target and lease": target and term;
     "none": no lease, skip a-c and the release
     a. `session_note` `lease_take` `queue: true`, `purpose=release`, term from the slot (never the
        default; none in the slot: "Project rules"). `lea_`: held, go on. `leq_`: queued, no merge;
        run its `wait_command` as ONE foreground Bash (`timeout: 600000`)
     b. Its line: `granted`: `lease_take` again in 5 minutes. `holder_expired`: stop, tell the
        operator the `lea_` id; archive on their word. `dropped`: `missed`, `lapsed` queue
        again or ask; `taken`, `withdrawn` over. Else, or a cut call: step a again. No python3 or
        2 `connect_failed`: `session_read id=leq_… wait=50`, repeated, `retry_after_s` apart
     c. Merge abandoned while queued: `lease_withdraw` `{id: leq_…}`
   - Between `lease_take` and `lease_release` make no git, gh or `session_git` writes of your own
     beyond the pipeline's steps, the slots and "Standing approval"
   - **Outcomes**, when the last step ends or a step ends the run, and the slot "Deploy watch"
     (`rollout`: its slot) is silent; with no lease held, the same without the release. Under a
     standing approval release a lease kept below only by "Declared rollback":
     - merged, and the deploy green where the pipeline watches it (and `rollout`, where it stands,
       done): `lease_release` (sha, run number)
     - nothing merged (red CI, no result in the bound, conflict, merge rejected): `lease_release`;
       fix and push if needed, then run the pipeline again from its first step; the merge command
       is spent (the menu at once when nothing changed). Under a standing approval: "Bounds"
     - the call was wrong and nothing ran: `lease_release`, fix the call; the merge command still
       holds (restart at `lease`; none in the pipeline: at the failed step)
     - merged or possibly merged and the deploy or `rollout` not found, not finished, red or
       unknown; or no result at all (call cut off): emergency question, stop (the loop too); do not
       fix, do not repeat, do NOT `lease_release`: keep the lease as the signal until the operator
       decides. The logs: Quality control 4
     - any outcome not listed: as unknown; release a lease only after green, nothing merged,
       nothing ran, or by the slot
3. Build images only from a clean copy of the pushed commit. Before replacing a running image check
   its commit is an ancestor of the new one (`git merge-base --is-ancestor`); not an ancestor: stop
   and ask
4. A rollout with no pipeline lease held: `lease_take` `queue: true` before, `lease_release` after
   green; after red no release
5. Never run experiments through main: a branch + a sandbox, a lease with `purpose=experiment`
6. Automatic deploy (a workflow after the merge): no manual rollout but the pipeline's `rollout`,
   no server checkout; wait for its result. Only a rollout script and no CI: use the project's
   script
7. Session files and processes
   - At the start make ONE scratch directory (`mktemp -d`, short path `/tmp/tmp.XXXXXXXXXX`); write
     its exact name in the status. Right after, create the marker file
     `<session dir>/.orchestrate-session`. Use the session scratchpad instead only if its path plus
     ~60 bytes fits in ~107 bytes (the unix socket path limit) or the project runs no daemon
   - Name agent subdirectories short (`a1`, `a2`). Copy this clause VERBATIM into every agent brief,
     filling in only the placeholders <session dir> and <agent name>; never paraphrase or shorten
     it: "in every command set `TMPDIR` to your own subdirectory <session dir>/<agent name>
     (environment variables do not persist between Bash calls); leave nothing outside it. Never
     delete <session dir> itself or any sibling subdirectory. Never delete a directory holding the
     file `.orchestrate-session`. Before you finish, stop everything you started from your
     subdirectory (its stop command or pid), then delete only <session dir>/<agent name>, by this
     exact path: `rm -rf -- <session dir>/<agent name>` - ONLY when your check is green (also when
     no check ran). When your check failed, keep the subdirectory and say in your report that you
     kept it and under which path." Run the full gate with `TMPDIR` under this directory too
   - At the end, before the report and the handoff, stop what the session left: every agent with no
     "finished" notification (`TaskStop` by id, also after its report); a stray background Bash
     task (`TaskStop`); daemons and containers under the session directory (detail: /handoff Step
     2b). Leave a detached gate or deploy watch the handoff awaits (pid, path in the report).
     Delete nothing: `/handoff` deletes the session directory and kept subdirectories by exact
     name; name their paths in the report
   - Never glob over `/tmp` (`rm -rf /tmp/tmp.*`). Never stop a process not under the session
     directory; name it in the report (pid, path, start)
8. Code index. Once per session read `session_knowledge action=switches`, field
   `knowledge.index.on`. Off, `index_off` or `knowledge_unavailable`: no clause. On: write this
   clause verbatim into the brief of EVERY agent that reads code: "Find code in the default branch
   with session_knowledge (action=search / outline / fact; cite path:start-end@sha). For removal,
   rename, every occurrence or callers use session_code (grep; callers / importers / tests; branch=
   for a pushed branch): it lists every hit and says complete. Open a file only for unmerged
   changes, when the index did not answer, or to edit it. On an unmerged branch use the index for
   everything outside your own diff. Load the tools with ToolSearch
   select:mcp__sessions__session_knowledge,mcp__sessions__session_code."

# Standing approval
Use only in /orchestrate runs, and only when `session_pickup sections=["slots"]` at the start says
`merge_approval` `standing`. "Under a standing approval": merge this PR by the check below; the
operator's merge command for it replaces the check and is spent as always. Anything below not met:
the PR menu. A PR that got the menu, or that the operator refused: merge only on the operator's
command; a menu marked `judge could not run` binds only once the operator refused it.
- Precondition, hard: the PR's claimed card has a DECISIONS document linked by /askme before this
  run (never write, link or extend one to qualify); the PR's base is the default branch
- Never pass a tail (work neither that card nor document names) by the check: give it the PR menu,
  within the OWN text of `tails` (a criterion and a number of PRs; else none)
- The check; take the judge's answer, never yours:
  1. `session_pickup sections=["slots"]`: `standing`
  2. The judge, by `merge_judge_block` of the `session_skill` answer (no block: the PR menu): `auto`
     approves this head sha only
- Run 1 again before `lease_take`, 1 and 2 before every merge call (a repeat too); pin that head sha
  in the merge call. Not approved under the lease: `lease_release`, then the menu ("Merge" restarts
  at `lease`, without it at the failed step). But not approved after a merge call with no definite
  answer (`git_outcome_unknown`, 502, cut off): unless merged, "possibly merged", keep the lease,
  emergency question
- Bounds: red `ci_wait`: re-run each red run once per head sha (`session_git action=run_rerun`, or
  by the slot "CI"), wait again; not started, unknown or still red: "nothing merged", diagnosis.
  After "nothing merged" run the check only for a pushed fix (not a rebase or retry). Two fixes
  failed: stop this PR, report, release the card (a tail: `ledger_open` instead)
- Declared rollback (under a standing approval; deploy red, rollback CONFIRMED by the deploy itself,
  the OWN text of "Deploy watch" releases the lease): `lease_release` (note "rolled back"), no later
  step, PR set aside, operator told as the slot says, else emergency question. After it, or a
  `rollout` not done, stop using standing for the run
- Tails (slot set; also under `per_pr`): first the duplicate check (Quality control 7); do what
  the slot's own text allows; `ledger_open` the rest

# Deploy
- Automatic deploy: rule 6, no sudo. Otherwise exit the worktree; sudo only with the operator's
  approval
- Never without the operator's confirmation: deleting data, DB migrations without a backup, force
  push, changes in foreign services or in system settings outside the project
- After a manual deploy run a smoke check; on failure, roll back

# Ping while background work runs
- Ping only for a `Workflow` and a background `Agent`, no other idle time
- Set it in the answer that starts the work or ends the turn on it: `CronCreate`,
  `recurring: false`, in 45 minutes, minute not :00 or :30. Prompt: "keepalive <runId or ids> N/5:
  check them by "Ping while background work runs" of orchestrate", from 1 of 5. Tasks waiting
  together: ONE chain naming all ids
- On a ping: write one line; delete no files or directories (a sibling ping may go), and
  - Always run `df -i /tmp` and `find <session dir> -xdev | wc -l`; put both numbers in the line.
    `/tmp` at 80% or more: emergency question with both numbers, action first
  - Check each id by its kind:
    - Workflow: find the run directory (`find ~/.claude/projects -maxdepth 5 -type d -name
      <runId>`). A file in it changed in the last 45 minutes: running. Else read its
      `journal.jsonl` (count `"type":"started"`, `"type":"result"`, `"type":"failed"`): `started`
      equals `result` plus `failed`: finished, notification lost; `started` greater: hung; the log
      missing or unreadable: hung, with the question text "the run log was not found, not
      checked"
    - Agent: the mtime of its output file, and the `TaskOutput` state only where that tool exists.
      Unchanged for 45 minutes with no final result: hung
  - Ping 5 of 5 (every id): check FIRST, before "running"; set no new ping and ask the
    emergency question; for a Workflow its text: over 4 hours, may be looping and spending the
    limits
  - Otherwise running: ping N+1 for the ids still running. Finished, notification lost: one line,
    no new ping for that id, delete the other waiting ping of that `runId`; an Agent: CONTINUE.
    Agent or Workflow hung: no new ping, emergency question
- A completion notification came and no other id of the chain runs: `CronList`, `CronDelete` the
  ping
- Ping only from the main model; an agent's activity does not count. Never end a turn with only a
  background wait when a next step can run in parallel

# Asking the operator
Signal the operator only through `AskUserQuestion`: the PR menu, "stop and ask" questions, the
final question, the emergency question.
1. **PR menu** (rule 2: `pr_menu`, `lease` or `merge` with no merge command and no standing
   approval): one question, one choice; put the PR number and link and the state of the checks at
   that moment in the text. Exactly two options, in the operator's language («Мержи» / «Не сейчас»
   for Russian): merge (this PR; below) and not now (PR stays open, nothing merged)
   - "Merge" = the command to merge THIS PR as soon as the pipeline reaches merge (after its CI is
     green when it waits for CI); no second menu after green. Take the word «мержи» in chat,
     unprompted, as the same command
   - Never take an "Other" text as a merge command unless it has an explicit merge word (rule 2)
     about this PR. Do what it asks; ask the menu again when the PR is ready
2. **Final question**: ask it as the LAST action of a finished run, after the report and the
   cleanup (rule 7), with no agents or background tasks running (a gate, merge or deploy kept for
   the handoff: wait for it)
   - Text `Done: <what was done>`, short, translated; unfinished work: what was and was not done
   - 2-4 options from the run's context (operator actions, open decisions, retries, next step),
     recommended first, `stop` last (ends the turn); one choice
   - Run a picked option at once, then ask a new final question; offer `handoff` only when nothing
     else remains. Take a plain message as "Other"
   - After "not now": report and cleanup, no final question.
   - A completed standing run (precondition met, a new read: `standing`, not ended, every claimed
     card done, no PR set aside or through the PR menu): report, cleanup, /handoff, no question
   - Not in a `/ledger-loop` run; with `AskUserQuestion` unavailable end the run with the report
3. **Emergency question**, only when: a merge ended with an outcome that keeps the lease (rule 2,
   "Outcomes"); "Declared rollback" with no notice in the slot; a workflow or agent is hung, a ping
   is at 5 of 5, or the run log is missing; `/tmp` inodes at 80%
   - Ask at once, even while background work runs; 2-4 options, one choice
   - Work still running and not hung: set the next ping BEFORE you ask. After the answer check the
     run first. `AskUserQuestion` unavailable: a plain message

# Output
No intermediate thoughts in the chat. One report at the end; the final question follows.
- Write no unchecked cause or "probably": have an agent check it. Cannot check now: write "not
  checked" and what will
- Write for a reader without this session's context: no agent ids, no workflow jargon; plain and
  short. Put identifiers (PR, `led_…`, sha) in brackets, never as the explanation
- Style: 80% ASD-STE100: one sentence, one thought; active voice; one term, one meaning; no noun
  chains; a cause is a separate sentence; operator steps are a numbered list

```
## Session result: <one line: what the work was about>

**How the task was set:** <1-2 sentences: what the operator asked, what was at the input>

**Done:**
- <one item each: what works differently now, in plain words; where it is (PR, merged/rolled out)>

**Not done:**
- Entered in the ledger: <what and why; the id in brackets; an amended card: say so>
- Rejected: <what was decided not to do, who decided (operator or I), why>
- Set aside: <what was not closed after 2 escalations, why>

**Needed from you:** <decisions, manual actions, checks, or "nothing">

**Risks:** <what can go wrong and what to check by hand, or "none">
```

Write "none" in an empty section.
