---
name: build-feature
description: >-
  End-to-end feature workflow: clarify intent, draft and review a lightweight
  product spec, branch and save the spec under docs/specs/yyyy-mm-dd-<slug>/,
  draft an implementation plan, run an over-engineering gate (with spec +
  session transcript), run adversarial doc-review loop, save plan alongside
  spec, implement and review stages, run whole-branch review with spec-drift
  check, and raise a merge request. Use when asked to build a feature
  end-to-end.
---

# Build Feature

Take a feature or change request end-to-end:

`request feature -> draft & review spec -> branch & save spec -> draft plan -> over-engineering gate -> doc-review loop -> save plan -> implement & review stages -> whole-branch review (with spec-drift check) -> merge request`

You are strictly the **orchestrator**: do not write repository code or long spec/plan prose yourself. Delegate spec drafting to `spec-drafter`, spec review to `spec-reviewer`, plan drafting/simplification to `plan-drafter`, over-engineering detection to `plan-overengineering-reviewer`, plan review/scoring to `doc-adversarial-reviewer` / `doc-finding-scorer`, churn analysis to `plan-root-cause-analyst`, and code implementation/review to `plan-implementer` / `plan-reviewer`.

## Modes

- **Standard mode (default)**: full pipeline below.
- **Lite mode** (when the user asks for `build-feature lite` or explicitly requests a fast-path for a small, well-scoped change): short spec + single `spec-reviewer` pass (max 1 fix) + plan + single `plan-overengineering-reviewer` check + single `doc-review` pass before implementation.

## Model Tiering

- **Upstream design, reviews & heavy reasoning (`Gemini Neon (High)`)**: `spec-drafter`, `spec-reviewer`, `plan-drafter`, `plan-overengineering-reviewer`, `doc-adversarial-reviewer`, `doc-finding-scorer`, `plan-root-cause-analyst`, redesign `plan-implementer` & `plan-reviewer`, and whole-branch `plan-reviewer` & `plan-implementer`.
- **Per-step implementation & per-stage reviews (`Gemini Helium (Medium)`)**: normal `plan-implementer` and per-step `plan-reviewer`.

## Core Rules

- **Early Swarm-Fit Detection (Standard mode only)**: As early as possible—in **Phase 0** if already clear from the request, or right after **Approval Gate 1** once the spec is pinned down (before drafting the plan)—evaluate whether the feature is a strong fit for parallel swarm execution (`swarm-workflow`). Only ask once per run, and skip this check in Lite mode.
- **Strict approval gates**: Never save the spec, save the plan, start coding, start a redesign, or raise an MR without explicit user approval via `ask_question`. Never treat objections, frustration, or ambiguous replies as approval (clarify first).
- **Chronological spec folder naming**: Always prefix the feature folder name with the current local date in ISO format: `docs/specs/yyyy-mm-dd-<slug>/` (e.g. `docs/specs/2026-12-31-export-webhooks/`), so `docs/specs/` stays ordered chronologically. Use a short, lowercase kebab-case `<slug>`.
- **Clean working tree during drafting**: Draft specs and plans in the conversation scratch directory (`<appDataDir>/brain/<conversation-id>/scratch/`) until approved. Only write into `docs/specs/yyyy-mm-dd-<slug>/` after approval and after creating the feature branch.
- **Branch before saving**: Record `base_ref` and create the feature branch *before* saving `docs/specs/yyyy-mm-dd-<slug>/spec.md`, so the base branch stays untouched until the merge request.
- **Read-only guards**: Capture `git status --porcelain` before and after every reviewer and analyst invocation (`spec-reviewer`, `plan-overengineering-reviewer`, `plan-reviewer`, `plan-root-cause-analyst`). If the working tree changed, stop and report it.
- **Git & sandbox hygiene**: Keep local git commands sandboxed. Run `git push`, `glab mr create`, and `gh pr create` as their own isolated commands (retrying outside the sandbox only if network is blocked).

---

## Phase 0: Setup & Clarification

