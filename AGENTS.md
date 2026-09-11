# AGENTS.md

## Repository layout

- `models.toml` — single source of truth for model downloads and server config
- `generate-config.py` — reads `models.toml` + scans `models/` -> `llama-server-config.ini`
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
