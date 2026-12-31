# Plan Workflow Plugin

End-to-end spec-driven feature delivery, adversarial document/spec review, and subagent-driven plan implementation for Antigravity.

## Skills

- **`build-feature`**:
  - Full lifecycle: `request feature -> draft & review product spec -> branch & save spec (docs/specs/<slug>/spec.md) -> draft plan -> over-engineering gate (with spec + session transcript) -> adversarial doc-review loop -> save plan (docs/specs/<slug>/plan.md) -> implement & review stages -> whole-branch review (with spec-drift check) & minor triage -> merge request`.
  - Supports **Standard mode (default)** and **Lite mode** (`build-feature lite`) for small, well-scoped changes.
- **`doc-review`**:
  - **Single-pass (default)**: `doc-adversarial-reviewer` -> `doc-finding-scorer` (1–10 likelihood × blast radius).
  - **Spec review mode**: cold, lightweight, strictly product-only `spec-reviewer` (single-pass Blocking/Major/Minor, no implementation checks).
  - **Loop mode**: iteratively addresses findings scored `>= 5` and re-reviews, with a Round 2+ anti-churn cycle check that skips scoring and invokes `plan-root-cause-analyst` for a redesign proposal before rewriting.
- **`implement-plan`**:
  - Orchestrates `plan-implementer`, `plan-reviewer`, and `plan-root-cause-analyst` on a feature branch.
  - Enforces fresh reviewers per pass, fix history + reviewer attribution (`fix-induced`/`original`/`unclear`), mandatory 4-trigger cycle check, user-approved root-cause redesigns, 3-round cap, read-only `git status` guards, isolated `git push`, whole-branch review (including spec-drift check when sibling `spec.md` exists), and minor-findings triage in the final report.

## Agents & Model Tiers

| Agent | Role | Model |
|---|---|---|
| `spec-drafter` | Product-only light spec author (intent, CUJs, invariants, non-goals, acceptance criteria) | `Gemini Neon (High)` |
| `spec-reviewer` | Cold, lightweight product-only spec reviewer (single-pass) | `Gemini Neon (High)` |
| `plan-drafter` | Codebase-grounded implementation plan author & simplifier | `Gemini Neon (High)` |
| `plan-overengineering-reviewer` | Contrarian / YAGNI gate auditing draft plan against `spec.md` + session transcript | `Gemini Neon (High)` |
| `doc-adversarial-reviewer` | Read-only adversarial document reviewer | `Gemini Neon (High)` |
| `doc-finding-scorer` | 1–10 likelihood × blast-radius scorer | `Gemini Neon (High)` |
| `plan-root-cause-analyst` | Read-only churn & root-cause analysis + redesign proposal | `Gemini Neon (High)` |
| `plan-implementer` | Step implementation, normal fixes, redesign rework | `Gemini Helium (Medium)` (normal) / `Gemini Neon (High)` (redesign & whole-branch) |
| `plan-reviewer` | Strictly read-only adversarial code & spec-drift reviewer | `Gemini Helium (Medium)` (per-step) / `Gemini Neon (High)` (redesign & whole-branch) |
