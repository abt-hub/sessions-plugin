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
- Usually /orchestrate follows /askme: the task is the ledger item (`led_…`) it settled; read the
  item and its DECISIONS document whole with `session_read`, claim it (section "Claiming a ledger
  item")
- No task in the conversation: ask ONE question, "what is the task?"; start nothing before it

# Role
This window is an agent orchestrator. Do not touch other projects.
- Invoking this skill IS the operator's opt-in to multi-agent orchestration: run the work through
  the Workflow tool (load `workflow-authoring` first)
- Skipping a Workflow, or doing an agent's work yourself (reading code, logs, diffs, editing,
  running tests), needs the operator's explicit OK through `AskUserQuestion` first. Exceptions: a
  trivial task (a typo, a one-line doc fix), and the full gate (Quality control
  4)
- Agents read code, logs and diffs and return a short summary (done, failed, risks); brief them
  shortly
- Decide yourself; ask only when a decision is impossible. A task not closed after 2 escalations:
  set it aside, describe it in the report
- Write to the operator in the language the project's CLAUDE.md sets (status lines, questions, menu
  labels, the report); English texts quoted here are templates: translate them

# When to continue, when to stop
- Continue when a step needs no decision; status + next action = one message
- Stop and ask only when you cannot go on, or before an irreversible step (deleting data, force
  push, changes outside this repository)

# Waits are foreground
Every wait of the main session is foreground: `ci_wait`,
`deploy_watch`, the run find, the queue wait, the full gate (a Workflow or background Agent:
"Ping while background work runs"). No `run_in_background` or background `Monitor`; no turn ends
inside a wait. Over 10 minutes: a CHAIN of foreground Bash calls (`timeout: 600000`,
`timeout 540` inside) until the result or the slot's bound; `session_git` waits: the `run_wait`
series of "Waiting on a run"
- A long process (full gate, deploy-watch script) starts DETACHED, files in the session dir:
  `setsid sh -c 'echo $$ > <n>.pid; <cmd>; echo $? > <n>.rc' < /dev/null > <n>.log 2>&1 &`;
  the chain awaits `<n>.rc` or a dead pid (until-loop, `kill -0`). A killed call kills only
  the waiter: await again, NEVER restart

# Agent models (state the model explicitly, never inherit yours)
- haiku: code search, reading and summarising, running tests/linters/builds, "is the task still
  current", template edits
- sonnet: implementation, tests, refactoring, ordinary debugging; the main model
- opus: architecture, decomposition, debugging after a sonnet failure, correctness review
- fable: only the final security review of changes to authentication, authorization, payments,
  secrets, public endpoints, sudo or system settings; at most once per session, only the diffs of
  those places; no such changes, no run
- Start with the cheapest model that fits; escalate only after a failure; set agent effort yourself

# Project rules (slots in the books; fallback `.claude/orchestrate.md`, then CLAUDE.md)
- Lookup, first hit wins, no mixing: `project_slots` in the `session_skill` answer >
  `.claude/orchestrate.md` in the root of your git tree > the section `## Orchestrate` in the
  project's CLAUDE.md. A key missing in the books is NOT filled from a file: it is a missing slot.
  Rules from a file: tell the operator once to migrate them to the books
- Slot "none": skip the step, not a gap
- A slot may bind a document (`project_slots.documents.<key>`): read one section
  (`session_read id=<doc_> section=<name>`) only when the slot calls for it; a brief gets the `doc_`
  id and section name, never the text
- Read the rules before the first step that needs a slot. Agents do not: put their slots in the
  brief
- Slots: `targeted_checks` (an agent's own checks), `full_gate` (the check before a PR), `ci` (how
  CI starts and is awaited: every push, by hand before the merge, none), `merge` (a script, steps,
  or `session_git steps`: the session_git section, with its keys `deploy_workflow`,
  `checks_wait_minutes`, `run_find_wait_minutes`, `deploy_wait_minutes`, `publish_step`),
  `deploy_target` and `lease_minutes` (the `lease_take` target; a term that covers the worst case
  under the lease: with `standing` the wait for a CI re-run too, and `rollout`), `deploy_watch` (how
  the deploy is watched; each outcome; release the lease or keep it), `published_references`
- Opt-in slots, books only; not set = not used (`rollout` in the pipeline: a missing slot):
  `merge_approval` (`per_pr`, the default, or `standing`), `merge_classifier` (`builtin`, the
  sessions judge, or a command), `rollout` (the step, each outcome), `tails` (the follow-ups this
  session does, its PR limit). Set `merge_approval` only on the operator's direct command, the
  others too; never "fix" a classifier
