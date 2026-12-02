"""UserPromptSubmit hook: name the Claude Code session after the /askme topic.

Run as ``python3 -I session_title.py``. /askme writes the task's topic to
``<scratchpad_dir>/session-title``; on the operator's next typed message this hook prints it as
the session title (``<prefix> / <topic>``) and records the topic it applied in
``<scratchpad_dir>/session-title.applied``. A topic already applied is not printed again, so a
manual /rename stands until a NEW topic is written.

Reads the hook JSON on stdin and writes nothing but that one file (via a temporary sibling) in
``scratchpad_dir``. Sends nothing anywhere. Standard library only. Any error prints nothing and
exits 0: the hook never blocks a prompt.
"""

from __future__ import annotations

import contextlib
import json
import os
import sys
from pathlib import Path

EVENT = "UserPromptSubmit"
TITLE_FILE = "session-title"
APPLIED_FILE = "session-title.applied"
MAX_TOPIC = 80
MAX_READ = 4096


def read_text(path: Path) -> str:
    """The first ``MAX_READ`` bytes of a file, decoded; ``""`` when it is missing or unreadable."""
    try:
        with path.open("rb") as handle:
            return handle.read(MAX_READ).decode("utf-8", errors="replace")
    except OSError:
        return ""


def clean_topic(text: str) -> str:
    """The first non-empty line, stripped and cut to ``MAX_TOPIC`` characters."""
    for line in text.splitlines():
        line = line.strip()
        if line:
            return line[:MAX_TOPIC].strip()
    return ""


def prefix_of(cwd: str) -> str:
    """``<repo>_<wt>`` inside a linked worktree (``<wt>`` as is when it already is or starts with
    ``<repo>_``), else the git root's basename, else the cwd's."""
    path = Path(cwd)
    parts = path.parts
    for index in range(len(parts) - 2):
        if parts[index : index + 2] == (".claude", "worktrees") and index > 0:
            repo = Path(*parts[:index]).name
            if repo:
                worktree = parts[index + 2]
                if worktree == repo or worktree.startswith(f"{repo}_"):
                    return worktree
                return f"{repo}_{worktree}"
    for directory in (path, *path.parents):
        if (directory / ".git").exists() and directory.name:
            return directory.name
    return path.name


def apply(payload: dict) -> bytes | None:
    """The hook output (UTF-8 JSON bytes) for ``payload``, or ``None`` for nothing."""
    if payload.get("hook_event_name") != EVENT:
        return None
    scratchpad = payload.get("scratchpad_dir")
    if not isinstance(scratchpad, str) or not os.path.isabs(scratchpad):
        return None
    directory = Path(scratchpad)
    if not directory.is_dir():
        return None
    topic = clean_topic(read_text(directory / TITLE_FILE))
    if not topic:
        return None
    if read_text(directory / APPLIED_FILE).strip() == topic:
        return None
    cwd = payload.get("cwd")
    prefix = prefix_of(cwd) if isinstance(cwd, str) and cwd else ""
    title = f"{prefix} / {topic}" if prefix else topic
    output = {"hookSpecificOutput": {"hookEventName": EVENT, "sessionTitle": title}}
    # Everything that can fail on the output is done before the record: a record written
    # first and then a failed print would hide the topic from every later prompt.
    encoded = (json.dumps(output, ensure_ascii=False) + "\n").encode("utf-8")
    # Record before printing: a title printed without a record would be applied again by
    # every later prompt and undo a manual /rename.
    applied = directory / APPLIED_FILE
    temporary = directory / f"{APPLIED_FILE}.{os.getpid()}.tmp"
    try:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(temporary, flags, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write((topic + "\n").encode("utf-8"))
        os.replace(temporary, applied)
    except OSError:
        with contextlib.suppress(OSError):
            temporary.unlink()
        return None
    return encoded


def main() -> int:
    try:
        payload = json.loads(sys.stdin.buffer.read())
        if not isinstance(payload, dict):
            return 0
        output = apply(payload)
        if output is not None:
            sys.stdout.buffer.write(output)
            sys.stdout.buffer.flush()
    except Exception:  # fail safe: never block the prompt
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
