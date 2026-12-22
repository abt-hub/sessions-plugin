# sessions — session books for Claude Code

This plugin connects Claude Code to the sessions books. It ships one skill, `connect`, which sets a
directory up, and nothing else: no hooks. The other skills (`pickup`, `handoff`, `ledger`,
`askme`, `orchestrate`, `manager`, `sweep`, `knowledge-onboard`) are not in the plugin: the sessions server
serves them to the connected project (MCP Skills extension, fallback `session_skill`). The books
themselves (chronicle, ledger, handoff, invariants, documents) live on the sessions
server, https://sessions.abt.nz.

## Install and connect

1. Install the plugin, then run `/mcp` and authenticate its `account` server. The plugin connects
   by OAuth to `https://sessions.abt.nz/account`. That connection reads and writes no books, but
   it is not read-only: through `session_account` (its other tool, `session_help`, only explains
   those actions) the agent can manage your
   projects: list, create, rename and `delete_project`
   (restorable for 7 days, `restore_project`), set a project's remote, `connect_git` (which copies
   a repository to the sessions git server, git.abt.nz), `mint_token` and `revoke_token` (project
   tokens), invitations, members and groups. Every change is audited as the agent that made it.
   Approve the sign-in only if you want an agent to be able to do that; Claude Code asks you
   before each tool call unless you have allowed it.
2. In a project directory run `/sessions:connect`. It lists your projects or creates one
   (`create_project`), mints a project token (`mint_token`) and runs the command the server
   returns. The command carries a single-use code that expires in 10 minutes; the exact form is
   in the getting-started instructions,
   https://abt.nz/sessions/en/docs/getting-started/. The command registers the per-project MCP
   server `sessions` with `claude mcp add --scope local`, so the token stays in your local Claude
   Code configuration for that directory and is never printed. The skill checks the command's
   shape and its host before it runs it, and you see the command in the permission prompt.

   For a project on the sessions git server (git.abt.nz, a second host the plugin talks to) the
   command also sets up git in that directory. It writes a credential helper file,
   `<git directory>/sessions-git-credential`, which holds no secret and reads the token from
   Claude Code's own configuration, and sets `credential.https://git.abt.nz.helper` in that
   repository's local git config (never the global one). With `--origin`, which the command
   carries for such a project, it may also run `git init` in the directory, add the remote
   `origin`, `git fetch` and check out the default branch. It never overwrites a local file.
3. Restart Claude Code in that directory (or use `/mcp`), then run `/<server name>:pickup` (`sessions` unless renamed). Skills not listed by the client: ask for pickup in words (the server routes it to `session_skill`).

The plugin's own skill is `/sessions:connect`. The server's skills are `/<server name>:<skill>`.

## What the skills send to the books

The skills the server serves (not shipped in this plugin) call the project's `sessions` server and
write what the session records. A rare branch of a skill (failure handling, one mode's long
procedure) is read from that server when a run takes it (`session_skill`). They write chronicle
entries, ledger items, handoffs, invariants, documents and attachments that you or the agent
put in a `session_note` or `session_handoff`, with the project, client name and checkout path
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

The context warnings of the `manager` and `orchestrate` skills (30% and 40%; a `PostToolUse` hook and a status line) are not part of the
plugin: it is installed on every machine, with or without the plugin, from `session_skill name=stubs` (its last part carries both
scripts and the `settings.json` entries, written only after you confirm). Without it `/manager` still
works, but nothing warns it to restart: it runs in tmux, restarts its own session when the warning
comes, and keeps its SHIFT log across the restart.

The server's `orchestrate` skill can download the merge judge's runner. The server mints a link that is good for 24
hours and carries the runner's sha256, minted per PR check (it holds the task of that PR, read from
the books: the ledger card, its DECISIONS and the review record); the skill saves the file to
`~/.cache/sessions-merge-judge/` and runs it only when `sha256sum` matches.

## Where the data is stored, and deleting it

The books are stored by the sessions server (sessions.abt.nz) in its own database, and, for a
project on the git server, its repository on git.abt.nz. You can
delete a project, and with it its books, in the abt.nz cabinet; a deleted project can be
restored for 7 days. The plugin keeps nothing else, except the merge judge cache above, which
you may delete at any time. The privacy policy is at https://abt.nz/sessions/en/privacy/ and
support is at https://abt.nz/sessions/en/support/.

## Machines that already have stubs

If you installed the skills earlier as stubs in `~/.claude/skills/<name>/SKILL.md`, they keep
working beside the plugin. The stubs answer also carries the optional session-title hook (the
script and a `~/.claude/settings.json` entry); it is offered the same way with or without the
plugin, and you install it only if you want it.

## License

MIT, see `LICENSE`.