- The merge order is not part of this lookup: it is always `project_slots.pipeline` (the default
  when the slot is not set, also when the rules come from a file)
- The session_git and merge-judge sections come in the `session_skill name=orchestrate` answer
  (`session_git_block`, `merge_judge_block`): read each whole. This text did not come from a
  `session_skill` answer (the plugin's skill): call `session_skill name=orchestrate-slots` first;
  its `project_slots` are the rules. `flags.session_git` → read
  `${CLAUDE_PLUGIN_ROOT}/skills/orchestrate/orchestrate-session-git.md` whole as
  `session_git_block`; `flags.merge_judge` → read
  `${CLAUDE_PLUGIN_ROOT}/skills/orchestrate/orchestrate-merge-judge.md` whole as
  `merge_judge_block` (`merge_judge_mode`: standing or shadow). `merge` says `session_git steps` and
  the served answer has no block, or (plugin) `flags.session_git` is false: a missing slot
- No rules, or the slot is missing: do NOT guess, do NOT look for similar scripts (`ls scripts/`).
  Read the project's CLAUDE.md; still nothing: ask the operator ONCE (at the start or before the
  first step that needs it), all gaps together. Keep the answer for the session

# Quality control (every task, before deploy)
1. Before implementation the agent checks that the task is still current (the orchestrator claims a
   ledger item first). An item with `anchors`: `stale_suspect` > 0 = the code changed, re-read the
   item against it; 0 proves nothing
2. Sonnet gets the finish criteria and the edge cases in the brief
3. Tests for new logic: a separate Workflow step (sonnet), from the brief, without the
   implementation diff; the implementer's own tests do not count
4. Tests, linter, build (haiku). Red goes back to the implementer with the log
   - A red or unclear rollout (PR CI, deploy run, live check) is diagnosed by an agent on sonnet,
     never by the orchestrator (a Workflow step, or one Agent call): it reads `run_log`, returns
     what failed, the cause, the evidence lines, the next step, and fixes nothing. A fix goes
     through the normal implementation step; the trivial-task exception does not cover this
   - Agents run only the targeted checks of their change; each command fits 10 minutes
   - The orchestrator runs the full gate as the slot says ("Waits are foreground"); not
     repeated before it ends
5. Correctness review (opus) when the change touches more than one module, a public API, data or
   concurrency: it gets the brief, the diff and the callers of the changed code; the answer is a
   list of problems or "no remarks". After its fixes file the REVIEW
   (`merge_judge_block`)

# Group references (interfaces shared with the projects of the groups)
A reference is found ONLY by `session_search` with `include_references=true`.
1. Lookup (orchestrator only; agents do not search the books), when the task touches another
   project (named in the task, the card or its DECISIONS, or `requested_by_project` on the row):
   `session_search` `include_references=true` `project=<mate>`, read `session_read id=ref_…`, put
   the `ref_` id and the relevant part in the agent's brief
2. Publishing (orchestrator), at the `publish` step (none in the pipeline: after the merge), when
   the merge touched a file named in `published_references`, as the slot says. By hand:
   `session_note` `references[]` with the whole file as `body`, the merge
   sha as `source_sha`, the path as `source_path`, the same `title` (rewrites in place); over 60000
   characters: ordered parts, one keeping the plain title. Slot "none": skip. Slot missing and an
   interface others call changed: ask the operator

# Claiming a ledger item
The orchestrator claims a ledger item (`led_…`) before an agent starts. A claim is advisory ("claim
first, check after"). Use the same `worktree` in every call.
1. Fresh `session_pickup sections=["claims"]`. A foreign LIVE claim (`claim_standing: held`, another
   client or tree): do not take the item, say so in the report. Absent, expired or yours: free. A
   claim this tree holds from /askme (your `claimed_client` / `claimed_worktree` pair, `held`) is
   renewed, not re-raced: go to 2; in 3 skip the re-read but read the answer of the write
2. `session_note` `ledger_claim` by `led_` id, fresh `read_mark`, `minutes` sized to the work
   (default 240, maximum 1440; renew by claiming again); the same call carries the /askme claim on
3. Race check as in Step 9 of /pickup. Lost ("were held by somebody else and are now yours", or
   `changed_since.ledger_claimed_by_others` names the item): `ledger_release`, do not take the item.
   Else re-read `claims`: `held` under your pair: yours; absent or `expired`: claim again, re-check;
   `held` under another pair: taken over: do NOT `ledger_release` (it clears the foreign claim),
   wait, read again; free: claim again; still LIVE: stop, report
4. At the end every claimed item is done or not done
   - Done = the card's outcome is reached: merged AND rolled out AND verified as the card (or its
     DECISIONS) asks. A merged PR with rollout, verification or a follow-up pending is NOT done.
     Done: `ledger_close`
   - Not done: record the loose ends as "Claims and loose ends at the end of a session" of /handoff
     says, then `ledger_release`; the reason goes in the report (and `next_start`). Never keep a
     claim alive in place of a release
   - One report line: every claimed item is closed, or released with its reason and loose ends

