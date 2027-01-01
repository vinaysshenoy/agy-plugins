# Plan Workflow Plugin

End-to-end spec-driven feature delivery, adversarial document/spec review, and subagent-driven plan implementation for Antigravity.

## Skills

- **`build-feature`**:
  - Full lifecycle: `request feature -> draft & review product spec -> branch & save spec (docs/specs/yyyy-mm-dd-<slug>/spec.md) -> draft plan -> over-engineering gate (with spec + session transcript) -> adversarial doc-review loop -> save plan (docs/specs/yyyy-mm-dd-<slug>/plan.md) -> implement & review stages -> whole-branch review (with spec-drift check) & minor triage -> merge request`.
  - Supports **Standard mode (default)** and **Lite mode** (`build-feature lite`) for small, well-scoped changes.
  - In Standard mode, detects early (in Phase 0 or right after spec approval, before plan drafting) when a feature spans multiple parallelizable surfaces and asks if you want to switch to [`swarm-workflow`](../swarm-workflow/README.md) (`swarm-feature`) with a short summary of the trade-offs.
- **`doc-review`**:
  - **Single-pass (default)**: `doc-adversarial-reviewer` -> `doc-finding-scorer` (forced-choice 1–4 likelihood × blast radius; no middle score).
  - **Spec review mode**: cold, lightweight, strictly product-only `spec-reviewer` (single-pass Blocking/Major/Minor, no implementation checks).
  - **Loop mode**: iteratively addresses findings scored `>= 3` (`3`–`4` fix, `1`–`2` defer) and re-reviews, with a Round 2+ anti-churn cycle check that skips scoring and invokes `plan-root-cause-analyst` for a redesign proposal before rewriting.
- **`implement-plan`**:
  - Orchestrates `plan-implementer`, `plan-reviewer`, and `plan-root-cause-analyst` on a feature branch.
  - Enforces fresh reviewers per pass, fix history + reviewer attribution (`fix-induced`/`original`/`unclear`), mandatory 4-trigger cycle check, user-approved root-cause redesigns, 3-round cap, read-only `git status` guards, isolated `git push`, whole-branch review (including spec-drift check when sibling `spec.md` exists), and minor-findings triage in the final report.

---

## Practical Examples: Building a Feature

### Standard Mode (Multi-Step or Ambiguous Features)

Use **Standard mode** (the default) when a feature spans multiple components, has real UX/error-path trade-offs, or risks over-engineering.

**Prompt:**
```text
Use build-feature to add webhook notifications when an export job finishes or fails.
Users should be able to configure a single webhook URL per project. Keep it simple—no
retry dashboard or webhook management UI for now.
```

**What happens step by step:**

1. **Clarify & Draft Product Spec (in scratch — repo stays clean)**
   - The orchestrator asks only for genuine product ambiguities (for example, *"Should a failing webhook ever mark the export job itself as failed, or stay non-blocking?"*).
   - `spec-drafter` (`Gemini Neon (High)`) writes a light, product-only spec (Intent, Critical User Journeys, Constraints & Invariants, Explicit Non-Goals, Acceptance Criteria) with zero file paths or code details.
   - A cold `spec-reviewer` (`Gemini Neon (High)`) reads **only** the draft spec (no chat history) and catches product gaps—e.g. missing user-visible behavior when an invalid URL is saved. Blocking/Major gaps are fixed (up to 2 rounds).
   - **Approval Gate 1:** You review the spec and pick **Approve spec and create feature branch**.
   - The orchestrator creates `feat/export-webhooks` from your current branch (`base_ref`) and commits `docs/specs/2026-12-31-export-webhooks/spec.md` on the feature branch (leaving `main` untouched).

2. **Draft Plan -> Over-Engineering Gate -> Adversarial Doc-Review (in scratch)**
   - `plan-drafter` (`Gemini Neon (High)`) inspects the codebase and drafts a cohesive step-by-step plan from `spec.md`.
   - `plan-overengineering-reviewer` (`Gemini Neon (High)`) audits the draft plan against `spec.md` **and** your session transcript. Suppose the plan sneaks in a persistent retry queue table and a multi-webhook registry—the gate returns `OVER-ENGINEERED`, citing your explicit *"single webhook URL ... keep it simple"* ask, and `plan-drafter` cuts the extra machinery before `doc-review` even starts.
   - `doc-review` runs in **loop mode** (`doc-adversarial-reviewer` -> `doc-finding-scorer`, fixing findings scored `>= 3` on the 1–4 scale). If Round 2+ shows churn, scoring is skipped and `plan-root-cause-analyst` proposes a simpler redesign for your approval.
   - **Approval Gate 2:** You review the final plan + summary of cuts/fixes and pick **Save plan and start implementation** (or **Save plan only** to stop before coding).
   - The orchestrator commits `docs/specs/2026-12-31-export-webhooks/plan.md` right alongside `spec.md`.

3. **Staged Implementation & Per-Step Review**
   - `implement-plan` reuses `feat/export-webhooks` and `base_ref`.
   - For each step: `plan-implementer` (`Gemini Helium (Medium)`) writes code & tests -> fresh `plan-reviewer` (`Gemini Helium (Medium)`) reviews uncommitted changes -> fixes any Blocking/Major findings (running the 4-trigger cycle check on Round 2+, escalating to `plan-root-cause-analyst` on `Gemini Neon (High)` if churn triggers) -> orchestrator commits and pushes.

