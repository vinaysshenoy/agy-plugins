# Antigravity Plugins

Open-source collection of plugins for [Google Antigravity (`agy`)](https://antigravity.google).

## Included Plugins

- [`plugins/plan-workflow`](plugins/plan-workflow/README.md) — Sequential subagent workflow: end-to-end spec-driven feature delivery (`build-feature`), adversarial document & product-spec review (`doc-review`, forced-choice 1–4 scoring), and step-by-step plan implementation with cycle detection, root-cause redesigns, and whole-branch review (`implement-plan`).
- [`plugins/swarm-workflow`](plugins/swarm-workflow/README.md) — Swarm-native counterpart (`swarm-feature`, `swarm-plan`) using parallel `/swarm` workers (`workspace: "share"`) and on-board peer-to-peer `@verifier` loops across disjoint dependency waves, paired with an over-engineering & fake-parallelism gate, a 4-trigger review-churn redesign circuit breaker, and cold whole-branch spec-drift sign-off. Both plugins use non-overlapping skill/agent names and can stay enabled side by side.

---

## Plugin Setup

### Option 1: Live-Synced Repo via `plugins.json` (Recommended)

Every plugin under `plugins/<name>/plugin.json` is automatically discovered on your next Antigravity session, and `git pull` updates all plugins immediately without reinstalling.

1. Clone this repository:
   ```bash
   git clone <repo-url> ~/Dev/agy-plugins
   ```
2. Register `plugins/` in `~/.gemini/config/plugins.json`:
   ```json
   {
     "entries": [
       { "path": "~/Dev/agy-plugins/plugins" }
     ]
   }
   ```
   > **Note:** `entries` scans **one level deep**, so point `path` at `plugins/` (the parent folder of each plugin). Avoid keeping a duplicate copy of the same plugin in `~/.gemini/config/plugins/`. `agy plugin list` only lists plugins installed directly into `~/.gemini/config/plugins/`, whereas `plugins.json` entries are loaded automatically by Antigravity at session start.
3. Validate the plugin manifests and agents:
   ```bash
   agy plugin validate --strict ~/Dev/agy-plugins/plugins/plan-workflow
   agy plugin validate --strict ~/Dev/agy-plugins/plugins/swarm-workflow
   ```
4. Start a new Antigravity session to load the skills and subagents.

### Option 2: Snapshot Install via CLI

To install a single plugin copy into `~/.gemini/config/plugins/` instead of syncing via `plugins.json`:

```bash
agy plugin validate --strict ./plugins/plan-workflow
agy plugin install ./plugins/plan-workflow
agy plugin list
```

Re-run `agy plugin install` after pulling updates.

---

## Pre-Push Hook & Gitleaks Setup (Recommended Before Pushing)

This repository includes a lightweight, two-layer `pre-push` hook ([`.githooks/pre-push`](.githooks/pre-push) and [`.githooks/scan_push.py`](.githooks/scan_push.py)) that scans every commit being pushed for secrets, PII, local machine paths, and internal/sensitive information before anything leaves your machine.

### 1. Prerequisites

- **Python 3** (standard library only; no `pip` packages required).
- **`gitleaks`** (strongly recommended for full vendor-token & entropy detection; if absent, the built-in Python regex scanner still runs):
  - **macOS (Homebrew):**
    ```bash
    brew install gitleaks
    ```
  - **Linux / other platforms:** install from [gitleaks releases](https://github.com/gitleaks/gitleaks/releases) or via Go (`go install github.com/gitleaks/gitleaks/v8@latest`).
  - Verify installation:
    ```bash
    gitleaks version
    ```
- **`agy` CLI** (optional; enables the lightweight Layer 2 model pass).

### 2. Enable the Git Hook

From the repository root, configure Git to use the versioned `.githooks/` directory:

```bash
git config core.hooksPath .githooks
```

Verify it is active:

```bash
git config core.hooksPath
# .githooks
```

### 3. How the Two-Layer Scan Works

1. **Layer 1 — Deterministic scan (always runs first, fails fast):**
   - Runs `gitleaks git --no-banner --redact` across the exact commit range being pushed (when `gitleaks` is on `PATH`).
   - Runs a built-in zero-dependency regex scanner over all added diff lines and commit messages for private keys, common vendor API tokens, URL credentials, hardcoded secret assignments, local home paths (`/Users/<name>`, `/home/<name>`, `C:\Users\<name>`), non-placeholder emails, SSN patterns, `.corp`/`.internal`/`.local` URLs, and RFC1918 private IPv4 addresses.
2. **Layer 2 — Super-lightweight model pass (runs only after Layer 1 passes and when added text exists):**
   - Runs `agy --model gemini-helium-low --disable-slash-commands --output-format json --json-schema ...` from an isolated temporary directory on the added diff lines and commit messages (capped at 24 KB) to catch unstructured PII, internal/proprietary references, or subtle secrets that regexes miss.
   - Fails closed on `BLOCK` or scan errors.

### 4. Testing & Overrides

```bash
# Dry-run both layers across full commit history
python3 -I -B .githooks/scan_push.py --all

# Dry-run deterministic checks only
python3 -I -B .githooks/scan_push.py --all --no-model

# Scan a specific commit range
python3 -I -B .githooks/scan_push.py --range HEAD~1..HEAD

# Override the model or timeout used for Layer 2
SECRET_SCAN_MODEL=gemini-helium-low SECRET_SCAN_TIMEOUT=45 git push

# Bypass ONLY the model pass (e.g., offline push or verified false positive)
SKIP_MODEL_SCAN=1 git push
```

To allow an intentional benign example line in deterministic regex checks, append `secret-scan: ignore` to that line.

---

## Adding a New Plugin

1. Create `plugins/<plugin-name>/plugin.json` along with its `skills/`, `agents/`, `rules/`, `hooks.json`, or `mcp_config.json`.
2. Validate it:
   ```bash
   agy plugin validate --strict ./plugins/<plugin-name>
   ```
3. Start a new Antigravity session (if using `plugins.json`, it is picked up automatically).

---

## License

MIT — see [LICENSE](LICENSE).
