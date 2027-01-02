# sessions — session books for Claude Code

This plugin connects Claude Code to the sessions books. It ships one skill, `connect`, which sets a
directory up, and nothing else: no hooks. The other skills (`pickup`, `handoff`, `ledger`,
`askme`, `orchestrate`, `manager`, `sweep`, `knowledge-onboard`) are not in the plugin: the sessions server
serves them to the connected project (MCP Skills extension, fallback `session_skill`). The books
themselves (chronicle, ledger, handoff, invariants, documents) live on the sessions
server, https://sessions.abt.nz.

## Install and connect

1. Install the plugin, then run `/mcp` and authenticate its `account` server. The plugin connects
   by OAuth to `https://sessions.abt.nz/account`. If the browser is on another computer (SSH,
   headless), the last page does not load: copy the full URL from the browser's address bar and
   paste it into Claude Code's prompt. That connection reads and writes no books, but
   it is not read-only: through `session_account` (its other tool, `session_help`, only explains
   those actions) the agent can manage your
   projects: list, create, rename and `delete_project`
   (restorable for 7 days, `restore_project`), set a project's remote, `connect_git` (which copies
   a repository to the sessions git server, git.abt.nz), `mint_token` and `revoke_token` (project
   tokens), invitations, members and groups. Every change is audited as the agent that made it.
   Approve the sign-in only if you want an agent to be able to do that; Claude Code asks you
   before each tool call unless you have allowed it.
2. In a project directory run `/sessions:connect`. It lists your projects or creates one
   (`create_project`), asks you which, and registers that project's own MCP server with
   `claude mcp add --transport http --scope local sessions https://sessions.abt.nz/p/<project id>/mcp`.
   The command carries no token and no code. It never replaces an existing server named
   `sessions` without your yes.
3. Restart Claude Code in that directory, run `/mcp` and authenticate `sessions` in the browser
   (on a headless machine: `claude mcp login --no-browser sessions`, then paste the redirect URL
   into Claude Code). That sign-in opens this one project only, and Claude Code keeps its token.
4. Run `/sessions:connect` again. For a project on the sessions git server (git.abt.nz, a second
   host the plugin talks to) it asks you first, then sets up git in that directory: it may run
   `git init`, add the remote `origin` (changing a different one only on your yes), get a token
   for this repository only, run `git fetch` and check out the default branch. It never
   overwrites a local file. Then run `/<server name>:pickup` (`sessions` unless renamed). Skills
   not listed by the client: ask for pickup in words (the server routes it to `session_skill`).

Getting started: https://abt.nz/sessions/en/docs/getting-started/.

The plugin's own skill is `/sessions:connect`. The server's skills are `/<server name>:<skill>`.

## What connect runs on your machine

The plugin ships no script and no hook, and connect downloads no code to run. It is instructions
to the agent, and Claude Code's own permission rules apply to each command:

- `claude mcp get`, `claude mcp list`, `claude mcp add` and, only on your yes,
  `claude mcp remove`. The one server it registers is the per-project `sessions` server on
  sessions.abt.nz, beside the `account` server the plugin declares.
- `git` commands in the project directory (`rev-parse`, `init`, `config`, `remote`,
  `ls-remote`, `fetch`, `checkout`, `credential approve`, and a `push` only on your yes);
  `sed` only to cut a password out of `origin`'s URL before it is shown; `grep` only to check
  that `origin` is already the repository's clone URL; `mktemp` and `rm` only for the
  temporary file below.
- One `curl` POST per attempt (at most two in a run), to
  `https://sessions.abt.nz/redeem-git-token`, which sends a single-use code that expires in
  10 minutes. Separate commands make a private temporary file, write the answer to
  it, let `git credential approve` read it and remove it: the answer is data for git only and is
  not shown in the terminal.

For git, connect sets `credential.https://git.abt.nz.helper` in that repository's local git
config (never the global one): it clears inherited helpers for that host and uses git's own
`credential-store` with the file `<git directory>/sessions-git-credentials`. That file holds the
git token in plain text, readable by your user only. The token has the rights of your membership
on this repository, including push, and does not open the books. It depends on the project
sign-in that minted it: if you revoke that sign-in or let it lapse, git in that directory stops
too. To recover, sign in again if needed and run `/sessions:connect` again.