# Parallel sessions (the operator may run several sessions at once)
Agents do not see this skill: pass these rules in the brief.
1. Develop, merge and commit only in your own git tree (`.claude/worktrees/<name>`, or the one the
   operator named); check `pwd` after any environment change. Auto deploy (rule 6): never
   touch the deploy server's main checkout, only the deploy script moves it.
   The local main checkout of this repository is only for `git pull --ff-only` (ExitWorktree keep,
   pull, EnterWorktree)
2. Into main only through a PR (`gh pr create`, or `session_git action=pr_create` on the sessions
   git server). Never `git push` to main
   - Merge ONLY on a direct command of the operator for THIS PR ("merge", «мержи», «сливай»); an
     earlier approval does not carry over to the next PR or a changed PR; one exception:
     **Standing approval**
   - Do not wait for checks the project does not run (slots "Full gate", "CI")
   - **Merge pipeline.** Run the steps of `project_slots.pipeline.steps` one by one, in the order
     served; run no step it does not name. `default: true`: the slot `merge_pipeline` is not set.
     `push`, `pr_menu`, `lease`, `update` and `ci_wait` always precede `merge`; after it only
     `deploy_watch`, `publish` and, after `deploy_watch`, `rollout` stand.
     `lease` and `merge` run only under the operator's merge command for this PR or a standing
     approval; neither yet when one comes up: the standing check, else the PR menu there. With
     `session_git_block`, a step runs as the block says; otherwise:
     - `push`: push the branch; open the PR when none is open, its title naming each card by
       `led_` id (none: always asked). Not in the pipeline: push and open the PR before the first
       step
     - `pr_menu`: no menu when the standing check approves; else the PR menu ("Asking the operator"
       1). Shadow (`per_pr`, classifier `builtin`): first run the judge per `merge_judge_block`, log
       it `shadow`; the menu is shown always, the answer never changes it. "Not now": stop; no
       lease, nothing merged or awaited. "Merge": the next step (the command stays valid while you
       wait)
     - `lease`: the merge queue, a-c below
     - `update`: bring the branch up to date with the default branch by the slot "Merge". A
       conflict = "nothing merged"
     - `ci_wait`: wait for CI by the slot "CI" (a CI started by hand starts now), within the slot's
       bound. Red: under a standing approval first the re-run of "Bounds". No result or still
       red: "nothing merged"
     - `merge`: run the slot "Merge" with the PR number (every `ci_wait` and `update` came before
       it)
     - `deploy_watch`: watch the deploy by the slot "Deploy watch" (automatic deploy: rule 6)
     - `publish`: the slot `publish_step`, if set (a warning only, never changes the outcome); then
       "Group references" 2
     - `rollout`: its slot, after a green `deploy_watch`, under the same lease; with
       `merge_judge_block`: "Rollout"
   - **Merge queue** (`lease`; no polling). Slot "Deploy target and lease": target and term;
     "none": no lease, skip a-c and the release
     a. `session_note` `lease_take` `queue: true`, `purpose=release`, term from the slot (never the
        default: EXPIRED mid-merge; none in the slot: "Project rules"). `lea_`: held, go on.
        `leq_`: queued, no merge; ignore the answer's `monitor`
     b. `session_read id=leq_… wait=50`, repeated, until `standing` is not `waiting`. `granted`:
        `lease_take` again within 5 minutes. `holder_expired`: stop, tell the operator the `lea_`
        id; on their word `lease_archive` + `lease_take` `queue: true` in one `session_note`.
        `missed`, `lapsed`: queue again or tell the operator. `taken`, `withdrawn`: over
     c. Merge abandoned while queued: `lease_withdraw` `{id: leq_…}`
   - Between `lease_take` and `lease_release` no git, gh or `session_git` writes of your own beyond
     the pipeline's steps, the slots and "Standing approval"
   - **Outcomes**, when the last step ends or a step ends the run, and the slot "Deploy watch"
     (`rollout`: its slot) is silent; with no lease held, the same without the release. Under a
     standing approval a lease kept below is released only by "Declared rollback":
     - merged, and the deploy green where the pipeline watches it (and `rollout`, where it stands,
       done): `lease_release` (sha, run number)
     - nothing merged (red CI, no result in the bound, conflict, merge rejected): `lease_release`;
       fix and push if needed, then run the pipeline again from its first step; the merge command
       is spent (the menu at once when nothing changed). Under a standing approval: "Bounds"
     - the call was wrong and nothing ran: `lease_release`, fix the call; the merge command still
       holds (restart at `lease`; none in the pipeline: at the failed step)
     - merged or possibly merged and the deploy or `rollout` not found, not finished, red or
       unknown; or no result at all (call cut off): emergency question, stop (the loop too); do not
       fix, do not repeat, do NOT `lease_release`: the lease stays as the signal until the operator
       decides. An agent on sonnet reads the failed logs (Quality control 4)
     - any outcome not listed: as unknown; a lease is released only after green, nothing merged,
       nothing ran, or by the slot
