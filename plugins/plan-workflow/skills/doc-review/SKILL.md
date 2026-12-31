---
name: doc-review
description: >-
  Adversarial review of a document (plan, spec, RFC, or design doc) with
  forced-choice 1-4 impact scoring. Supports single-pass review (default), lightweight
  product-only spec review mode, and a dedicated iterative fix-and-re-review
  loop mode with anti-churn cycle detection and root-cause redesign proposals.
  Use when asked to review a document, spec, or plan.
---

# Adversarial Document Review

Review the document specified by the user (via path or `@` mention). Do not review the document yourself; delegate strictly to `spec-reviewer` (spec mode), `doc-adversarial-reviewer`, `doc-finding-scorer`, and (on churn) `plan-root-cause-analyst`.

## Model Tiering

- All document and spec review subagents (`spec-reviewer`, `doc-adversarial-reviewer`, `doc-finding-scorer`, `plan-root-cause-analyst`) run on `Model: "Gemini Neon (High)"` with `Workspace: "inherit"`.

## Mode Selection

- **Single-pass mode (default)**: when asked to review a plan, RFC, or design doc (`/doc-review <path>`, "do a doc-review of ...").
- **Spec review mode**: when asked to review a product spec (e.g., `/doc-review --spec <path>`, "spec review of ...", or when targeting a lightweight product `spec.md`). Uses `spec-reviewer` strictly from a product angle (no implementation checks, no 1–4 scorer).
- **Loop mode**: when the user asks to iterate, fix findings above a threshold, or run doc-review in a loop (e.g., "doc-review loop", "review and fix findings scored >= 3 until clean"). Default score threshold is **`>= 3`** on the 1–4 scale (`3` and `4` must be fixed; `1` and `2` are deferred) unless the user specifies another threshold.

---

## Mode 1: Single-Pass Review (Default)

1. Resolve the target document to an absolute file path. If no document was given or the path is ambiguous, ask before proceeding.
2. Spawn a fresh `doc-adversarial-reviewer` (`TypeName: "doc-adversarial-reviewer"`, `Role: "Adversarial doc reviewer"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) with the absolute path. Wait for its findings.
3. If it returned `No findings.` (ignoring surrounding whitespace), report `No findings.` and stop.
4. Otherwise spawn `doc-finding-scorer` (`TypeName: "doc-finding-scorer"`, `Role: "Doc finding scorer"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) with the absolute path and the reviewer's findings **verbatim**. Wait for its output.
5. Return the scorer's output **unchanged** as the final report, with no added commentary.

---

## Mode 2: Spec Review Mode (Lightweight, Product-Only)

1. Resolve the target spec document to an absolute file path. If missing or ambiguous, ask before proceeding.
2. Spawn a fresh, cold `spec-reviewer` (`TypeName: "spec-reviewer"`, `Role: "Product spec reviewer"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) passing **ONLY** the absolute spec path (no conversation history or implementation notes).
3. Return `spec-reviewer`'s output **unchanged** (`No findings.` or Blocking/Major/Minor findings), with no added commentary.

---

## Mode 3: Iterative Loop Mode (`fix >= 3` + Anti-Churn Gate)

1. Resolve the target document to an absolute path and publish a live checklist with `update_steps`.
2. Keep a written **fix history** across rounds: findings addressed, sections changed, and what behavior/design was added or changed. Track subagent conversation IDs returned by `invoke_subagent`.
3. For each round:
   1. Spawn a fresh `doc-adversarial-reviewer` (`Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) with the absolute path (and from Round 2 onward, the fix history so it labels Blocking/Major findings with `Area` and `Attribution`: `fix-induced` | `original` | `unclear`, treating `unclear` as `fix-induced`).
   2. If it returned `No findings.`, report clean and stop (commit/push only if the user asked for it).
   3. **Round 2+ Cycle Check BEFORE Stage 2 Scoring**:
      Run the 4-trigger cycle check and print the short block (each Blocking/Major finding with its attribution and area, then each trigger with `yes` or `no`):
      - **Fix-induced**: two consecutive reviews each have at least one `fix-induced` blocking or major finding.
      - **Same area**: a blocking or major finding is in an area an earlier fix round already changed for a blocking or major finding.
      - **Oscillation**: a blocking or major finding conflicts with an earlier fix.
      - **No convergence**: Round 3+ still has blocking or major findings.
      - **If triggered**: **SKIP `doc-finding-scorer`** (do not score symptoms of a flawed design). Spawn `plan-root-cause-analyst` (`Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) with the document path, loop type (`doc-review loop`), full fix history, every Stage 1 review verbatim, the cycle-check result, earlier redesigns, and Antigravity transcript paths (`~/.gemini/antigravity-cli/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` + subagent IDs). Present the analyst's verbatim report via `ask_question` (`(Recommended) Approve redesign and rewrite doc`, `Score and patch findings instead`, `Accept current doc and stop`, `Stop here`) and **wait for explicit user approval** before rewriting the document.
   4. If the cycle check did not trigger, spawn `doc-finding-scorer` (`Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) with the document path and Stage 1 findings verbatim.
   5. If zero findings have `Score >= 3` (or user's threshold), stop and present the final scored output (noting any `<= 2` deferred minor findings).
   6. Otherwise, update the document to address all findings scored `>= 3` (do not edit repo code unless asked), record the changes in the fix history, and start the next round.
4. **Cap**: cap at **3 fix rounds** (counting redesigns). If `Score >= 3` findings remain after Round 3, run the cycle check first (spawning `plan-root-cause-analyst` if triggered), then ask the user via `ask_question` whether to approve a redesign, run another fix round, accept the current doc, or stop.
5. **User answers**: never treat frustration, objections, or ambiguous replies as approval to rewrite or continue; clarify first.