You see and revoke project sign-ins in the sessions cabinet on abt.nz (connected apps); the
agent cannot. A repository that already uses the older `sessions-git-credential` helper is left
as it is unless you ask; if that helper no longer works, connect asks whether to replace it.
That helper reads the token of the old `sessions` connection, so replacing the connection
stops it: connect says so before asking for your yes.

## What the skills send to the books

The skills the server serves (not shipped in this plugin) call the project's `sessions` server and
write what the session records. A rare branch of a skill (failure handling, one mode's long
procedure) is read from that server when a run takes it (`session_skill`). They write chronicle
entries, ledger items, handoffs, invariants, documents and attachments that you or the agent
put in a `session_note`, with the project, client name and checkout path
that name where they came from. `askme` and `pickup` read the books back; `sweep` writes a report, and
`knowledge-onboard` switches the project's code index. Switching the index on makes the server
read the project's repository: it copies and indexes the project's default branch, and serves it
back to you through `session_knowledge`; switching it off purges the index. Nothing is sent from
outside those calls.

The plugin ships no hook. An optional `UserPromptSubmit` hook that names the Claude Code session
after the topic `askme` settles is available through the `session_skill name=stubs` answer, which
you install only if you choose to: `askme` writes the topic (and does not say it in chat) to a file
`session-title` in the session's scratchpad directory; the hook (standard library only) reads only
that file, writes only `session-title.applied` beside it (via a temporary sibling file), sends
nothing anywhere, and sets the session title to `<repository>_<worktree> / <topic>` (the worktree
name alone when it already starts with `<repository>_`) once per new topic. Without a topic file it prints nothing.

The context warnings of the `manager` and `orchestrate` skills (30% and 40%; a `PostToolUse` hook
and a status line) and the manager's reminder after a compaction (a `SessionStart` entry of the
same hook) are not part of the plugin, and neither installing the plugin nor running connect
installs them. You can set them up, with or without the plugin, from the `session_skill name=stubs`
answer: its last part carries the scripts and the `settings.json` entries, which are written only
after you confirm. Without them `/manager` still
works, but nothing warns it to restart: it runs in tmux, restarts its own session when the warning
comes, and keeps its SHIFT log across the restart.

The server's `orchestrate` skill can download the merge judge's runner. The server mints a link that is good for 15
minutes and carries the runner's sha256, minted per PR check (it holds the task of that PR, read from
the books: the ledger card, its DECISIONS and the review record); the skill saves the file to
`~/.cache/sessions-merge-judge/` and runs it only when `sha256sum` matches.

The server's `manager` skill has Claude download a script from the server and run it. When
`/manager` starts and `~/.claude/hooks/sessions/manager_tmux.py` is missing or differs from the
server's copy, Claude calls `session_skill name=manager-script`, which answers a link that is good
for 15 minutes, the script's sha256 and a command. The skill has Claude run that command without
asking you for a separate yes (Claude Code's own permission rules still apply); it puts the file at
that path only when `sha256sum` matches. Claude then runs it with `python3 -I`. The script drives
Claude Code sessions in tmux: it types a fixed set of commands into their panes and can start, exit
and resume `claude`. A session it restarts keeps its permission mode and its `--model` flag. An
orchestrator session also keeps remote control and, when it was started with them, the
skip-permissions flags (`--dangerously-skip-permissions` among them); no other flag of the old
process is copied. A full restart of the manager's own session turns remote control on and does not
carry the skip-permissions flags over. The script itself opens no network connection.

## Where the data is stored, and deleting it

The books are stored by the sessions server (sessions.abt.nz) in its own database, and, for a
project on the git server, its repository on git.abt.nz. You can
delete a project, and with it its books, in the abt.nz cabinet; a deleted project can be
restored for 7 days. The plugin keeps nothing else, except the merge judge cache and the manager
script above, the manager's marker and restart files in `~/.claude/sessions/managers/`, the
script's lock files in `~/.claude/sessions/manager_tmux/` and, in a repository where connect set up
git, the git token file; you may delete them at any time. The privacy policy is at https://abt.nz/sessions/en/privacy/ and
support is at https://abt.nz/sessions/en/support/.

## Machines that already have stubs

If you installed the skills earlier as stubs in `~/.claude/skills/<name>/SKILL.md`, they keep
working beside the plugin. The stubs answer also carries the optional session-title hook (the
script and a `~/.claude/settings.json` entry); it is offered the same way with or without the
plugin, and you install it only if you want it.

## License

MIT, see `LICENSE`.
