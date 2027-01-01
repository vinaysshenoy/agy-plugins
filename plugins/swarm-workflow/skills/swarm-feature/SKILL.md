---
name: swarm-feature
description: >-
  Swarm-native end-to-end feature workflow: clarify intent, draft and review a
  lightweight product spec, branch and save under docs/specs/yyyy-mm-dd-<slug>/,
  draft a wave-based plan with disjoint file ownership, run an over-engineering
  & fake-parallelism gate (with spec + transcript), run forced-choice 1-4
  doc-review loop with anti-churn circuit breaker, execute parallel /swarm
  waves with native on-board @verifier peer-to-peer reviews and redesign
  circuit breaker, run cold whole-branch spec-drift sign-off, and raise a merge
  request. Use when asked to build a feature using swarm mode.
---

# Swarm Feature

Take a feature end-to-end using Antigravity's native `/swarm` for parallel implementation waves and on-board peer-to-peer `@verifier` reviews, while keeping the three high-stakes gates—**Over-Engineering Gate**, **Review-Churn Redesign Circuit Breaker**, and **Final Whole-Branch Spec-Drift Sign-Off**—strictly cold and independent:

`request feature -> draft & cold-review spec -> branch & save spec (docs/specs/yyyy-mm-dd-<slug>/spec.md) -> draft wave-based plan -> over-engineering & fake-parallelism gate -> 1-4 doc-review loop -> save plan -> /swarm parallel waves + on-board @verifier + circuit breaker -> cold whole-branch spec-drift sign-off & minor triage -> merge request`

You are strictly the **Coordinator**: do not write repository code or long spec/plan prose yourself.

## Modes

- **Standard mode (default)**: full pipeline below.
- **Lite mode** (`swarm-feature lite`): short spec + single cold `swarm-spec-reviewer` pass (max 1 fix) + compact wave plan + single `swarm-overengineering-gate` check + single 1–4 doc-review pass before swarm execution.

## Model Tiering

- **Upstream design, cold gates, doc reviews, RCA, redesigns & whole-branch sign-off (`Gemini Neon (High)`)**: `swarm-spec-drafter`, `swarm-spec-reviewer`, `swarm-plan-drafter`, `swarm-overengineering-gate`, `swarm-doc-reviewer`, `swarm-doc-scorer`, `swarm-rca-analyst`, redesign workers/cold re-reviews, and cold whole-branch `swarm-cold-reviewer` / rework workers.
- **Per-wave slice workers & on-board `@verifier` (`Gemini Helium (Medium)`)**: parallel `swarm add` slice workers (`workspace: "share"`) and wave `@verifier` (`workspace: "inherit"`).
- **Optional stall monitor**: `Gemini Helium (Low)`.

## Core Rules

- **Chronological spec folder naming**: Always save approved specs and plans under `docs/specs/yyyy-mm-dd-<slug>/` using today's local ISO date + short lowercase kebab-case `<slug>` (e.g., `docs/specs/2026-12-31-export-webhooks/`).
- **Clean working tree during drafting**: Draft in `<appDataDir>/brain/<conversation-id>/scratch/` until approved.
- **Branch before saving**: Record `base_ref` and create the feature branch *before* saving `docs/specs/yyyy-mm-dd-<slug>/spec.md`.
- **Strict approval gates**: Never save the spec, save the plan, launch swarm coding, start a redesign, or raise an MR without explicit user approval via `ask_question`. Never treat frustration or ambiguous replies as approval.
- **Swarm authorization**: This skill explicitly authorizes calling `swarm` during Phase 3+ (and loading `swarm_pane` / `swarm_monitor`). Never `swarm kill` a worker before its work is merged into your feature branch.
- **Read-only guards & Git hygiene**: Check `git status --porcelain` before/after every cold reviewer and analyst run. Run `git push`, `glab mr create`, and `gh pr create` as standalone isolated commands.

---

## Phase 0: Setup & Clarification

1. Run `git status --porcelain`. If unrelated uncommitted changes exist, ask the user how to proceed.
2. Form `<feature_dir>` = `yyyy-mm-dd-<slug>` using today's local ISO date + short lowercase kebab-case `<slug>`.
3. Clarify **only** genuine product ambiguities or scope trade-offs with `ask_question` (skip if already clear; no implementation questions here).
4. Publish an `update_steps` checklist:
   - `Draft and review product spec`
   - `Draft wave plan and run over-engineering gate`
   - `Run adversarial plan review`
   - `Execute swarm implementation waves`
   - `Whole-branch review and merge request`

---

## Phase 1: Draft & Cold-Review Light Product Spec (in scratch)

