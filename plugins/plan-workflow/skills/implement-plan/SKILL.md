---
name: implement-plan
description: >-
  Implement a plan file or reference document on a new git branch by
  orchestrating specialized subagents (plan-implementer, plan-reviewer, and
  plan-root-cause-analyst) with per-step reviews, cycle detection, root-cause
  redesigns, whole-branch review, and minor-findings triage. Use when asked to
  implement a plan.
---

# Implement Plan

Implement the plan or reference document specified by the user (via path or `@` mention). You are strictly the **orchestrator**: do not write or edit repository code yourself. Delegate implementation and fixes to `plan-implementer`, reviews to `plan-reviewer`, and root-cause analysis and redesign proposals to `plan-root-cause-analyst`.

## Model Tiering

- **Default (Sonnet-class)** — per-step `plan-implementer` and per-step `plan-reviewer` (initial + normal fix rounds): `Model: "Gemini Helium (Medium)"`.
- **Heavy (Opus-class)** — `plan-root-cause-analyst`, redesign `plan-implementer` & `plan-reviewer`, and whole-branch `plan-reviewer` & `plan-implementer`: `Model: "Gemini Neon (High)"`.

## Rules

- **Workspace**: always pass `Workspace: "inherit"` when invoking subagents so they operate on your active branch and working tree.
- **Fresh reviewers**: spawn a new `plan-reviewer` via `invoke_subagent` for every review pass. Never reuse a previous reviewer with `send_message`.
- **Unbiased review prompts**: pass `plan-reviewer` the absolute plan path, review scope (`uncommitted changes` or `whole branch against <base_ref>`), which step was supposed to be implemented, any approved design changes, and (from round 2 onward) the fix history. Never pass a bulleted self-summary of what the implementer claims it did (avoid checklist anchoring).
- **Fix gating**: run a fix round only when the review has **blocking** or **major** findings, and include any **minor** findings from the same review in that fix. If the review is `No findings.` or **minor-only**, do not fix; record the minor findings for the final report and move on.
- **Fix history**: in every fix-and-review loop, keep a written record of each fix round: the findings it addressed, the files and functions it changed, and what it added or changed in behavior. Record each following review's blocking and major findings with their attribution and the area they are in (component, function, plan section, or concern). Also record the conversation IDs returned by `invoke_subagent` for every subagent in the loop so they can be passed to `plan-root-cause-analyst` if needed.
- **Attribution by the reviewer**: from the second review of a loop onward, give `plan-reviewer` the fix history and have it label each blocking or major finding:
  - `fix-induced`: the defect is in, or only exists because of, code or text changed by an earlier fix round, including an original gap that became a defect only after a fix changed what depends on it.
  - `original`: the defect was already present in the first implementation and no fix round touched or relied on that code or text.
  - `unclear`.
  Use the reviewer's labels. Treat `unclear` as `fix-induced`. Do not relabel a finding as `original` from your own memory.
- **Cycle check**: after every review from the second review of a loop onward, before any fix round and before the cap question, run the cycle check and write its result in your reply as a short block: each blocking or major finding with its label and area, then each trigger below with `yes` or `no`. A redesign is triggered when any of these holds:
  - **Fix-induced**: two consecutive reviews (any two, not only the second and third) each have at least one `fix-induced` blocking or major finding.
  - **Same area**: a blocking or major finding is in an area that an earlier fix round in this loop already changed to address a blocking or major finding, even if the defect itself is new.
  - **Oscillation**: a blocking or major finding conflicts with an earlier one, so that its obvious fix would reintroduce a finding an earlier round already fixed.
  - **No convergence**: this is the third or later review of the loop and it still has blocking or major findings.
  If none holds, continue with a normal fix round. Never skip the cycle check, never skip writing its result, and never run a normal fix round when it triggered.
