# Antigravity Plugins

Personal collection of Antigravity (`agy`) plugins, loaded via `~/.gemini/config/plugins.json`.

## Setup on a New Machine

1. Clone this repository to `~/Dev/agy-plugins`.
2. Add or update `~/.gemini/config/plugins.json`:

```json
{
  "entries": [
    { "path": "~/Dev/agy-plugins/plugins" }
  ]
}
```

3. Enable the pre-push secret & PII scanner hook:

```bash
git config core.hooksPath .githooks
```

4. Validate plugins:

```bash
agy plugin validate --strict ~/Dev/agy-plugins/plugins/plan-workflow
agy plugin list
```

## Pre-Push Security & PII Hook

The repository ships a lightweight two-layer `pre-push` hook in [`.githooks/pre-push`](.githooks/pre-push) and [`.githooks/scan_push.py`](.githooks/scan_push.py):

1. **Deterministic scan (always runs first):**
   - Runs `gitleaks git` over the commits being pushed (if `gitleaks` is installed).
   - Runs a built-in zero-dependency regex scan for secrets, hardcoded local home paths, personal emails, SSNs, internal hostnames, and private IPv4 addresses.
2. **Super-lightweight model pass (runs after deterministic checks pass):**
   - Calls `agy --model gemini-helium-low` with a strict JSON schema on the added diff lines (capped at 24 KB) to catch unstructured PII, internal/proprietary references, or subtle secrets regexes miss.

Useful options:
- Manual dry-run on full history: `python3 -I -B .githooks/scan_push.py --all`
- Skip only the model pass (offline/false positive): `SKIP_MODEL_SCAN=1 git push`
- Annotate an intentional benign line: append `secret-scan: ignore` on that line.

## Included Plugins

- [`plugins/plan-workflow`](plugins/plan-workflow/README.md) — End-to-end spec-driven feature workflow (`build-feature`), adversarial document & spec review (`doc-review`), and subagent-driven plan implementation (`implement-plan`).
