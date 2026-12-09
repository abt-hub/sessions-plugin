---
name: askme
description: Settle a task with the operator BEFORE any development starts — read the task whole (a ledger item by its `led_` id, a document, or the prompt), say in plain words how you understand it, then ask questions about THIS task ONE at a time, a recommended option first, never a question the code or the books can answer. When none remain, restate the outcome and record it ONCE in ONE `session_note`, a NEW document `DECISIONS — <topic>` linked to the task's ledger card, with the card pointing at it. Offers an optional independent `fable` review for a complex task. Writes no chronicle entry and no code, claims the card at settlement (`ledger_claim`) and does not start development, which starts only on the operator's command. Use at the start of a task that is not yet pinned down, as `/askme [led_… | task text]`.
argument-hint: "[led_… | task text]"
---

- No sessions book tools here (`session_pickup` under any server name; listed but not yet loaded
  counts as present): tell the operator to connect this project (plugin: `/sessions:connect`;
  otherwise the connect command from the sessions cabinet), and stop.

# Askme — settle the task, one question at a time

## Task of the session
The task to settle: $ARGUMENTS

- Empty -> the task the conversation is already about; none -> ask ONE plain question: what is the task
- `led_…` -> that ledger item is the task and the card
- `doc_…` -> `session_read` it whole (a doc of ANOTHER project: with `project=`, and its `ledger_ids` with the same `project=`); `ledger_ids` carry no state, so `session_read` each: exactly one OPEN -> that is the card; two or more -> ask which; none -> the document is the task, with no card yet (name it by title in the card or the DECISIONS document)
- Anything else -> the text IS the task; it has no card

## Does NOT
- Write NO code and start NO development. Development starts only on the operator's command
- Write NO chronicle entry; handoff writes it
- Record along the way: the outcome is written ONCE, in Step 5
- The claim (Step 1, or Step 5 for a task with no card) does not start development: it only marks the card as held by this tree while the task is settled. `/orchestrate` renews it instead of re-racing

## Language
- Operator: the language CLAUDE.md sets. Books (card, document): English
- Never translate a schema enum value (`entry_type`, `status`, `priority`, `kind`): it is refused

## Step 1: Read the task whole
- `session_read id=led_…` WHOLE; a pickup row is only an extract. A card of ANOTHER project needs `project=`; `not_found` in your own books -> ask which project before calling it gone
- A document the item names, or the operator named -> read it whole too
- The card must be OPEN. Closed or dropped -> tell the operator BEFORE Step 2; settle by the operator's word (a new card, Step 5, or stop)
- Hold the newest `read_mark` (one `session_pickup sections=["read_mark"]` if you hold none)
- ALREADY IN WORK, from the same read: a linked document titled `DECISIONS — …`, or `claim_standing` `held` / `expired` by another client or worktree than this one. Fires -> BEFORE Step 2 say what was found and ask (one menu question): stop / extend / settle anew
  - Stop -> write nothing; release only a claim this tree already holds, end
  - Extend -> read that DECISIONS document, ask only what it does not answer, REWRITE the same title in Step 5: a rewrite replaces the body whole, so body = old content + the new Q&A and decisions
  - Settle anew -> a distinguishing word in the new title; never overwrite the old one
- Claim: an OPEN card of THIS project with no live foreign claim -> `ledger_claim` by `led_` id, 240 minutes; race check by `/pickup` Step 9; a lost race, after the release, is a live foreign claim: ask stop / extend / settle anew, settle without a claim. Never claim over a live foreign claim: settle without a claim and report the holder
- A card of another project, or a replaced closed card, is not claimed here; a replaced card becomes a task with no card, claimed by text in Step 5
- Do not read code to invent questions; Step 3 reads it only for a question in hand

### Lookup in the books (mandatory, before the first Step 3 question)
- Compose 2-4 short natural-language queries from the task text (never the raw task text; over
  8192 bytes is refused). Each query runs ONCE, `project=<this project's name>`:
  - `session_search query=<q> mode=hybrid include_ledger=true ledger_state=open_closed include_documents=true chronicle_view=index`
- Plus 1-2 literal queries for the task's key terms (an identifier, a name, a rare word):
  `session_search query=<term> mode=literal include_ledger=true ledger_state=open_closed include_documents=true chronicle_view=index`
- `session_read` each relevant hit whole: closed and open cards, `DECISIONS — …` documents
- Sort the findings:
  - settled: a closed card or a DECISIONS document that already answers part of the task
  - related OPEN cards the task closes, affects or makes stale (not the card being settled)
- `dense.status` not `complete` / `partial`: repeat with literal token queries (`mode=literal`,
  one word or phrase each); tell the operator the lookup ran on words only

## Step 2: Say the topic of task in 2-4 words. Say how you understand the task
- Briefly, in plain words: what is wanted and what the outcome would be
- Add the findings: "found `led_…`: settled X; also closable / affected / stale: `led_…`?"; none -> say none
- No file list, no plan, no solution; the operator corrects this first
- The topic: 2-4 words in the operator's language, as said. Say it as plain text, and write it as one line to `<scratchpad>/session-title`, where `<scratchpad>` is the session's scratchpad directory that Claude Code names in its system prompt. The sessions hook names the session after it on the operator's next typed message (the remote view loses the plain-text line); without the hook the file does nothing. No scratchpad named -> skip the file, say the topic only
- The restated understanding stays plain text, before the first question. No topic tag in `AskUserQuestion` questions
- Then go straight to the first question; do not ask permission to ask

