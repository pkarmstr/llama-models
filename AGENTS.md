# AGENTS.md

## Repository layout

- `defaults.toml` — shared `[defaults]` + `[families.*]` definitions +
  the `[models.*]` catalog (dir names only; no file names; per-model
  MTP/spec + chat-template settings from the unsloth.ai pages)
- `machines/<name>.toml` — per-machine model selection + per-file overrides
- `src/llama_models/` — python package exposing two console entry
  points (run as `uv run <name>` after `uv sync`):
  - `generate-config` — reads the toml files + scans `models/` ->
    `llama-server-config.ini`
    (`generate-config [machine] [--model KEY] [--family FAM]`)
  - `generate-download-script` — interactive picker -> `scripts/<model>.sh`
- `scripts/` — generated per-model download scripts (run where `uv` is installed; each script calls `uvx hf` (official hf CLI package) directly and sources `./.env` for `HF_TOKEN`)
- `tests/` — pytest unit tests (`uv run pytest`)
- `models/` — **contains many very large GGUF model files (multi-GB each)**

## Caution: `models/`

`models/` holds large binary model weights. **Never grep, search, or index
files under `models/`** — it will be slow, may time out, and wastes
resources. Always exclude it from searches, e.g.:

```sh
grep -rn "pattern" . --exclude-dir=models
```

Only inspect `models/` with targeted, shallow commands (e.g. `ls models/<name>`).
