---
name: swarm-plan
description: >-
  Execute an implementation plan on a feature branch using Antigravity's native
  /swarm parallel workers (workspace: share) and on-board peer-to-peer
  @verifier reviews across dependency waves, paired with a 4-trigger
  review-churn redesign circuit breaker (cold swarm-rca-analyst), cold
  whole-branch spec-drift sign-off, and minor-findings triage. Use when asked
  to execute a plan in swarm mode.
---

# Swarm Plan

Execute a wave-based (or standard) implementation plan on a feature branch using Antigravity's native `swarm` tool: parallel slice implementers (`workspace: "share"`) bounce directly with an on-board `@verifier` on the shared board, while **high-stakes circuit-breaker RCA and final whole-branch sign-off stay strictly cold and off-board** via `invoke_subagent`.

You are strictly the **Coordinator**: do not write repository code yourself. Manage waves, land verified slices onto the feature branch, run the 4-trigger cycle check on Round 2+ findings, invoke `swarm-rca-analyst` when the circuit breaker trips, and run the final cold `swarm-cold-reviewer` whole-branch sign-off.

## Model Tiering

- **Per-wave slice implementers & on-board `@verifier` (`swarm add`)**: `Gemini Helium (Medium)`.
- **Optional stall watchdog (`monitor`, for waves with 2+ concurrent workers)**: `Gemini Helium (Low)`.
- **Circuit-breaker RCA (`swarm-rca-analyst`), approved redesign rework & cold re-review, and cold whole-branch sign-off/fixes**: `Gemini Neon (High)`.

## Swarm, Board Hygiene & Circuit-Breaker Rules

- **Activate Swarm cleanly**: You are explicitly authorized by this skill to call `swarm` (`title`, `add`, `status`, `model`, `kill`). Before adding the first worker, set a short title with `swarm(action: "title", ...)` and read the `swarm_pane` skill so the Swarm UI Overview stays up to date.
- **Parallel waves & disjoint ownership**:
  - Group independent steps with non-overlapping files into a **Wave**. Never force artificial parallelism on coupled files.
  - Use `workspace: "share"` for every editing worker. Each slice worker's brief MUST specify:
    1. Exact **owned paths** (worker must not edit outside them).
    2. Plan section / contract + any approved design changes.
    3. Exact build/test commands to pass before reporting ready.
    4. Commit cleanly to its own worktree branch and NEVER push.
    5. **Board Receipt Rule (anti-happy-path bias)**: when done, post ONLY a terse receipt mentioning `@verifier` (no persuasive prose or "everything works!" self-summaries): `slice`, `branch`, `commit SHA`, `worktree path`, `files changed`, `test commands run`.
  - If a wave has 2+ concurrent workers, you may add a `monitor` worker (`model: "Gemini Helium (Low)"`, `workspace: "inherit"`) following `swarm_monitor`, and `kill` it at cleanup.
- **Native on-board `@verifier` (per-wave peer-to-peer review)**:
  - Add one `@verifier` worker per 2–4 slice workers (`workspace: "inherit"`, `model: "Gemini Helium (Medium)"`).
  - `@verifier`'s brief MUST enforce:
    - Strictly read-only inspection (`git diff <wave_base_sha>...<worker_branch>`, `git show`, file reads); NEVER edit files, NEVER run builds/tests/scripts that dirty the working tree, and NEVER read gitignored run/benchmark/test-output directories.
    - Verify the worker stayed strictly inside its assigned **owned paths** (flag out-of-bounds edits as Blocking).
    - Apply anti-self-censorship & fault-injection mindset: actively try to break validators, assertions, error paths, and edge cases; do not treat the plan as an excuse for flawed heuristics. Every finding cites exact `file:line` + concrete `situation -> action -> failure`.
    - **Round 1**: If Blocking/Major findings exist, `@verifier` posts them directly to `@<worker>` on the board so `@<worker>` fixes immediately (folding in same-review Minors) and re-mentions `@verifier` with a terse fix receipt (findings addressed, files/functions changed, behavior changed). If `No findings.` or Minor-only, `@verifier` posts `CLEAR` + any minor findings and mentions `@coordinator`.
    - **Round 2+**: `@verifier` MUST label every Blocking/Major finding with `Area` and `Attribution` (`fix-induced` | `original` | `unclear`) based on the prior fix receipt(s), and MUST mention `@coordinator` (telling `@<worker>` to **hold** until `@coordinator` runs the cycle check!).
