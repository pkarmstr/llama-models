# AGENTS.md

## Repository layout

- `defaults.toml` — shared `[defaults]` + `[families.*]` definitions +
  the `[models.*]` catalog (dir names only; no file names; per-model
  MTP/spec + chat-template settings from the unsloth.ai pages)
- `machines/<name>.toml` — per-machine model selection + per-file overrides
- `generate_config.py` — reads the toml files + scans `models/` -> `llama-server-config.ini`
  (`generate_config.py [machine] [--model KEY] [--family FAM]`)
- `generate_download_script.py` — interactive picker -> `scripts/<model>.sh`
- `scripts/` — generated per-model download scripts (run on the host, not in the container)
- `models/` — **contains many very large GGUF model files (multi-GB each)**

## Caution: `models/`

`models/` holds large binary model weights. **Never grep, search, or index
files under `models/`** — it will be slow, may time out, and wastes
resources. Always exclude it from searches, e.g.:

```sh
grep -rn "pattern" . --exclude-dir=models
```

Only inspect `models/` with targeted, shallow commands (e.g. `ls models/<name>`).