## Step 3: Ask, ONE question at a time
- ONE question per call, the next only after the answer: an answer can remove a question or create one
- Only about THIS task: what it should do, what is in and out, what to do when two things conflict, what counts as done. Not the process, not taste the project's style settles
- Never ask what the code or the books answer: look it up first, then at most say what you found
- One question per related OPEN card from the lookup: the task closes it, affects it, or leaves it
  - "Closes" -> the card is FOLDED into the settled task (Step 5): closed there, never claimed, never named in a PR title
  - A card of another project, or under a live foreign claim, cannot be folded: ask only whether it is affected or left alone
- A question must be understandable on its own: say in plain words what is decided and what each option changes. When it is about text, show that text first, in the operator's language
- Options -> a menu via `AskUserQuestion`: one question per call, one choice, 2-4 options, the recommended option FIRST with `(Recommended)` at the end of its label, a short `header`, all in the operator's language. `Other` free text stands as given
- No sensible option -> say so plainly
- Plain text only for a genuinely open question, or when `AskUserQuestion` is not available. Never repeat the menu's options as text
- A settled point is not asked again. An answer that changes the understanding -> one sentence on how, and go on
- "Whatever you think" -> take the recommended option, note a DEFAULT TAKEN with the one reason

## Step 3b: Independent review (optional)
- Runs when no questions remain AND the task is complex (more than one module, a public API, data, concurrency, security, a large change) OR the operator asked for a review; else skip it, nothing changes
- Ask ONE `AskUserQuestion` menu question (Step 3 form): "Send to a fable subagent for critique and proposals?", options Yes (Recommended) / No, in the operator's language
- No -> go to Step 4
- Yes -> spawn a fresh `Agent` with `model: fable`, always
  - Never `opus`, never the built-in `/advisor`: it reads the whole transcript, is anchored on the conversation and leaves nothing in the books
- Brief for the reviewer:
  - the card (`led_` text)
  - the draft DECISIONS as settled so far: task as understood, questions and answers, decisions, defaults (nothing is recorded yet)
  - a short approach sketch by you: which modules and data are touched; the sketch is NOT written to the books
  - code access through `session_knowledge`
  - do not relitigate settled decisions without a concrete defect
  - return a list of proposals, or none
- Each proposal -> one Step 3 question to the operator, one per call; an accepted proposal becomes a decision
- Record in Step 5 only, under "Questions and answers"

## Step 4: Restate the outcome
- After Step 3b, or when it is skipped: briefly the outcome as settled, the decisions, the defaults taken. Invite correction; nothing is recorded yet
- Order: restate, take corrections (a correction is an answer; restate again if the outcome changed), THEN write
- Do not start development or offer it as next; do not say "recorded" yet

## Step 5: Record it ONCE
- ONE `session_note`, at the end, with the newest `read_mark`. What is not settled is not a decision; a compaction before this step means asking again, never half a settlement
- A NEW document (except under extend) titled `DECISIONS — <topic>` (the card's topic, in a few words), first line naming the card by `led_` id, or the task when the card is opened in this same call (no id yet), four sections in order:
  - **The task as understood** — as told to the operator, as corrected
  - **Questions and answers** — each with the answer given, in order; each review proposal too, marked "(review)", with the answer, rejected ones included
  - **Decisions** — what the answers settled, one per line; one line per related open card
    (`led_…`: closed by this task (folded) / covered, left open / affected / left alone, as the operator decided)
  - What a folded card asks beyond the main card -> one decision each, naming the card's `led_` id
  - A card covered but not closable (another project's, or a live foreign claim) -> `led_…: covered, left open: <reason>`
  - **Defaults taken** — each with its reason; `none` when none
- Before the write, check the title is not taken (`session_search` `include_documents=true`, in the books it will land in); taken -> a distinguishing word, except under "extend"
- The document is never written unlinked

### The task has a card
- Reuse it; never open a second
- This project's card -> `documents[]` linked by `ledger_ids`
- Another project's card -> `document_request[]` into that project; `ledger_amend` needs `project=` and reaches only an item your project filed there; no claim; if the amend misses, say so, the document still links
- Pointer: `ledger_amend` on the card with `edits` (not `text`), `old` from a FRESH re-read of the card taken just before the write, adding the line `Decisions: see the document titled "DECISIONS — <topic>".` (extend: the line is already there, add none)
- Same `ledger_amend` `edits`: one added line per folded card, `Also covers led_…: <one phrase>`
- Folded cards: `ledger_close` each in the same call, resolution `Folded into led_<main>; see "DECISIONS — <topic>".` Re-read each just before; a live foreign claim or another project -> not closed, `covered, left open`
- Renew the claim (240 minutes) in the same call only for a card of this project claimed by this tree in Step 1, and when that re-read shows no live foreign claim

### The task has no card
- ONE `ledger_open` naming the task briefly, priority by the operator's word or the task's weight, with the same pointer line, and the document linked by `ledger_open_index: [0]`, in the same call
- Folded cards: `ledger_close` each in the same call, resolution `Folded into the card opened with "DECISIONS — <topic>".` (no id yet); the new card gets one `Also covers led_…: <one phrase>` line each
- Claim it in that call by `text`

### After the write
- Read the response; a refused write is nothing recorded: fix and repeat, never report it as recorded
- Report: the document title, the card (`led_` id), what the amend or open did, and the claim "held by this tree until <time>" (a takeover or a foreign holder is named instead; another project's card carries none)
- Name each folded card (`led_…`, closed) and each card covered but left open, with the reason; the operator hears both
- Then wait. Do not start development, no chronicle entry

## Never
- Two questions at once, or what a file or the books answer
- Write code, edit the repository, open a branch
- Start development because the card is claimed
- Record before the settlement is complete, or twice
- Review with `opus` or `/advisor`
- Record review proposals outside "Questions and answers"
- Put the decisions in the card: the card is one line that points (plus the `Also covers` lines), the document holds the text
- Claim a folded card, or leave one folded without `ledger_close`