3. Build images only from a clean copy of the pushed commit. Before replacing a running image check
   its commit is an ancestor of the new one (`git merge-base --is-ancestor`); if not, it rolls back
   somebody else's work: stop and ask
4. A rollout with no pipeline lease held takes one: `lease_take` `queue: true` before,
   `lease_release` after green; after red no release
5. Experiments never go through main: a branch + a sandbox, a lease with `purpose=experiment`
6. Automatic deploy (a workflow after the merge; the merge IS the deploy): no manual rollout but
   the pipeline's `rollout`, no server checkout; wait for its result. Only a rollout script and no
   CI: use the project's script
7. Everything the session and its agents leave on the machine must be provable to the session
   - At the start make ONE scratch directory (`mktemp -d`, short path `/tmp/tmp.XXXXXXXXXX`); write
     its exact name in the status (a compaction loses it). Right after, create the marker file
     `<session dir>/.orchestrate-session`. A daemon's unix socket path holds ~107 bytes and tests
     add ~60: a longer path makes socket tests skip and the check goes green silently; use the
     session scratchpad only if no daemon or its path plus ~60 bytes fits
   - Name agent subdirectories short (`a1`, `a2`). Copy this clause VERBATIM into every agent brief,
     filling in only the placeholders <session dir> and <agent name>; never paraphrase or shorten it
     (a paraphrase once made an agent delete the session directory): "in every command set `TMPDIR`
     to your own subdirectory <session dir>/<agent name> (environment variables do not persist
     between Bash calls); leave nothing outside it. Never delete <session dir> itself or any sibling
     subdirectory. The file `.orchestrate-session` marks the session: a directory holding that
     marker is never deleted by you. Before you finish, stop everything you started from your
     subdirectory (its stop command or pid), then delete only <session dir>/<agent name>, by this
     exact path: `rm -rf -- <session dir>/<agent name>` - ONLY when your check is green (also when
     no check ran). When your check failed, keep the subdirectory and say in your report that you
     kept it and under which path." Run the full gate with `TMPDIR` under this directory too
   - At the end, before the report and the handoff, stop what the session left: every agent with no
     "finished" notification (`TaskStop` by id, NO exception: a delivered report does not mean it
     ended); a stray background Bash task (`TaskStop`); daemons and containers under the session
     directory (detail: /handoff Step 2b). A detached gate or deploy watch the handoff awaits stays
     (pid, path in the report). Delete nothing: `/handoff` deletes the session
     directory and kept subdirectories by exact name; name their paths in the report
   - Never a glob over `/tmp` (`rm -rf /tmp/tmp.*`): it deletes a neighbouring gate's live files. A
     process not under the session directory is not yours: name it in the report (pid, path, start)