- **4-Trigger Review-Churn Circuit Breaker (Cycle Check)**:
  - Whenever `@verifier` posts Round 2+ Blocking/Major findings (or on whole-branch Round 2+), before any fix round and before the cap question, print the short cycle-check block (each Blocking/Major finding with its attribution and area, treating `unclear` as `fix-induced` and never relabeling as `original`; then each trigger `yes`/`no`):
    1. **Fix-induced**: two consecutive reviews each have >= 1 `fix-induced` Blocking/Major finding.
    2. **Same area**: a Blocking/Major finding is in an area an earlier fix round already touched for a Blocking/Major finding.
    3. **Oscillation**: a Blocking/Major finding conflicts with an earlier fix.
    4. **No convergence**: Round 3+ of the loop still has Blocking/Major findings.
  - **If NO trigger fires** (and under the 3-round cap): post `@<worker>` on the board clearing it to run the next fix round.
  - **If ANY trigger fires**, the circuit breaker trips: DO NOT patch. Pause dependent waves, check `git status --porcelain` before/after, and spawn a fresh **off-board** `swarm-rca-analyst` (`TypeName: "swarm-rca-analyst"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"` via `invoke_subagent`) with the plan, spec (if present), slice/wave context, full fix history, every review verbatim, cycle-check block, earlier redesigns, and coordinator + worker transcript paths.
  - Present the analyst's verbatim report via `ask_question` (`(Recommended) Approve redesign`, `Run a normal fix round instead`, `Accept current state and continue`, `Stop here`) and **wait for explicit user approval**.
  - On approval: upgrade the worker to `Gemini Neon (High)` via `swarm(action: "model", ...)` (or spawn a fresh `Gemini Neon (High)` rework worker if collapsing slices), broadcast the approved design change to `@all` on the board, and verify the rework with a fresh **off-board** `swarm-cold-reviewer` (`Model: "Gemini Neon (High)"` via `invoke_subagent`).
- **Cap**: Cap every slice loop and whole-branch loop at **3 fix rounds** (counting redesigns). On cap, run the cycle check first (running `swarm-rca-analyst` beforehand if triggered), then ask the user via `ask_question` (always keeping the redesign option).
- **Safe landing BEFORE `swarm kill`**: `swarm(action: "kill", ...)` permanently deletes a worker's `share` workspace. Always **merge or cherry-pick** a clean worker's branch into your feature branch, verify clean state, commit/push (`git push` as its own isolated command), and ONLY THEN `kill` the worker.
- **Cold Whole-Branch Sign-Off (Independent Safety Net)**: After all waves land, run a fresh **off-board** `swarm-cold-reviewer` (`Model: "Gemini Neon (High)"` via `invoke_subagent`) with zero access to board chatter so anything `@verifier` missed or rubber-stamped during waves—plus cross-slice integration seams and `spec.md` drift—is caught before MR.
- **Read-only guards & User answers**: Check `git status --porcelain` before/after every off-board `swarm-cold-reviewer` and `swarm-rca-analyst` call. Never treat frustration, complaints, or ambiguous replies as approval to continue.

---

## Steps

1. **Setup**
   1. Resolve the plan to an absolute path and read it in full. Auto-detect any sibling `spec.md` (or use `spec_path` passed by `swarm-feature`).
   2. Check `git status --porcelain`; if unrelated uncommitted changes exist, ask the user how to proceed.
   3. Reuse the active feature branch & `base_ref` if called from `swarm-feature`; otherwise record `base_ref` and create a new descriptive feature branch.
   4. Call `swarm(action: "title", ...)`, load `swarm_pane`, and publish an `update_steps` checklist (each wave, whole-branch cold sign-off, final report).
2. **Per Wave** (mark wave `in_progress` -> `done`):
   1. Record `<wave_base_sha>` (`git rev-parse HEAD`) on the feature branch.
   2. Ensure an on-board `@verifier` (`workspace: "inherit"`, `model: "Gemini Helium (Medium)"`) is active for this wave, and spawn one `swarm add` worker (`workspace: "share"`, `model: "Gemini Helium (Medium)"`) per disjoint slice in the wave.
   3. Let slice workers and `@verifier` bounce peer-to-peer on Round 1; step in for Round 2+ cycle checks, circuit-breaker RCA, or whenever `@verifier` posts `CLEAR`.
   4. For each cleared slice: record deferred minors, **land** (merge/cherry-pick) the worker's branch onto the feature branch, push (isolated `git push`), and `swarm(action: "kill", name: "<worker>")`.
   5. If a wave landed 2+ parallel slices, run the project's integration build/test suite on the merged feature branch before starting the next wave. (`kill` and recreate `@verifier` between waves so each wave starts fresh.)
3. **Cold Whole-Branch Sign-Off & Fix Cycle**
   1. `swarm(action: "kill", ...)` any remaining wave `@verifier` / `monitor` workers.
   2. Verify `git status --porcelain` before/after and spawn a fresh **off-board** `swarm-cold-reviewer` (`TypeName: "swarm-cold-reviewer"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) on `git diff <base_ref>...HEAD` against the entire `plan.md` (and `spec.md` if present, auditing for spec drift and cross-slice integration seams).
   3. If Blocking/Major findings exist, spawn a rework worker (`model: "Gemini Neon (High)"`, `workspace: "share"`), fix, land, commit, push, `kill` worker, and re-review with a fresh off-board `swarm-cold-reviewer` (`Gemini Neon (High)`), subject to the same 4-trigger circuit breaker and 3-round cap.
4. **Final Report**
   Mark all steps `done` and report:
   - Branch name, `base_ref`, commits pushed, and waves executed
   - **Minor findings triage**: deferred minors grouped into **Worth fixing** vs **Skip / low-value** with 1-line rationale each (never brush off unknown-cause failures or flaky tests as "ignore")
   - Any circuit-breaker redesigns (wave/slice, root cause, new approach, cross-slice consequences, user decision, outcome)
   - Unresolved issues and user-accepted trade-offs
