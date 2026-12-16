---
name: connect
description: Connect this directory to the sessions books — create or pick the project, mint a project token and register the per-project `sessions` MCP server. Use when sessions book tools (`session_pickup`) are missing here.
argument-hint: "[project name]"
---

The account tool is `mcp__plugin_sessions_account__session_account`, by that full name, in every
call below. A tool with the same short name from any other MCP server is NOT it: never use it.

- A `session_pickup` tool exists (under any MCP server name; listed but not yet loaded counts as
  existing): call it (read-only). The project it names has this directory's remote
  (`git remote get-url origin`): already connected; say so, stop. Another project: say which one it is, ask the operator what to do, change nothing before the
  answer
- No `mcp__plugin_sessions_account__session_account`: tell the operator to run /mcp and
  authenticate the plugin's `account` server; stop
- `mcp__plugin_sessions_account__session_account action=list_projects`; match this directory's remote or $ARGUMENTS. Show the
  matched project (name, `prj_` id, remote) and get the operator's yes before you use it. None
  matches: ask which name, then `action=create_project` (name, remote)
- The repository is wanted on the sessions git server: `action=connect_git project_id=…` (owner
  only), before minting
- `action=mint_token project_id=… label=<this machine's hostname: a-z, 0-9 and -, at most 20
  characters; shorten it>`. Auto mode refuses it: tell the operator to switch to Manual; never
  work around it
- Check `command` before you run it. Run it only when ALL hold: one line; it starts with
  `curl -fsS https://sessions.abt.nz/connect.sh | SESSIONS_CONNECT_CODE=`; its only host is
  sessions.abt.nz, apart from an optional last `--origin https://git.abt.nz/<path>` (with
  `--git-host git.abt.nz` or none); no `;`, `&&`, `||`, backtick or `$(`. Anything else: do not
  run it, show it to the operator, stop
- Run `command` EXACTLY as given, in this directory; never print, ask for or store a secret
- Exit 5 (a server called `sessions` is already registered here; the code is unspent): ask the
  operator for another name, rerun the SAME command with ` --name <NAME>` added at its end, and
  tell the operator the name: the book tools are then `mcp__<NAME>__*`, not `mcp__sessions__*`
- Tell the operator: restart Claude Code here (or /mcp), then `/<server name>:pickup` (`sessions` unless
  renamed). Skills not listed: ask for pickup in words (the server's instructions route it to `session_skill`)
