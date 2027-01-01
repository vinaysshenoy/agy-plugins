---
name: swarm-plan
description: >-
  Execute an implementation plan on a feature branch using Antigravity's native
  /swarm parallel workers (workspace: share) across dependency waves, paired
  with off-board cold code reviews, a 4-trigger review-churn redesign circuit
  breaker, whole-branch spec-drift review, and minor-findings triage. Use when
  asked to execute a plan in swarm mode.
---

# Swarm Plan

Execute a wave-based (or standard) implementation plan on a feature branch using Antigravity's native `swarm` tool for parallel slice implementation while keeping **all reviews and root-cause analyses strictly off-board and cold** via `invoke_subagent`.

You are strictly the **Coordinator**: do not write repository code yourself. Use `swarm` workers (`workspace: "share"`) for implementation and fixes, `invoke_subagent` with `swarm-cold-reviewer` for unbiased code reviews, and `invoke_subagent` with `swarm-rca-analyst` when the review-churn circuit breaker trips.

## Model Tiering

- **Per-slice implementers (`swarm add`) & per-slice cold reviewers (`invoke_subagent`)**: `Gemini Helium (Medium)`.
- **Optional stall watchdog (`monitor`, for waves with 2+ concurrent workers)**: `Gemini Helium (Low)`.
- **Circuit-breaker RCA (`swarm-rca-analyst`), approved redesign rework & re-review, and whole-branch review/fixes**: `Gemini Neon (High)`.

## Swarm & Circuit-Breaker Rules

- **Activate Swarm cleanly**: You are explicitly authorized by this skill to call the `swarm` tool (`title`, `add`, `status`, `model`, `kill`). Before adding the first worker, set a short swarm title with `swarm(action: "title", ...)` and read the `swarm_pane` skill so the Swarm UI Overview stays up to date.
- **Parallel waves & disjoint ownership**:
  - Group independent steps with non-overlapping files into a **Wave**. If the plan wasn't written in waves, partition only genuinely disjoint steps into parallel slices; never force artificial parallelism on coupled files.
  - Every `swarm add` brief MUST specify: (1) exact **owned paths** (worker must not edit outside them), (2) contract/plan section + any approved design changes, (3) exact build/test commands to pass, (4) explicit instruction to commit cleanly to its own worktree branch, NEVER push, and post its worktree path + branch/commit SHA when done.
  - Use `workspace: "share"` for every editing worker so parallel slices never collide.
  - If a wave has 2+ concurrent workers, you may add a `monitor` worker (`model: "Gemini Helium (Low)"`, `workspace: "inherit"`) following the `swarm_monitor` skill, and `kill` it once implementation finishes.
- **Off-board cold reviews (anti-rubber-stamp)**:
  - NEVER use an on-board swarm worker for code review (on-board workers see implementer chatter and happy-path summaries).
  - Always spawn a **fresh** `swarm-cold-reviewer` via `invoke_subagent` (`Workspace: "inherit"`) for every review pass. Pass ONLY: absolute plan path, assigned slice + owned paths, exact diff scope (`git -C <worktree_path> diff <wave_base_sha>...HEAD` or `<wave_base_sha>...<worker_branch>`), approved design changes, and (Round 2+) the written fix history. Never pass the worker's board self-summary.
- **Fix gating**: Trigger a fix round ONLY on **Blocking** or **Major** findings (folding in same-review Minors). If `No findings.` or Minor-only, record deferred minors for the final report and land the slice.
- **Fix history & Attribution**:
  - Maintain a written fix history per slice (and for whole-branch review): findings addressed, files/functions changed, behavior changed, plus worker/subagent conversation IDs.
  - From Round 2 onward, pass the fix history to `swarm-cold-reviewer` so it labels each Blocking/Major finding with `Area` and `Attribution` (`fix-induced` | `original` | `unclear`). Treat `unclear` as `fix-induced`; never relabel a finding as `original` from memory.