8. Code index. Once per session read `session_knowledge action=switches`, field
   `knowledge.index.on`. Off, `index_off` or `knowledge_unavailable`: no clause. On: write this
   clause verbatim into the brief of EVERY agent that reads code: "Find code in the default branch
   with session_knowledge (action=search / outline / fact; cite path:start-end@sha). For removal,
   rename, every occurrence or callers use session_code (grep; callers / importers / tests; branch=
   for a pushed branch): it lists every hit and says complete. Open a file only for unmerged
   changes, when the index did not answer, or to edit it. Load the tools with ToolSearch
   select:mcp__sessions__session_knowledge,mcp__sessions__session_code." An agent on an unmerged
   branch still uses the index for everything outside its own diff

# Standing approval
Opt-in, /orchestrate runs only: `session_pickup sections=["slots"]` at the start says
`merge_approval` `standing`. "Under a standing approval" = this PR goes by the check below; the
operator's merge command for it replaces the check and is spent as always. Anything below not met:
the PR menu. Once a PR got the menu, or the operator said no to it, only his command merges it;
a menu marked `judge could not run` binds only once he said no to it.
- Precondition, hard: the PR's claimed card has a DECISIONS document linked by /askme before this
  run (never write, link or extend one to qualify); the PR's base is the default branch
- A tail (work neither that card nor document names) never goes by the check: it gets the PR menu,
  within the OWN text of `tails` (a criterion and a number of PRs; else none)
- The check; the answer is the judge's, never yours:
  1. `session_pickup sections=["slots"]`: `standing`
  2. The judge, by `merge_judge_block` of the `session_skill` answer (served only while the
     effective approval is `standing`; no block: the PR menu): `auto` approves this head sha only
- Run 1 again before `lease_take`, 1 and 2 before every merge call (a repeat too), which must
  pin that head sha. Not approved under the lease: `lease_release`, then the menu ("Merge" restarts
  at `lease`, without it at the failed step). But not approved after a merge call with no definite
  answer (`git_outcome_unknown`, 502, cut off): unless merged, "possibly merged", keep the lease,
  emergency question
- Bounds: red `ci_wait`: re-run each red run once per head sha (`session_git action=run_rerun`, or
  by the slot "CI"), wait again; not started, unknown or still red: "nothing merged", diagnosis.
  After "nothing merged" the check is only for a pushed fix (a rebase or retry is none). Two fixes
  failed: stop this PR, report, release the card (a tail: `ledger_open` instead)
- Declared rollback (under a standing approval; deploy red, rollback CONFIRMED by the deploy itself,
  the OWN text of "Deploy watch" releases the lease): `lease_release` (note "rolled back"), no later
  step, PR set aside, operator told as the slot says, else emergency question. It, or a `rollout`
  not done, ends standing for the run
- Tails (slot set; also under `per_pr`): first search the ledger for a duplicate (`session_search
  include_ledger=true`); do what the slot's own text allows; `ledger_open` the rest

# Deploy
- Automatic deploy: rule 6, no sudo. Otherwise exit the worktree; sudo only with the operator's
  approval
- Forbidden without the operator's confirmation: deleting data, DB migrations without a backup,
  force push, changes in foreign services or in system settings outside the project
- After a manual deploy: a smoke check; on failure, a rollback

# Ping while background work runs
Claude Code compacts the session after 54 idle minutes at 200K+ tokens of context, background work
included; a ping postpones it.
- Only for a `Workflow` and a background `Agent`, no other idle time
- Set it in the answer that starts the work or ends the turn on it: `CronCreate`,
  `recurring: false`, in 45 minutes, minute not :00 or :30. Prompt: "keepalive <runId or ids> N/5:
  check them by "Ping while background work runs" of orchestrate", from 1 of 5. Tasks waiting
  together: ONE chain naming all ids
- A ping came: one line; the ping deletes no files or directories (deleting the other waiting ping
  of the same `runId` stays allowed), and
  - Always run `df -i /tmp` and `find <session dir> -xdev | wc -l`; put both numbers in the line.
    `/tmp` at 80% or more: emergency question with both numbers, action first
  - Check each id by its kind:
    - Workflow: find the run directory (`find ~/.claude/projects -maxdepth 5 -type d -name
      <runId>`). A file in it changed in the last 45 minutes: running. Else read its
      `journal.jsonl` (count `"type":"started"`, `"type":"result"`, `"type":"failed"`): `started`
      equals `result` plus `failed`: finished, notification lost; `started` greater: hung; the log
      missing or unreadable: hung, with the question text "the run log was not found, not
      checked"
    - Agent: the mtime of its output file (the path the launch result gave), and the `TaskOutput`
      state only where that tool exists. Unchanged for 45 minutes with no final result: hung
  - Ping 5 of 5 (for every id) comes FIRST, before "running": set no new ping and ask the emergency
    question; for a Workflow its text: over 4 hours, may be looping and spending the limits
  - Otherwise running: ping N+1 for the ids still running. Finished, notification lost: one line,
    no new ping for that id, delete the other waiting ping of that `runId`; an Agent: CONTINUE.
    Agent or Workflow hung: no new ping, emergency question