- **Redesign**: when the cycle check triggers, do not run the pending fix round and do not patch the findings. The root-cause analysis, the new approach, and its downstream consequences are the work of `plan-root-cause-analyst`, never of the orchestrator. Do not analyze, choose an approach, or add to, trim, or reinterpret the analyst's conclusions yourself. Instead:
  1. Gather the Antigravity session log paths: your own orchestrator transcript at `~/.gemini/antigravity-cli/brain/<your-conversation-id>/.system_generated/logs/transcript.jsonl` and the list of subagent conversation IDs from this loop (whose transcripts live at `~/.gemini/antigravity-cli/brain/<subagent-id>/.system_generated/logs/transcript.jsonl`).
  2. Run `git status --porcelain` before and after, and spawn a fresh `plan-root-cause-analyst` (`TypeName: "plan-root-cause-analyst"`, `Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) with the plan path, the loop (the plan step, or the whole-branch loop and its base ref), the full fix history, every review of the loop verbatim, the cycle-check result, every earlier redesign in this run with its root cause, approach and outcome, and the orchestrator + subagent transcript paths.
  3. Present the analyst's result to the user with `ask_question` and wait for approval. Include the findings, the cycle-check result, and the analyst's root cause, new approach, and downstream consequences verbatim as reported, with the options:
     - `(Recommended) Approve the redesign`
     - `Run a normal fix round instead`
     - `Accept current state and continue`
     - `Stop here`
     Never start a redesign without the user's explicit approval.
  4. If approved, spawn `plan-implementer` with `Model: "Gemini Neon (High)"` with the plan path, the analyst's full report (root cause, approved approach, downstream consequences, and implementation brief), the fix history, and the findings, and have it rework the implementation along the new approach. Then spawn a fresh `plan-reviewer` with `Model: "Gemini Neon (High)"` to review the result.
  5. Pass the approved design change to every later `plan-implementer` and `plan-reviewer` as context so later steps and the whole-branch review follow it rather than the original plan where they differ.
  A redesign is allowed at any point in a loop, including after the cap is used up. After a redesign, the loop continues with cycle checks as before.
- **Cap**: every fix-and-review loop is capped at **3 fix rounds**, counting redesigns. When blocking or major findings remain after the cap, first run the cycle check. Then stop and ask the user with `ask_question`, presenting the findings, the cycle-check result, and the root cause and approach of any redesign in that loop, with the options:
  - if the cycle check triggered: produce a full redesign proposal via `plan-root-cause-analyst` (Redesign steps 1–2) BEFORE asking, then offer `(Recommended) Approve the redesign`, `Run another fix round`, `Accept current state and continue`, `Stop here`;
  - otherwise: `Run another fix round`, `Propose a redesign`, `Accept current state and continue`, `Stop here` (if the user picks `Propose a redesign`, follow Redesign from step 1).
  The cap never replaces the cycle check, and the cap question never leaves out the redesign option.
- **User answers**: act only on an answer that clearly picks an option or gives a clear instruction. If the answer is an objection, complaint, frustration, or anything else that does not clearly pick an option, take no action: no fix round, no commit, no next step. Reread these rules, say in one or two sentences which rule applies and what it requires, and if it is still not clear what the user wants, ask again. Never treat frustration or "I don't care" as approval to continue.
- **Step 0 empirical gate**: if the plan includes an explicit Step 0 / external CLI, API, or sandbox verification gate (or relies on unverified external flags/schemas), run those probes first via `plan-implementer` in an isolated `/tmp/<throwaway>` directory without mutating `~/.*`, record verified facts, and delete `/tmp/<throwaway>` before writing production code.
- **Read-only check**: run `git status --porcelain` before and after every `plan-reviewer` and `plan-root-cause-analyst` run. If the working tree changed, stop and report it to the user.
- **Git & sandbox hygiene**: keep local git commands sandboxed. Run `git push` as its own isolated command (retrying outside the sandbox only if the sandbox blocks network). If no remote is configured, skip pushing and note it in the final report.

## Steps

1. **Setup**
   1. Resolve the plan to an absolute path and read it in full. Check if a sibling product spec (`spec.md`) exists alongside the plan (or was passed by `build-feature`); if so, record it as `spec_path`.
   2. Run `git status --porcelain`. If there are unrelated uncommitted changes, ask the user how to proceed before branching.
   3. If already running on a feature branch created by `build-feature`, reuse that branch and its recorded `base_ref`; otherwise record the current branch/commit as `base_ref` and create a new descriptive branch from it.
   4. Publish a checklist with `update_steps` containing each step (or cohesive group of small steps), the whole-branch review, and the final report.
2. **Per step** (mark `in_progress`, then `done` in `update_steps`):
   1. Spawn `plan-implementer` (`Model: "Gemini Helium (Medium)"`, `Workspace: "inherit"`) with the plan path, the step to implement, and relevant context / approved design changes from earlier steps.
   2. Run `git status --porcelain`, spawn a fresh `plan-reviewer` (`Model: "Gemini Helium (Medium)"`, `Workspace: "inherit"`) to review the uncommitted changes for that step, and verify `git status --porcelain` is unchanged.
   3. Fix with `plan-implementer` (`Model: "Gemini Helium (Medium)"`) and re-review per the rules above, giving each re-review the fix history for attribution and running the cycle check after it.
   4. Stage and commit the step's changes, then run `git push` in its own command.
3. **Whole-branch review and fix cycle**
   1. Mark whole-branch review `in_progress` in `update_steps`.
   2. Verify `git status --porcelain` before and after, and spawn a fresh `plan-reviewer` (`Model: "Gemini Neon (High)"`, `Workspace: "inherit"`) to review the whole branch against `<base_ref>` and the entire plan (plus any approved design changes, and `spec_path` if present so it also checks for spec drift against CUJs, invariants, and acceptance criteria).
   3. Fix with `plan-implementer` (`Model: "Gemini Neon (High)"`, `Workspace: "inherit"`), commit, push (`git push` as its own command), and re-review with a fresh `plan-reviewer` (`Model: "Gemini Neon (High)"`), following the attribution, cycle-check, redesign, and cap rules above.
   4. Mark whole-branch review `done` in `update_steps`.
4. **Final report**
   Mark all steps `done` in `update_steps` and report:
   - Branch name and `base_ref`
   - Commits made and push status
   - **Minor findings triage**: list all deferred minor findings grouped into **Worth fixing** vs **Skip / low-value**, with a 1-line rationale for each so the user can approve fixes in one turn. Never dismiss an unknown-cause failure or flaky test as harmless/ignore.
   - Any redesigns: the loop, root cause found, new approach, downstream consequences, user's decision, and outcome
   - Unresolved issues and any trade-offs the user accepted
