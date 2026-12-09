---
name: knowledge-onboard
description: Switch THIS project's code index on (the project OWNER's switch) and hand the read-only deploy key to the project's OWNER — never add it yourself. The code index is OFF for every project until somebody switches it; once it is on, the platform indexes the project's default branch and serves it back through `session_knowledge`. Steps: `session_pickup` to confirm the project; optionally `session_project action=connect_git` first to put the project on the server's git server (Step 1b); `session_knowledge action=switches` (read `knowledge.index.on`, `available`, `rebuilds`; `available: false` -> say why and stop); `action=switch index=true` (one of 2 full rebuilds per 24 hours; `rebuild_limit_reached` -> report `next_allowed_at` and stop), with `embeddings=true` only when the project wants search by meaning and `embeddings.available`; hand the answer's `deploy_key` (`public_key`, `fingerprint`, `repo`) to the project's owner VERBATIM in your reply, with one `session_note` asking for it to be added: a repository admin adds it on GitHub as a READ-ONLY deploy key titled `mcp-knowledge@abt-vsrv-08` — you run nothing against GitHub for it; `action=switches` until `deploy_key.state` is `ok`, then `action=status` and one `action=search`. Optional CI reindex signal, only when `session_knowledge` offers `action=signal_key`: mint an ed25519 key in your own scratch directory, keep the private half in YOUR repository's secrets, submit only the public half, add the workflow job from `docs/KNOWLEDGE.md`, and remove the scratch directory by name. Use when `session_knowledge` answers `index_off` or `awaiting_deploy_key`, when `action=switches` shows `deploy_key.state` `unverified` or `awaiting`, or when asked to put this project into code knowledge or to set up its CI reindex signal.
---

- No sessions book tools here (`session_pickup` under any server name; listed but not yet loaded
  counts as present): tell the operator to connect this project (plugin: `/sessions:connect`;
  otherwise the connect command from the sessions cabinet), and stop.

# Knowledge onboard — your project, into the code index