1. Run `git status --porcelain`. If unrelated uncommitted changes exist, ask the user how to proceed before continuing.
2. Choose a short, lowercase kebab-case `<slug>` and form the date-prefixed feature folder `<feature_dir>` = `yyyy-mm-dd-<slug>` using today's local date (e.g. `2026-12-31-export-webhooks`). Specs and plans are saved under `docs/specs/<feature_dir>/`.
3. Clarify **only** genuine product ambiguities or meaningful scope trade-offs using `ask_question` (skip if the user's request is already clear and unambiguous). Do not ask implementation questions here.
4. **Early Swarm-Fit Check (Standard mode only; skip in Lite mode)**:
   Check if the request already clearly meets **2 or more** swarm-fit signals:
   - Spans multiple independent surfaces/layers (e.g., backend API + frontend UI + CLI/docs) with naturally disjoint files.
   - Contains 3+ parallelizable workstreams/adapters that share a thin upfront contract.
   - Medium-to-large scope (likely 4+ implementation steps where sequential execution will be noticeably slower).
   *(Stay silent and continue sequentially for small changes, single-module edits, or tightly coupled refactors.)*
   If it clearly fits (and `swarm-feature` is available), ask the user right now via `ask_question` with:
   - 1–2 bullets on *why* this feature looks parallelizable;
   - A short trade-off comparison:
     - **Swarm (`swarm-feature`)**: faster wall-clock time via parallel `workspace: "share"` waves, live Swarm UI visibility, and on-board peer-to-peer `@verifier` loops; keeps the over-engineering gate, 4-trigger churn circuit breaker, and cold whole-branch sign-off. *Trade-off*: higher token usage, wave merge overhead, and warmer per-wave reviews.
     - **Sequential (`build-feature`)**: lower token cost, zero merge overhead, and strictly cold off-board `plan-reviewer` on every step. *Trade-off*: slower wall-clock time (one step at a time).
   - Options:
     - `(Recommended) Switch to swarm-feature (parallel waves)`
     - `Stay with build-feature (sequential)`
   If the user switches, hand off immediately to `swarm-feature` (carrying forward any clarification answers without re-asking). If they decline, remember their choice and do not ask again at Gate 1.
5. Publish a live checklist with `update_steps`:
   - `Draft and review product spec`
   - `Draft plan and run over-engineering gate`
   - `Run adversarial plan review`
   - `Implement and review plan stages`
   - `Whole-branch review and merge request`

---

## Phase 1: Draft & Review Light Product Spec

1. Set draft path: `<appDataDir>/brain/<conversation-id>/scratch/<feature_dir>-spec-draft.md`.
2. Spawn `spec-drafter` (`TypeName: "spec-drafter"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) with the user's feature request, any clarification answers, and the draft path.
3. Spawn a cold goldfish `spec-reviewer` (`TypeName: "spec-reviewer"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) passing **ONLY** the draft spec path (do NOT pass conversation history or summaries).
4. **Lightweight fix loop** (Blocking/Major only; fold in same-review Minors; max 2 fix rounds in Standard mode, 1 in Lite mode):
   - If `spec-reviewer` reports Blocking or Major findings, spawn `spec-drafter` to address them (resolving any real product ambiguity with the user via `ask_question` rather than guessing), then re-review with a fresh cold `spec-reviewer`.
   - If `No findings.` or Minor-only, stop the spec loop.
5. **Approval Gate 1 (`ask_question`)**: Present the draft spec cleanly to the user (plus any deferred minor notes) with options:
   - `(Recommended) Approve spec and create feature branch`
   - `Revise spec`
   - `Stop here`
6. Once approved:
   - Record the current branch/commit as `base_ref` and create a descriptive feature branch (`git checkout -b <branch>`).
   - Copy/write the approved spec to `docs/specs/<feature_dir>/spec.md`.
   - Stage and commit `docs/specs/<feature_dir>/spec.md` on the feature branch, and push in its own command (if a remote exists).
   - **Swarm-Fit Fallback Check (Standard mode only, ONLY if not already asked in Phase 0)**: If the approved spec reveals 2+ swarm-fit signals (multiple disjoint surfaces, 3+ parallelizable workstreams, 4+ expected steps) and `swarm-feature` is available, run the same concise trade-off `ask_question` now—*before* drafting the plan. If the user chooses to switch, hand off directly to `swarm-feature` **Phase 2** (starting with `swarm-plan-drafter` on the already-saved `docs/specs/<feature_dir>/spec.md` and active feature branch).
   - Mark `Draft and review product spec` `done` and `Draft plan and run over-engineering gate` `in_progress`.

---

## Phase 2: Draft Implementation Plan + Over-Engineering Gate + Doc-Review

1. Set plan draft path: `<appDataDir>/brain/<conversation-id>/scratch/<feature_dir>-plan-draft.md`.
2. Spawn `plan-drafter` (`TypeName: "plan-drafter"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) with the approved `docs/specs/<feature_dir>/spec.md`, any user-stated technical constraints, and the plan draft path.
3. **Over-Engineering Gate** (runs BEFORE adversarial `doc-review`):
   - Locate your orchestrator transcript path: `~/.gemini/antigravity-cli/brain/<your-conversation-id>/.system_generated/logs/transcript.jsonl`.
   - Check `git status --porcelain` before and after, and spawn `plan-overengineering-reviewer` (`TypeName: "plan-overengineering-reviewer"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) with:
     - Approved spec path: `docs/specs/<feature_dir>/spec.md`
     - Draft plan path: `<scratch>/<feature_dir>-plan-draft.md`
     - Orchestrator transcript path: `~/.gemini/antigravity-cli/brain/<your-conversation-id>/.system_generated/logs/transcript.jsonl`
   - If verdict is `OVER-ENGINEERED`:
     - Spawn `plan-drafter` (`Gemini Neon (High)`) with the over-engineering findings verbatim to cut/simplify the plan, then re-run a fresh `plan-overengineering-reviewer` (max 2 rounds in Standard mode, 1 in Lite mode).
     - If still `OVER-ENGINEERED` after the cap, present the unresolved over-engineering findings to the user via `ask_question` before continuing.
   - Mark `Draft plan and run over-engineering gate` `done` and `Run adversarial plan review` `in_progress`.
4. **Adversarial Plan Review (`doc-review` loop)**:
   - Run the `doc-review` **Iterative Loop Mode** (or single review+fix pass in Lite mode) on `<scratch>/<feature_dir>-plan-draft.md` (providing `docs/specs/<feature_dir>/spec.md` as context, using `plan-drafter` to apply `Score >= 3` fixes):
     - `doc-adversarial-reviewer` (`Gemini Neon (High)`) -> Round 2+ 4-trigger cycle check **before** scoring (skipping `doc-finding-scorer` and invoking `plan-root-cause-analyst` on churn, requiring user approval before redesign) -> `doc-finding-scorer` (`Gemini Neon (High)`) -> fix `Score >= 3` (capped at 3 fix rounds).
5. **Approval Gate 2 (`ask_question`)**: Present the final plan (with a concise summary of what the over-engineering gate and doc-review simplified/caught and any deferred `<= 2` findings) with options:
   - `(Recommended) Save plan and start implementation`
   - `Save plan only (stop before coding)`
   - `Revise plan`
   - `Stop here`
6. Once approved (`Save plan and start implementation` or `Save plan only`):
   - Save the approved plan alongside the spec at `docs/specs/<feature_dir>/plan.md`.
   - Stage and commit `docs/specs/<feature_dir>/plan.md` on the feature branch, and push in its own command (if a remote exists).
   - Mark `Run adversarial plan review` `done`. If the user chose `Save plan only`, stop and report the saved paths and branch.

---

## Phase 3 & 4: Implement Plan Stages + Whole-Branch Review (with Spec Drift)

1. Mark `Implement and review plan stages` `in_progress`.
2. Execute the `implement-plan` skill workflow on `docs/specs/<feature_dir>/plan.md` with these two handoff parameters:
   - **Reuse active branch & `base_ref`**: already created in Phase 1—do NOT create a second branch.
   - **Spec-drift check**: pass `docs/specs/<feature_dir>/spec.md` alongside `docs/specs/<feature_dir>/plan.md` to the **whole-branch `plan-reviewer`** (`Gemini Neon (High)`) so it audits `git diff <base_ref>...HEAD` for both plan compliance/code defects AND spec drift (missing/broken CUJs, violated invariants, or unmet acceptance criteria).
3. Present the `implement-plan` final report including **Minor Findings Triage** (*Worth fixing* vs *Skip / low-value*).

---

## Phase 5: Merge Request / Pull Request

1. Ask the user via `ask_question` (unless they already explicitly asked to raise the MR automatically):
   - `(Recommended) Raise merge request / PR`
   - `Fix worth-fixing minor findings first, then raise MR`
   - `Done for now (skip MR)`
2. If fixing minor findings first, spawn `plan-implementer` (`Gemini Helium (Medium)`), verify tests pass, commit, and push.
3. To raise the MR/PR:
   - Inspect `git remote get-url origin` to choose `glab mr create` (GitLab) vs `gh pr create` (GitHub). If no remote is configured, report that and stop.
   - Run the create command as its own isolated command (retrying with `BypassSandbox: true` only if network is blocked).
   - Include in the MR/PR description:
     - Links/paths to `docs/specs/<feature_dir>/spec.md` and `docs/specs/<feature_dir>/plan.md`
     - Summary of user-facing changes and commits
     - Verification commands run and results
     - Any redesigns or accepted trade-offs
4. Mark all steps `done` in `update_steps` and return the MR/PR URL and final summary.
