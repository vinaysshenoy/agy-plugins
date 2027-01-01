# Swarm Workflow Plugin

Swarm-native spec-driven feature delivery and parallel wave plan execution for Antigravity—designed as a parallel counterpart to [`plan-workflow`](../plan-workflow/README.md) so you can compare sequential subagent execution against native `/swarm` execution while keeping the **Over-Engineering Gate**, **Off-Board Cold Reviews**, and **Review-Churn Redesign Circuit Breaker**.

## How It Differs from `plan-workflow`

| Aspect | `plan-workflow` (Sequential) | `swarm-workflow` (Swarm-Native) |
|---|---|---|
| **Implementation execution** | One `plan-implementer` subagent per step on shared working tree (`Workspace: "inherit"`) | Parallel `/swarm` workers per dependency wave in isolated working copies (`workspace: "share"`) |
| **Plan structure** | Ordered linear steps | Ordered **Waves** with explicit non-overlapping file ownership per slice |
| **Over-engineering gate** | Checks scope creep, premature abstractions, unrequested scaffolding | Same **plus** catches fake parallelism / over-splitting and overlapping wave ownership |
| **Code reviews** | Fresh `plan-reviewer` subagent per step | Fresh **off-board** `swarm-cold-reviewer` via `invoke_subagent` (kept off the public swarm board to prevent happy-path/chatter bias) |
| **Churn circuit breaker** | 4-trigger cycle check -> `plan-root-cause-analyst` -> user approval -> `Gemini Neon (High)` rework | Same 4-trigger circuit breaker -> `swarm-rca-analyst` (including cross-slice/wave boundary analysis) -> user approval -> upgrades worker to `Gemini Neon (High)` & broadcasts design change to board |
| **Landing work** | Commit directly in active working tree | Review worker worktree diff -> merge/cherry-pick into feature branch -> push -> `swarm kill` worker |

## Skills

- **`swarm-feature`** (Standard & `swarm-feature lite`):
  - Full lifecycle: `request feature -> draft & cold-review product spec -> branch & save (docs/specs/yyyy-mm-dd-<slug>/spec.md) -> draft wave-based plan -> over-engineering & fake-parallelism gate -> forced-choice 1–4 doc-review loop -> save plan -> /swarm parallel waves + off-board cold reviews + circuit breaker -> whole-branch spec-drift review & minor triage -> merge request`.
- **`swarm-plan`**:
  - Executes an existing plan file on a feature branch in parallel `/swarm` waves (`workspace: "share"`), with off-board cold reviews, the 4-trigger redesign circuit breaker, whole-branch review (with sibling `spec.md` drift check), and minor-findings triage.

## Practical Example

```text
# End-to-end swarm-native feature build (Standard mode)
Use swarm-feature to add webhook notifications when an export job finishes or fails.
Users configure a single webhook URL per project. Keep it simple—no retry dashboard
or webhook management UI.

# Fast-path for smaller features (Lite mode)
Use swarm-feature lite to add a --json flag to the status subcommand.

# Execute an already-approved wave plan using /swarm
Use swarm-plan on docs/specs/2026-12-31-export-webhooks/plan.md
```

**What happens in Phase 3 (the swarm part):**
1. Wave 1 defines the shared webhook config contract (`1A: config-schema`) in a single `workspace: "share"` worker, gets cold-reviewed off-board, lands on the feature branch, and is killed.
2. Wave 2 fans out disjoint slices in parallel (`2A: dispatcher`, `2B: settings-endpoint`, `2C: cli-config`) across 3 concurrent `Gemini Helium (Medium)` `workspace: "share"` workers (with an optional `Gemini Helium (Low)` stall monitor).
3. As each worker finishes, the coordinator runs a fresh off-board `swarm-cold-reviewer` (which never sees the public swarm board). If any slice trips the 4-trigger cycle check, patching stops immediately and `swarm-rca-analyst` (`Gemini Neon (High)`) diagnoses the root cause and proposes a simpler redesign for your approval.
4. Clean slices merge into the feature branch before their worker is `kill`ed; integration tests run between waves; then whole-branch `swarm-cold-reviewer` (`Gemini Neon (High)`) audits the full diff against both `plan.md` and `spec.md`.

## Agents & Model Tiers

| Agent | Role | Model |
|---|---|---|
| `swarm-spec-drafter` | Product-only light spec author | `Gemini Neon (High)` |
| `swarm-spec-reviewer` | Cold, lightweight product-only spec reviewer (single-pass) | `Gemini Neon (High)` |
| `swarm-plan-drafter` | Codebase-grounded wave-based plan author with disjoint file ownership | `Gemini Neon (High)` |
| `swarm-overengineering-gate` | Contrarian / YAGNI + fake-parallelism gate (`spec.md` + plan + transcript) | `Gemini Neon (High)` |
| `swarm-doc-reviewer` | Adversarial wave-plan reviewer with Round 2+ attribution | `Gemini Neon (High)` |
| `swarm-doc-scorer` | Forced-choice 1–4 likelihood × blast-radius scorer | `Gemini Neon (High)` |
| `swarm-cold-reviewer` | Off-board zero-bias code & spec-drift reviewer | `Gemini Helium (Medium)` (per-slice) / `Gemini Neon (High)` (redesign & whole-branch) |
| `swarm-rca-analyst` | Review-churn & redesign circuit-breaker analyst (cross-slice & plan) | `Gemini Neon (High)` |
| Native `/swarm` workers (`swarm add`) | Parallel slice implementers (`workspace: "share"`) & optional `monitor` | `Gemini Helium (Medium)` (normal) / `Gemini Neon (High)` (redesign & whole-branch) / `Gemini Helium (Low)` (monitor) |