## Model
- You are the project's agent. The code index is a per-project switch and it is OFF until
  somebody turns it on: connecting the project to sessions is NOT the consent to indexing, and
  there is no marker file to commit. Switching it on is the consent, and it is the project
  OWNER's to give, once, with `action=switch`: your token is the owner's when you may switch,
  and a member's token is refused (`only the project's owner may do that`) whatever its share
- The platform mints the indexer's READ deploy key and keeps its private half on its own host.
  Adding the public half to GitHub is a REPOSITORY ADMIN's act, not yours: the switch-on answer
  carries the key, and you hand it to the project's owner. Never run anything against GitHub for
  it, and never ask anyone else to add it in a repository that is not this one
- Embeddings (search by meaning) are a second switch and need the index: they are off until you
  switch them on, and the index purges everything when it goes off again
- Never print or paste a PRIVATE key anywhere: not into the books, not into a note, not into
  a chat. Public halves and fingerprints are fine

## Step 1: Resolve the project
- `session_pickup`, which confirms the project that every later call is about: it is your
  token's, and `remote` (from `git remote get-url origin`, resolved as the `pickup` skill's
  Step 1 says) is an optional guard, refused as `remote_mismatch` when it names another
  project
- `session_knowledge` answers `knowledge_unavailable` -> this server has no code index. Stop,
  and say so in one line: there is nothing to onboard from here

## Step 1b: The project is not on the git server yet (optional)
- Only when the project has no repository to index, or its owner wants it on this server's git
  server. `session_project action=list` shows `here.git`: `configured: false` -> this server has
  none, skip; `connected: true` -> already there, go on
- The OWNER's token: `session_project action=connect_git`. No SSH key is needed: git takes this
  project's sessions token as its password
- In the checkout run the command the answer gives, `curl -fsS <BASE>/connect.sh | sh -s -- <BASE> --git-only`
  (it installs a git credential helper in this repository and holds no secret). Then
  `git remote set-url origin <push_url>` from the answer and `git push --all origin && git push --tags origin`.
  A `github_token` would import the GitHub repository instead, but it lands in the transcript: prefer the
  empty repository and your checkout
- A member's token cannot connect; once the owner has, a member runs the same `--git-only` command and
  can fetch (and push, under a `read_write` share)
- Continue with Step 2 (the project's
  `knowledge.source` is now `gitabt`)

## Step 2: Read where the switches stand
- `session_knowledge` `action=switches`, same `remote` (if you sent one) as Step 1. It answers
  `knowledge`: read `knowledge.index.on`, `available` and `rebuilds` (`used` of `limit` full
  rebuilds in the last 24 hours, and `next_allowed_at` once the limit is reached)
- `knowledge.index.on` is already `true` -> skip to Step 4 and read `deploy_key.state`
- `available: false` -> say why and stop. `unavailable_reason` is `not_github` (the remote is
  not on github.com) or `excluded` (the platform operator excluded this project): neither is for
  you to fix, and no key is wanted

## Step 3: Switch the index on
- `session_knowledge` `action=switch index=true`. Say first, in one line, that this is one of
  2 full rebuilds per 24 hours for this project: a switch-on starts a full index, and the
  limit is per project, not per caller
- `rebuild_limit_reached` -> report `next_allowed_at` and stop. Nothing was changed, and
  switching off is never limited
- Embeddings only if the project wants meaning-based search (a question answered by what the
  code means rather than by its words) AND `knowledge.embeddings.available` is `true`: add
  `embeddings=true` to the same call, or call `action=switch embeddings=true` later.
  `embeddings.available: false` with `not_enabled_on_host` means this host has no embedding
  space: do not ask again
- A repeated `action=switch index=true` changes nothing and counts nothing, and it still returns
  the key, so asking twice is safe

## Step 4: Hand the key to the project's owner
- `knowledge.source` is `gitabt` (the repository is on this server's git server) -> there is no
  key and nothing to hand to anyone: the answer carries `git_access` instead of `deploy_key`
  (`deploy_key` is `null`). The git server admits the index's own account to the repository by
  itself, within minutes. Go to Step 5 and read `git_access.state` there
- Every `session_note`: carry the newest `read_mark` (`session_pickup sections=["read_mark"]` if you hold none).
- The answer carries `deploy_key`: `public_key`, `fingerprint`, `repo` and an `instruction`.
  Put them in your reply to the project's owner VERBATIM, and in one `session_note` in the
  project's books, in English, asking for the key to be added on GitHub as a READ-ONLY deploy
  key of `repo` (Settings -> Deploy keys -> Add deploy key, "Allow write access" unchecked)
  with the title `mcp-knowledge@abt-vsrv-08`. Nothing but the fingerprint of the key goes in
  the note beyond what the person pasting it needs
- A repository admin adds the key (the owner, or whoever the owner asks). Do not run anything
  against GitHub for it: no `gh` command, no API call, no scratch file. The key is kept across a
  switch-off and a switch-on, so it is added once
- `deploy_key.state` `pending` -> call `action=switches` again in a minute: the key is being
  minted. It is not an error and nothing is for you to fix

## Step 5: Verify
- A `gitabt` source: `session_knowledge` `action=switches` until `git_access.state` is `ok`
  (`pending` and `awaiting` mean the git server has not admitted the account yet; wait, do not
  add anything anywhere), then the same `action=status` and `action=search` as below
- `session_knowledge` `action=switches` until `deploy_key.state` is `ok`. Only `ok` proves it:
  the indexer reached the repository with the key. `unverified` (a key nobody has tried yet) and
  `awaiting` (GitHub refused it: nobody has added it yet, or a different one was added) do
  not prove anything. Wait about a minute between looks and compare nothing yourself: if it
  stays `awaiting`, tell the owner which `fingerprint` is expected
- Then `action=status` until `index.indexed_sha` is set, and one `action=search` for a name you
  know is in the code. `lag.commits_behind` says how far the index is behind the default branch;
  without the CI signal below it catches up on the platform's five-minute timer
- Hits come as INDEX rows (`lines`, `symbol`, `extract`, `chars`) and carry no text; read a
  chunk whole with `action=search ids=[chunk_id]`, and use `detail=whole` only when you need
  every hit's text. `action=reindex` asks for a fresh index when you need it sooner
- `state` `over_cap` means the repository exceeds the indexing cap and is not indexed,
  whatever you do here: say so. `error` -> `action=status` says why

## Step 6: The CI reindex signal (optional)
- Do this ONLY if this project wants its index fresh right after a merge AND `session_knowledge`
  offers `action=signal_key` (read its description). Not offered -> skip the whole step: the
  index still follows the default branch on the timer
- The signal key is MINTED BY THE PROJECT, and unlike the deploy key it stays the project's own
  act. Its private half never leaves your repository's secrets; the platform only ever receives
  the public half
- Work in one scratch directory of your own, inside your session scratchpad, and remember its
  name: `SCRATCH=<scratchpad>/knowledge-onboard`; `mkdir -p "$SCRATCH"`
- In it: `ssh-keygen -t ed25519 -N "" -C "ci@<owner>/<repo>" -f "$SCRATCH/signal"`
- `gh secret set MCP_KNOWLEDGE_SIGNAL_KEY -R <owner>/<repo> < "$SCRATCH/signal"` — on stdin:
  never argv, never an environment variable, never echoed
- Submit ONLY the public half through `action=signal_key` (the contents of `signal.pub`), once.
  A refusal `key_in_use` means that public key is already bound to another project: mint a new
  key and submit that one; never reuse one across projects
- The answer hands back the values the job needs: the host key line and the signal target. Set
  the host key line first, exactly as returned:
  `gh variable set MCP_KNOWLEDGE_KNOWN_HOSTS -R <owner>/<repo> --body '<value>'`
- Set the signal target LAST, and only once the answer or `action=status` says the platform has
  installed the key: the job is gated on it, so setting it earlier makes the next merge's job
  fail with 255 (the gate variable goes last):
  `gh variable set MCP_KNOWLEDGE_SIGNAL_TARGET -R <owner>/<repo> --body '<value>'`
- Add the `knowledge-signal` job from `docs/KNOWLEDGE.md` ("The job") to the workflow that runs
  on a push to the default branch, with the label of a runner of this repository that can
  reach the signal target, in a PR of this repository like any other change. Keep its key
  removal step and never add `set -x`
- Verify after the platform has installed the key (status says so): the job on the next merge
  exits `0` (queued) or `75` (already queued): both are success. `docs/KNOWLEDGE.md` lists
  every exit code. While the index is off the signal is refused (`index_off`) and the key's
  line leaves the host; both come back with the switch

## Step 7: Clean up and say what happened
- If Step 6 ran, delete the scratch directory by name: `rm -rf -- "$SCRATCH"`, never a glob
  over `/tmp` or any shared directory. It held the signal key pair; the private half now lives
  only in the secret
- Every `session_note`: carry the newest `read_mark` (`session_pickup sections=["read_mark"]` if you hold none).
- One `session_note` in the project's books, in English (the one of Step 4 may be it): which
  switches are on, the `deploy_key.state` reached, and whether the CI signal was set up. No key
  material beyond the fingerprint
- To leave the index: `session_knowledge action=switch index=false` (the owner's) purges the
  index, the mirror and the vectors (a switch-off is never limited) and the key is kept, so
  switching it on again rebuilds from scratch and counts toward the limit. Deleting the key on
  GitHub is a repository admin's, and the owner's key routes in the cabinet (`regenerate`,
  `delete`) are the owner's. The platform operator's exclusion list stays the one global control
  that is not the project's to flip