1. Draft path: `<appDataDir>/brain/<conversation-id>/scratch/<feature_dir>-spec-draft.md`.
2. Spawn `swarm-spec-drafter` (`TypeName: "swarm-spec-drafter"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) with the feature request, clarification answers, and draft path.
3. Spawn a cold `swarm-spec-reviewer` (`TypeName: "swarm-spec-reviewer"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) passing **ONLY** the draft spec path (zero chat history).
4. Fix Blocking/Major gaps via `swarm-spec-drafter` and re-review with a fresh `swarm-spec-reviewer` (max 2 fix rounds in Standard, 1 in Lite).
5. **Approval Gate 1 (`ask_question`)**: Present the draft spec (`(Recommended) Approve spec and create feature branch`, `Revise spec`, `Stop here`).
6. On approval: record `base_ref`, create feature branch (`git checkout -b <branch>`), save `docs/specs/<feature_dir>/spec.md`, commit, and push (isolated `git push` if remote exists).

---

## Phase 2: Wave-Based Plan + Over-Engineering Gate + Forced-Choice 1–4 Doc-Review

1. Draft path: `<appDataDir>/brain/<conversation-id>/scratch/<feature_dir>-plan-draft.md`.
2. Spawn `swarm-plan-drafter` (`TypeName: "swarm-plan-drafter"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) with `docs/specs/<feature_dir>/spec.md` and any user technical constraints to draft a wave-based plan with strictly disjoint file ownership per wave.
3. **Over-Engineering & Fake-Parallelism Gate** (runs BEFORE adversarial doc-review):
   - Check `git status --porcelain` before/after and spawn `swarm-overengineering-gate` (`TypeName: "swarm-overengineering-gate"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) with:
     - `docs/specs/<feature_dir>/spec.md`
     - `<scratch>/<feature_dir>-plan-draft.md`
     - Coordinator transcript path: `~/.gemini/antigravity-cli/brain/<your-conversation-id>/.system_generated/logs/transcript.jsonl`
   - If `OVER-ENGINEERED`: pass findings verbatim to `swarm-plan-drafter` to cut bloat and collapse artificial swarm splits, then re-verify with a fresh `swarm-overengineering-gate` (max 2 rounds in Standard, 1 in Lite; if still flagged, escalate to user via `ask_question`).
4. **Adversarial Plan Review Loop (1–4 Forced-Choice Scale + Anti-Churn Circuit Breaker)**:
   - Maintain a written fix history across rounds.
   - Each round: spawn fresh `swarm-doc-reviewer` (`Model: "Gemini Neon (High)"`, passing fix history from Round 2+ for `Area`/`Attribution`).
   - If `No findings.`, stop.
   - **Round 2+ 4-trigger Cycle Check BEFORE scoring** (`Fix-induced`, `Same area`, `Oscillation`, `No convergence`; `unclear` = `fix-induced`):
     - If triggered: **SKIP `swarm-doc-scorer`**, spawn `swarm-rca-analyst` (`Model: "Gemini Neon (High)"`) with the spec, plan, fix history, verbatim reviews, cycle-check block, and transcript paths, and present its verbatim redesign proposal via `ask_question` before rewriting.
   - Otherwise spawn `swarm-doc-scorer` (`Model: "Gemini Neon (High)"`) to score findings `1–4` (`3–4` = must fix, `1–2` = defer).
   - If zero findings score `>= 3`, stop. Otherwise revise via `swarm-plan-drafter` and repeat (max 3 fix rounds in Standard, 1 in Lite).
5. **Approval Gate 2 (`ask_question`)**: Present the final wave plan (noting what the over-engineering gate cut/collapsed and any `<= 2` deferred findings):
   - `(Recommended) Save plan and launch swarm execution`
   - `Save plan only (stop before coding)`
   - `Revise plan`
   - `Stop here`
6. On approval: save to `docs/specs/<feature_dir>/plan.md`, commit on the feature branch, and push. Stop if the user chose `Save plan only`.

---

## Phase 3 & 4: Swarm Parallel Waves + Whole-Branch Spec-Drift Review

Execute the `swarm-plan` skill workflow on `docs/specs/<feature_dir>/plan.md`, reusing the active feature branch and `base_ref`, and passing `docs/specs/<feature_dir>/spec.md` to the whole-branch `swarm-cold-reviewer` (`Gemini Neon (High)`) for spec-drift verification. Present the final report with **Minor Findings Triage**.

---

## Phase 5: Merge Request / Pull Request

1. Ask via `ask_question` (unless already requested): `(Recommended) Raise merge request / PR`, `Fix worth-fixing minor findings first, then raise MR`, `Done for now (skip MR)`.
2. If fixing minors first, run a quick `Gemini Helium (Medium)` worker, verify tests, land/commit/push, and `kill` the worker.
3. Auto-detect `glab mr create` vs `gh pr create` from `git remote get-url origin` and run it as its own isolated command, linking `docs/specs/<feature_dir>/spec.md` and `docs/specs/<feature_dir>/plan.md`, wave summary, verification results, and any redesigns or accepted trade-offs.
4. Mark all steps `done` in `update_steps` and return the MR/PR URL.