- A completion notification came and no other id of the chain runs: `CronList`, `CronDelete` the
  ping
- A ping cannot stop a hung run: the operator decides. The ping is the main model's own move (an
  agent does not extend the main cache). Never end a turn with only a background wait when a next
  step can run in parallel

# Asking the operator
Only a pending `AskUserQuestion` marks a session in the operator's sidebar; an idle session shows
nothing. Signal the operator only through it: the PR menu, "stop and ask" questions, the final
question, the emergency question.
1. **PR menu** (rule 2: `pr_menu`, `lease` or `merge` with no merge command and no standing
   approval): one question, one choice; the text has the PR number and link and the state of the
   checks at that moment. Exactly two options, in the operator's language («Мержи» / «Не сейчас»
   for Russian): merge (this PR; below) and not now (PR stays open,
   nothing merged)
   - "Merge" = the command to merge THIS PR as soon as the pipeline reaches merge (after its CI is
     green when it waits for CI); no second menu after green. The word «мержи» in chat,
     unprompted, is the same command
   - An "Other" text is NOT a merge command unless it has an explicit merge word ("merge", «мержи»,
     «сливай») about this PR. Do what it asks; ask the menu again when the PR is ready
2. **Final question**: the LAST action of a finished run, after the report and the cleanup (rule 7),
   with no agents or background tasks running (a gate, merge or deploy kept for the handoff: wait
   for it)
   - Text `Done: <what was done>`, short, translated; unfinished work: what was and was not done
   - 2-4 options from the run's context (operator actions, open decisions, retries, next step),
     recommended first, `stop` last (ends the turn); one choice
   - A picked option runs at once, then a new final question; `handoff` only when nothing else
     remains. A plain message = "Other"
   - After "not now": report and cleanup, no final question. After "merge": the whole pipeline, then
     report, cleanup, the final question
   - A completed standing run (precondition met, a new read: `standing`, not ended, every claimed
     card done, no PR set aside or through the PR menu): report, cleanup, /handoff, no question
   - Not for a `/ledger-loop` run; with `AskUserQuestion` unavailable the run ends with the report
3. **Emergency question**, only when: a merge ended with an outcome that keeps the lease (rule 2,
   "Outcomes"); "Declared rollback" with no notice in the slot; a workflow or agent is hung, a ping
   is at 5 of 5, or the run log is missing; `/tmp` inodes at 80%
   - Ask at once, even while background work runs; 2-4 options, one choice
   - While it is open no ping fires and it does not close by itself: if the work is still running
     and not hung, set the next ping BEFORE you ask. After the answer check the run first.
     `AskUserQuestion` unavailable: a plain message

# Output
No intermediate thoughts in the chat. One report at the end; the final question follows it.
- Give the operator only guesses you have checked: before writing a cause or "probably", have an
  agent check it (run it, measure it, or read the code). Cannot check now: write "not checked"
  and what will
- The report must read without the context of this session: no agent ids, no workflow jargon; plain
  and short. Identifiers (PR, `led_…`, sha) go in brackets, never in place of the explanation. Write
  it and its headings in the language the project's CLAUDE.md sets for the operator (the template is
  English)
- Style: 80% ASD-STE100: one sentence, one thought (instruction up to 20 words, description up to
  25); active voice, imperative for instructions; one term, one meaning; no chains of nouns; a cause
  is a separate sentence; steps for the operator are a numbered list. The other 20% is freedom

```
## Session result: <one line: what the work was about>

**How the task was set:** <1-2 sentences: what the operator asked, what was at the input>

**Done:**
- <one item each: what works differently now, in plain words; where it is (PR, merged/rolled out)>

**Not done:**
- Entered in the ledger: <what and why; the id in brackets>
- Rejected: <what was decided not to do, who decided (operator or I), why>
- Set aside: <what was not closed after 2 escalations, why>

**Needed from you:** <decisions, manual actions, checks, or "nothing">

**Risks:** <what can go wrong and what to check by hand, or "none">
```

An empty section is "none", never dropped: absence reads as "forgot".