4. **Whole-Branch Review (with Spec-Drift Check) & Minor Triage**
   - A fresh `plan-reviewer` (`Gemini Neon (High)`) audits `git diff <base_ref>...HEAD` against **both** `plan.md` and `spec.md`, confirming no CUJ, invariant, or acceptance criterion drifted during implementation.
   - The final report groups deferred minor findings into **Worth fixing** vs **Skip / low-value** so you can approve fixes in one reply.

5. **Merge Request / PR**
   - You confirm **Raise merge request / PR** (or **Fix worth-fixing minor findings first, then raise MR**).
   - The orchestrator creates the MR/PR (`glab` or `gh`) with links to `docs/specs/2026-12-31-export-webhooks/spec.md` and `docs/specs/2026-12-31-export-webhooks/plan.md`, commit summary, and verification results.

---

### Lite Mode (Small, Well-Scoped Changes)

Use **Lite mode** when the feature is small and clear, and you still want spec-first guardrails, over-engineering checks, and clean staged reviews without multi-round spec/doc ceremony.

**Prompt:**
```text
Use build-feature lite to add a --json flag to the `status` subcommand so scripts can
parse active jobs cleanly without breaking existing human-readable output.
```

**What happens step by step:**

1. **Short Spec + Single Cold Review -> Branch & Save**
   - Skips unnecessary clarification if the request is already unambiguous.
   - `spec-drafter` writes a compact product spec (CUJs for `--json` vs default output, invariant that exit codes and default text output stay unchanged, explicit non-goal of changing other subcommands).
   - `spec-reviewer` runs **1 pass** (max 1 fix round) -> you approve -> branches `feat/status-json-output` and commits `docs/specs/2026-12-31-status-json-output/spec.md`.

2. **Compact Plan + Single Over-Engineering & Doc-Review Pass -> Save**
   - `plan-drafter` writes a tight 2–3 step plan.
   - `plan-overengineering-reviewer` runs **1 pass** (ensuring the plan doesn't build a generic global output-formatter framework for one flag).
   - `doc-review` runs **1 review + fix pass** -> you approve -> commits `docs/specs/2026-12-31-status-json-output/plan.md`.

3. **Implement, Whole-Branch Spec-Drift Review & MR**
   - Runs the same `implement-plan` staged loop (`Gemini Helium (Medium)` per step, `Gemini Neon (High)` for whole-branch + spec-drift check), minor triage, and MR/PR creation.

---

### Standard vs. Lite Mode at a Glance

| Aspect | Standard Mode (default) | Lite Mode (`build-feature lite`) |
|---|---|---|
| **Best for** | Multi-component features, tricky UX/invariants, higher risk of scope creep | Small, well-scoped features or CLI/UI additions |
| **Spec review rounds** | Up to 2 fix rounds | Single pass (max 1 fix round) |
| **Over-engineering gate** | Up to 2 simplification rounds | Single pass (max 1 simplification round) |
| **Plan `doc-review`** | Full iterative loop (`fix >= 3`, up to 3 rounds + anti-churn RCA) | Single review + fix pass |
| **Saved artifacts** | `docs/specs/yyyy-mm-dd-<slug>/spec.md` & `plan.md` on feature branch | Same |
| **Implementation & reviews** | Staged `implement-plan` + whole-branch spec-drift check + MR | Same |

---

### Standalone Skill Prompts

You can also invoke `doc-review` or `implement-plan` directly outside `build-feature`:

```text
# Single-pass adversarial plan review (with 1-4 forced-choice scores)
Use doc-review on docs/specs/2026-12-31-export-webhooks/plan.md

# Lightweight product-only spec review (no implementation checks)
Use doc-review in spec mode on docs/specs/2026-12-31-export-webhooks/spec.md

# Iterative plan review loop (fix findings scored >= 3 until clean, with anti-churn RCA)
Run doc-review in loop mode on docs/specs/2026-12-31-export-webhooks/plan.md

# Implement an already-approved plan on a new branch
Use implement-plan on docs/specs/2026-12-31-export-webhooks/plan.md
```

---

## Agents & Model Tiers

| Agent | Role | Model |
|---|---|---|
| `spec-drafter` | Product-only light spec author (intent, CUJs, invariants, non-goals, acceptance criteria) | `Gemini Neon (High)` |
| `spec-reviewer` | Cold, lightweight product-only spec reviewer (single-pass) | `Gemini Neon (High)` |
| `plan-drafter` | Codebase-grounded implementation plan author & simplifier | `Gemini Neon (High)` |
| `plan-overengineering-reviewer` | Contrarian / YAGNI gate auditing draft plan against `spec.md` + session transcript | `Gemini Neon (High)` |
| `doc-adversarial-reviewer` | Read-only adversarial document reviewer | `Gemini Neon (High)` |
| `doc-finding-scorer` | Forced-choice 1–4 likelihood × blast-radius scorer | `Gemini Neon (High)` |
| `plan-root-cause-analyst` | Read-only churn & root-cause analysis + redesign proposal | `Gemini Neon (High)` |
| `plan-implementer` | Step implementation, normal fixes, redesign rework | `Gemini Helium (Medium)` (normal) / `Gemini Neon (High)` (redesign & whole-branch) |
| `plan-reviewer` | Strictly read-only adversarial code & spec-drift reviewer | `Gemini Helium (Medium)` (per-step) / `Gemini Neon (High)` (redesign & whole-branch) |
