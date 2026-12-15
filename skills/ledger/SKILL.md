---
name: ledger
description: "File ONE item on this project's pending ledger from the operator's text, fast and without investigation — ONE `session_note` call with ONE `ledger_open`, in the current project only, priority chosen from the text alone, no claim, no anchors. Use as `/ledger <text>`, or when asked in words to add a task to the ledger (\"add a task to the ledger: ...\")."
argument-hint: "<text of the item>"
---

- No sessions book tools here (`session_pickup` under any server name; listed but not yet loaded
  counts as present): tell the operator to connect this project (plugin: `/sessions:connect`;
  otherwise the connect command from the sessions cabinet), and stop.

# Ledger — file one item, nothing else

## Text
- The text to file: $ARGUMENTS

- Empty text (or no text in the request) -> reply with ONE line saying there is nothing to file; write nothing
- A request in words -> the text is what follows the request ("add a task to the ledger: ...")

## Call
- ONE `session_note` call with ONE `ledger_open` item; nothing else in the call
- File in the current project only: never `ledger_request`
- No investigation: read no code, files or books; ask no clarifying question
- `ledger_open.text`: the operator's text, light cleanup only (typos, whitespace); add nothing
- Language of the text: the books' language set by the project's CLAUDE.md (English when it sets none)
- Text in another language: translate close to the original; keep identifiers, paths, sha, ids as they are
- `ledger_open.priority`: pick from the text alone, ONE of `CRITICAL`, `SECURITY`, `HIGH`, `MEDIUM`, `LOW`, `NIT`; never null; never ask
- There is no priority argument: a priority written in the text is a hint, not an argument
- No anchors: no `anchors`, no `long_lived`, no `start_on`, no `blocked_by`
- No `ledger_claim`
- `read_mark`: REQUIRED; pass the newest one held in this conversation; hold none -> ONE `session_pickup sections=["read_mark"]` first

## Reply
- ONE line in the operator's language: the `led_` id and the chosen priority
- Call refused -> ONE line with the refusal; no retry with a different shape
