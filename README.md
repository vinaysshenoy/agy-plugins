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

3. Validate plugins:

```bash
agy plugin validate --strict ~/Dev/agy-plugins/plugins/plan-workflow
agy plugin list
```

## Included Plugins

- [`plugins/plan-workflow`](plugins/plan-workflow/README.md) — End-to-end spec-driven feature workflow (`build-feature`), adversarial document & spec review (`doc-review`), and subagent-driven plan implementation (`implement-plan`).
