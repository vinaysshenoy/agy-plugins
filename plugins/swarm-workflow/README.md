# Swarm Workflow Plugin

Swarm-native spec-driven feature delivery and parallel wave plan execution for Antigravity—designed as a parallel counterpart to [`plan-workflow`](../plan-workflow/README.md) so you can compare sequential subagent execution against native `/swarm` peer-to-peer execution while keeping the three highest-leverage independent gates: the **Over-Engineering Gate**, the **Review-Churn Redesign Circuit Breaker**, and **Cold Whole-Branch Spec-Drift Sign-Off**.

## How It Differs from `plan-workflow`

| Aspect | `plan-workflow` (Sequential) | `swarm-workflow` (Swarm-Native) |
|---|---|---|
| **Implementation execution** | One `plan-implementer` subagent per step on shared working tree (`Workspace: "inherit"`) | Parallel `/swarm` workers per dependency wave in isolated working copies (`workspace: "share"`) |
| **Plan structure** | Ordered linear steps | Ordered **Waves** with explicit non-overlapping file ownership per slice |
| **Over-engineering gate** | Checks scope creep, premature abstractions, unrequested scaffolding | Same **plus** catches fake parallelism / over-splitting and overlapping wave ownership |
| **Code reviews** | Fresh `plan-reviewer` subagent per step | Native **on-board `@verifier`** (`workspace: "inherit"`) bouncing directly with slice workers on the board (using terse handoff receipts to minimize happy-path bias), backed by a **cold off-board `swarm-cold-reviewer`** for final whole-branch sign-off & post-redesign checks |
| **Churn circuit breaker** | 4-trigger cycle check -> `plan-root-cause-analyst` -> user approval -> `Gemini Neon (High)` rework | Same 4-trigger cycle check run by Coordinator on `@verifier`'s Round 2+ findings -> cold `swarm-rca-analyst` (including cross-slice/wave boundary analysis) -> user approval -> upgrades worker to `Gemini Neon (High)`, broadcasts to `@all`, and verifies with cold `swarm-cold-reviewer` |
| **Landing work** | Commit directly in active working tree | Review worker worktree diff -> merge/cherry-pick into feature branch -> push -> `swarm kill` worker |

## Skills

- **`swarm-feature`** (Standard & `swarm-feature lite`):
  - Full lifecycle: `request feature -> draft & cold-review product spec -> branch & save (docs/specs/yyyy-mm-dd-<slug>/spec.md) -> draft wave-based plan -> over-engineering & fake-parallelism gate -> forced-choice 1–4 doc-review loop -> save plan -> /swarm parallel waves + on-board @verifier + circuit breaker -> cold whole-branch spec-drift sign-off & minor triage -> merge request`.
- **`swarm-plan`**:
  - Executes an existing plan file on a feature branch in parallel `/swarm` waves (`workspace: "share"`) with on-board peer-to-peer `@verifier` reviews, the 4-trigger redesign circuit breaker, cold whole-branch sign-off (with sibling `spec.md` drift check), and minor-findings triage.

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
1. Wave 1 defines the shared webhook config contract (`1A: config-schema`) in a `workspace: "share"` worker, gets verified on-board by `@verifier`, lands on the feature branch, and is killed.
2. Wave 2 fans out disjoint slices in parallel (`2A: dispatcher`, `2B: settings-endpoint`, `2C: cli-config`) across 3 concurrent `Gemini Helium (Medium)` `workspace: "share"` workers alongside a fresh on-board `@verifier` (and an optional `Gemini Helium (Low)` stall monitor).
3. Workers post terse handoff receipts (`branch`, `SHA`, `files`, `tests`) directly to `@verifier` on the board. Round 1 fixes bounce peer-to-peer (`@verifier <-> @worker`) without bottlenecking the Coordinator. On Round 2+, `@verifier` tags `Area`/`Attribution` and notifies `@coordinator` to run the 4-trigger cycle check—tripping the circuit breaker to cold `swarm-rca-analyst` (`Gemini Neon (High)`) if churn occurs.
4. Clean slices merge into the feature branch before their worker is `kill`ed; integration tests run between waves; then a cold off-board `swarm-cold-reviewer` (`Gemini Neon (High)`) performs the final whole-branch sign-off against both `plan.md` and `spec.md`.

## Agents & Model Tiers

| Agent | Role | Model |
|---|---|---|
| `swarm-spec-drafter` | Product-only light spec author | `Gemini Neon (High)` |
| `swarm-spec-reviewer` | Cold, lightweight product-only spec reviewer (single-pass) | `Gemini Neon (High)` |
| `swarm-plan-drafter` | Codebase-grounded wave-based plan author with disjoint file ownership | `Gemini Neon (High)` |
| `swarm-overengineering-gate` | Contrarian / YAGNI + fake-parallelism gate (`spec.md` + plan + transcript) | `Gemini Neon (High)` |
| `swarm-doc-reviewer` | Adversarial wave-plan reviewer with Round 2+ attribution | `Gemini Neon (High)` |
| `swarm-doc-scorer` | Forced-choice 1–4 likelihood × blast-radius scorer | `Gemini Neon (High)` |
| `swarm-cold-reviewer` | Cold off-board whole-branch sign-off (with spec-drift check) & post-redesign verification | `Gemini Neon (High)` |
| `swarm-rca-analyst` | Review-churn & redesign circuit-breaker analyst (cross-slice & plan) | `Gemini Neon (High)` |
| Native `/swarm` workers (`swarm add`) | Parallel slice implementers (`workspace: "share"`), on-board wave `@verifier` (`workspace: "inherit"`), & optional `monitor` | `Gemini Helium (Medium)` (slices & `@verifier`) / `Gemini Neon (High)` (redesign & whole-branch fixes) / `Gemini Helium (Low)` (monitor) |
