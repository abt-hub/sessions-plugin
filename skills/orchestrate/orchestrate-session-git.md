# Merge on the sessions git server (session_git)
Merge slot `session_git steps`. Run the merge pipeline's steps (rule 2) as below, in the pipeline's
order; `pr_menu` and `lease` as in rule 2. Print the state in status lines at each step; run no
background script of yours but the lease-queue `wait_command` (background Bash or `Monitor`,
orchestrate "Merge queue"). Rebase at most 3 times in one run of the pipeline, across all steps.
- `push`: push the branch; `session_git action=pr_create` when no PR is open, its title naming
  each card by `led_` id (none: always asked)
- `update`: step 1 without its waits, then step 2; after a rebase, step 1 without its waits
  again; the rebase counts toward the 3
- `ci_wait`: step 1 with its waits and checks, by "Waiting on a run"; give each `ci_wait` the full
  `checks_wait_minutes`. Under a standing approval first re-run a `failure` by "Standing
  approval", "Bounds" (`run_rerun`, same `head_sha`, lease kept), then step 1's wait again
- `merge`: step 1 without its waits when no `update` or `ci_wait` ran before it; then step 2; when
  it rebases, do not return to 1: re-run the last `ci_wait` before merge, then come straight back
  to `merge` (do not repeat the steps between them that already ran; keep the lease and the merge
  command; no `ci_wait`: "nothing merged"). Under a standing approval (never when the operator
  commanded the merge) run its check between step 2 and step 3, for the `head_sha` step 3 pins;
  `auto`: repeat the fetch and the ancestor check of step 2 at once; behind: `merge` again from
  step 2 (the rebase re-runs the last `ci_wait` as above), then the check again. Then steps 3
  and 4.
- `deploy_watch`: steps 5 and 6
- `publish`: step 7, then "Group references" 2 of orchestrate
- `rollout`: as in rule 2
- **Waiting on a run.** `ref=<PR head branch>` (checks), `ref=<merge_sha>` (run find),
  `run_id=<deploy run>` (deploy). Count a bound from the start of its wait, across all its calls
  - First `session_git action=run_subscribe ref|run_id`. `final: true`: done, read `run_status`
    (and `pr_status`). Else run its `wait_command.command` in the FOREGROUND as ONE Bash call
    (`timeout: 600000`; "Waits are foreground" of orchestrate), in the main session and in every
    agent alike. The line it prints: `final`: read `run_status` (and `pr_status`); anything else
    (`expired`, `refused` `used` or `expired`, `closed`, `still_waiting`, `no_frame`,
    `connect_failed`, a cut call): `run_subscribe` again with the same `ref` or `run_id`, run the
    NEW command. Less than a link left in the bound: lower `--timeout 560` in the command to the
    seconds left. No background call
  - Fallback (`run_events_unavailable`, no python3, a `refused` with a bridge reason, two
    `connect_failed` in a row): a series of `session_git action=run_wait` calls in the
    FOREGROUND (about 50 s each, back to back, no turn ends between). `wait.held: false` or
    `runs: null`: call again, but FIRST pause `wait.retry_after_s` seconds in the foreground
    (`timeout 10 tail -f /dev/null; true`; a bare `sleep` is blocked), never at once. On
    `held: false` prefer `run_subscribe`'s `wait_command`
  - At the bound: `run_status` once; final: as above; else the bound's outcome. Run the run find
    (a wait for a row to APPEAR) and the `mergeable` wait as the `run_wait`/`run_status`/
    `pr_status` series, never by the socket
  - Retry on `git_server_unavailable`, a failed call, a dropped connection or a 502; `pr_status`
    before `pr_merge`; under a standing approval also its check, as after `git_outcome_unknown`
    (step 3)
1. `pr_status number=N`. `merged` true: go on at `deploy_watch` with its `merge_sha` (none in the
   pipeline: green), keep the lease. Else require open, not draft, base = default branch; keep
   `head_sha`, `head`, `base`
   - `mergeable` false or null (also a conflict, an error or a WIP title; not CI):
     `run_wait ref=<head>` or `pr_status` within `checks_wait_minutes`; still false at the bound,
     checks not pending: "nothing merged"
   - Require `checks.state` success with at least one status. Zero or `pending`: wait within
     `checks_wait_minutes`; still so at the bound, or `failure`, `error`, `unknown`: "nothing
     merged"
2. `git fetch origin`; `git merge-base --is-ancestor origin/<base> <head_sha>`. Never skip this
   check. Behind: on `head` (never `base` or the default branch; HEAD = `head_sha`, else
   `git reset --hard <head_sha>`) `git rebase origin/<base>`, `git push
   --force-with-lease=refs/heads/<head>:<head_sha> origin HEAD:refs/heads/<head>` (the one allowed
   force push: your OWN PR branch), poll `pr_status` until `head_sha` changes, back to 1.
   Conflict: `git rebase --abort`, "nothing merged"
3. `pr_merge number=N head_commit_id=<head_sha>` (squash only)
   - `pr_not_mergeable`, `pr_head_moved`: nothing merged. `pr_already_merged`: go on with
     `merge_sha`
   - Set `allow_skipped_checks=true` only on the operator's explicit word for this PR, never
     automatically
   - `git_outcome_unknown`: NOT "nothing merged"; `pr_status`: merged: go on; open with the same
     `head_sha`: sleep, under a standing approval run its check again (not approved: `pr_status`
     again; still open: "possibly merged", emergency question, never release), then repeat
     `pr_merge` with the same `head_commit_id`; unknown again or unreadable: "possibly merged";
     closed: nothing merged
   - `merge_sha` null: `pr_status`; still null: "merged, deploy not found"
4. Write `merge_sha` (and the run id) in status lines and the `lease_release` note at once
5. `run_wait ref=<merge_sha>` (or `run_status`) within `run_find_wait_minutes` until a row's
   `workflow` equals `deploy_workflow`; ignore others. None: "merged, deploy not found"
6. Wait on `run_id` within `deploy_wait_minutes`, by `run_subscribe run_id` (see above): `success`
   green; `waiting`, `pending`, `requested`, `blocked`, `queued`, `in_progress`, `running` keep
   waiting; other final red; not final at the bound "did not finish"
7. `publish_step`, if any: on failure warn only, never change the outcome

Outcomes: as in rule 2, "Outcomes"; also `lease_release` when `session_git` was unusable before
anything was sent (`git_not_connected`, `git_write_denied`). "Possibly merged" or no verdict: KEEP
the lease.
