# Merge on the sessions git server (session_git)
Served with orchestrate only to a project whose remote is on the sessions git server. Merge slot
`session_git steps`. The merge pipeline's steps (rule 2) run here as below, in the pipeline's
order; `pr_menu` and `lease` as in rule 2. Print the state in status lines at each step; no
background script of yours. At most 3 rebases in one run of the pipeline, across all steps.
- `push`: push the branch; `session_git action=pr_create` when no PR is open
- `update`: step 1 without its waits, then step 2; after a rebase, step 1 without its waits
  again; the rebase counts toward the 3
- `ci_wait`: step 1 with its waits and checks, by "Waiting on a run"; each `ci_wait` gets the full
  `checks_wait_minutes`. Under a standing approval a `failure` first gets the re-run of
  "Standing approval", "Bounds" (`run_rerun`, same `head_sha`, lease kept), then step 1's wait again
- `merge`: step 1 without its waits when no `update` or `ci_wait` ran before it; then step 2; when
  it rebases, do not return to 1: re-run the last `ci_wait` before merge, then come straight back
  to `merge` (steps between them that already ran are not repeated; the lease and the merge
  command stay; no `ci_wait`: "nothing merged"). Under a standing approval (never when the
  operator commanded the merge) run its check between step 2 and step 3, for the `head_sha` step 3
  pins; `auto`: repeat the fetch and the ancestor check of step 2 at once; behind: `merge` again
  from step 2 (the rebase re-runs the last `ci_wait` as above), then the check again. Then steps 3
  and 4.
- `deploy_watch`: steps 5 and 6
- `publish`: step 7, then "Group references" 2 of orchestrate
- `rollout`: as in rule 2
- **Waiting on a run.** `ref=<PR head branch>` (checks), `ref=<merge_sha>` (run find),
  `run_id=<deploy run>` (deploy). A bound runs from the start of its wait, across re-subscribes and
  fallbacks
  - `session_git action=run_subscribe`. `final` true: read the runs. Else `Monitor` at once with the
    answer's `monitor` object (`Monitor({ws:{url}, description, timeout_ms: 1800000})`),
    `timeout_ms` cut to the time left; nothing that needs the result meanwhile. Timed out:
    `TaskStop`, `run_status` once, apply the bound's outcome
  - One frame, then the socket closes: `final` = read `run_status` (and `pr_status`); `expired` =
    subscribe again; `refused` = `run_wait`; no frame = `run_status`, not final: subscribe again.
    The URL is a one-time alarm: never in a note, document or the books
  - No watch for the run find (it waits for a row to APPEAR) or the `mergeable` wait. `run_wait`
    series (about 50 s each) where `Monitor` is missing, in every agent inside a Workflow or Agent,
    after a `run_subscribe` error or `refused`, after two watches closed with no frame
  - Retry on `git_server_unavailable`, a failed call, a dropped connection or a 502 (a deploy
    restarts the server); `pr_status` before `pr_merge`; under a standing approval also
    its check, as after `git_outcome_unknown` (step 3)
1. `pr_status number=N`. `merged` true: go on at `deploy_watch` with its `merge_sha` (none in the
   pipeline: green), keep the lease. Else require open, not draft, base = default branch; keep
   `head_sha`, `head`, `base`
   - `mergeable` false or null (a conflict, error or WIP title gives it too; says nothing of CI):
     `run_wait ref=<head>` or `pr_status` within `checks_wait_minutes`; still false at the bound,
     checks not pending: "nothing merged"
   - Require `checks.state` success with at least one status. Zero or `pending` (statuses appear
     once CI starts on the new head): wait within `checks_wait_minutes`; still so at the bound, or
     `failure`, `error`, `unknown`: "nothing merged"
2. `git fetch origin`; `git merge-base --is-ancestor origin/<base> <head_sha>`. Behind: on `head`
   (never `base` or the default branch; HEAD = `head_sha`, else `git reset --hard <head_sha>`)
   `git rebase origin/<base>`, `git push --force-with-lease=refs/heads/<head>:<head_sha> origin
   HEAD:refs/heads/<head>` (the one allowed force push: your OWN PR branch), poll `pr_status` until
   `head_sha` changes, back to 1. Conflict: `git rebase --abort`, "nothing merged"
3. `pr_merge number=N head_commit_id=<head_sha>` (squash only)
   - `pr_not_mergeable`, `pr_head_moved`: nothing merged. `pr_already_merged`: go on with
     `merge_sha`
   - `git_outcome_unknown`: NOT "nothing merged"; `pr_status`: merged: go on; open with the same
     `head_sha`: sleep, under a standing approval run its check again (not approved: `pr_status`
     again; still open: "possibly merged", emergency question, never release), then repeat
     `pr_merge` with the same `head_commit_id` (safe: answers `pr_already_merged` if it went
     through); unknown again or unreadable: "possibly merged"; closed: nothing merged
   - `merge_sha` null: `pr_status`; still null: "merged, deploy not found"
4. Write `merge_sha` (and the run id) in status lines and the `lease_release` note at once
5. `run_wait ref=<merge_sha>` (or `run_status`) within `run_find_wait_minutes` until a row's
   `workflow` equals `deploy_workflow`; ignore others. None: "merged, deploy not found"
6. Wait on `run_id` within `deploy_wait_minutes`: `success` green; `waiting`, `pending`,
   `requested`, `blocked`, `queued`, `in_progress`, `running` keep waiting; other final red; not
   final at the bound "did not finish"
7. `publish_step`, if any: a warning only, never changes the outcome

Outcomes: as in rule 2, "Outcomes"; also `lease_release` when `session_git` was unusable before
anything was sent (`git_not_connected`, `git_write_denied`). "Possibly merged" or no verdict: KEEP
the lease. Only the ancestor check of step 2 guards against merging an untested combination.