- **4-Trigger Review-Churn Circuit Breaker (Cycle Check)**:
  - After every review from Round 2 onward—before any fix round and before the cap question—print the short cycle-check block (each Blocking/Major finding with its attribution and area, then each trigger `yes`/`no`):
    1. **Fix-induced**: two consecutive reviews each have >= 1 `fix-induced` Blocking/Major finding.
    2. **Same area**: a Blocking/Major finding is in an area an earlier fix round already touched for a Blocking/Major finding.
    3. **Oscillation**: a Blocking/Major finding conflicts with an earlier fix.
    4. **No convergence**: Round 3+ of the loop still has Blocking/Major findings.
  - **When ANY trigger is `yes`**, the circuit breaker trips: DO NOT patch. Pause downstream waves, run `git status --porcelain` guard around a fresh `swarm-rca-analyst` (`Model: "Gemini Neon (High)"`, `Workspace: "inherit"` via `invoke_subagent`) with the plan, spec (if present), slice/wave context, full fix history, every review verbatim, cycle-check block, earlier redesigns, and coordinator + subagent/worker transcript paths.
  - Present the analyst's verbatim report via `ask_question` (`(Recommended) Approve redesign`, `Run a normal fix round instead`, `Accept current state and continue`, `Stop here`) and **wait for explicit user approval**.
  - On approval: upgrade the worker to `Gemini Neon (High)` via `swarm(action: "model", ...)` (or spawn a fresh `Gemini Neon (High)` rework worker if collapsing slices), rework along the approved brief, re-review with a fresh cold `swarm-cold-reviewer` (`Model: "Gemini Neon (High)"`), and broadcast the approved design change on the board so concurrent/later waves stay aligned.
- **Cap**: Cap every slice loop and whole-branch loop at **3 fix rounds** (counting redesigns). On cap, run the cycle check first (running `swarm-rca-analyst` beforehand if triggered), then ask the user via `ask_question` (always keeping the redesign option).
- **Safe landing BEFORE `swarm kill`**: `swarm(action: "kill", ...)` permanently deletes a worker's `share` workspace. Always **merge or cherry-pick** a clean worker's branch into your feature branch, verify clean state, commit/push (`git push` as its own isolated command), and ONLY THEN `kill` the worker.
- **Read-only guards & User answers**: Check `git status --porcelain` before/after every `swarm-cold-reviewer` and `swarm-rca-analyst` call. Never treat frustration, complaints, or ambiguous replies as approval to continue.

---

## Steps

1. **Setup**
   1. Resolve the plan to an absolute path and read it in full. Auto-detect any sibling `spec.md` (or use `spec_path` passed by `swarm-feature`).
   2. Check `git status --porcelain`; if unrelated uncommitted changes exist, ask the user how to proceed.
   3. Reuse the active feature branch & `base_ref` if called from `swarm-feature`; otherwise record `base_ref` and create a new descriptive feature branch.
   4. Call `swarm(action: "title", ...)` and publish an `update_steps` checklist (each wave, whole-branch review, final report).
2. **Per Wave** (mark wave `in_progress` -> `done`):
   1. Record `<wave_base_sha>` (`git rev-parse HEAD`) on the feature branch.
   2. Spawn one `swarm add` worker (`workspace: "share"`, `model: "Gemini Helium (Medium)"`) per disjoint slice in the wave. Wait for workers to post ready on the board.
   3. As each slice finishes, run off-board cold `swarm-cold-reviewer` (`Gemini Helium (Medium)`), iterate fixes/cycle-checks/circuit-breaker per rules above until clean, then **land** (merge/cherry-pick) the worker's commits onto the feature branch, push (isolated `git push`), and `swarm(action: "kill", name: "<worker>")`.
   4. If a wave landed 2+ parallel slices, run the project's integration build/test suite on the merged feature branch before starting the next wave.
3. **Whole-Branch Cold Review & Fix Cycle**
   1. Verify `git status --porcelain` before/after and run a fresh off-board `swarm-cold-reviewer` (`Model: "Gemini Neon (High)"`) on `git diff <base_ref>...HEAD` against the entire `plan.md` (and `spec.md` if present, auditing for spec drift and cross-slice integration seams).
   2. If Blocking/Major findings exist, spawn a rework worker (`model: "Gemini Neon (High)"`, `workspace: "share"`), fix, land, commit, push, kill worker, and re-review (subject to the same 4-trigger circuit breaker and 3-round cap).
4. **Cleanup & Final Report**
   1. `swarm(action: "kill", ...)` any remaining utility workers (such as `monitor`).
   2. Mark all steps `done` and report:
      - Branch name, `base_ref`, commits pushed, and waves executed
      - **Minor findings triage**: deferred minors grouped into **Worth fixing** vs **Skip / low-value** with 1-line rationale each (never brush off unknown-cause failures or flaky tests as "ignore")
      - Any circuit-breaker redesigns (wave/slice, root cause, new approach, cross-slice consequences, user decision, outcome)
      - Unresolved issues and user-accepted trade-offs
