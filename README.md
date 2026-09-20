# llama-models

Model download scripts and llama.cpp server config, driven by toml
config files:

- `defaults.toml` — shared `[defaults]` + `[families.*]` definitions
  + the `[models.*]` catalog (dir names only, no file names — the
  generator scans the dirs)
- `machines/<name>.toml` — per-machine model selection + per-file
  overrides
- `src/llama_models/generate_config.py` — toml files + `models/` scan →
  `llama-server-config.ini` (entry point: `generate-config`)
- `src/llama_models/generate_download_script.py` — interactive file
  picker → `scripts/<model>.sh` (entry point: `generate-download-script`)

See `AGENTS.md` for layout and warnings (do not search `models/`).

## Config conventions

- **Boolean values in the toml files use `"true"` / `"false"`** (as
  strings, like every other ini value). llama.cpp also accepts
  `"on"`/`"off"`/`"1"`/`"0"`/`"enabled"`/`"disabled"` (case-sensitive),
  but this repo standardizes on `true`/`false` for consistency.

## Usage

This is a uv project; the tools live in `src/llama_models` and are
exposed as console entry points. Set up the environment once, then run
the tools through `uv run`:

```sh
uv sync                            # create .venv from uv.lock

uv run generate-config                    # all models, no machine overrides
uv run generate-config nevua-ketana       # all models + machine overrides
uv run generate-config nevua-ketana \
    --model gemma-4-31B-it-GGUF           # only that model dir
uv run generate-config nevua-ketana \
    --family gemma                        # only that family
uv run generate-config --help             # options: --model, --family,
                                          # --defaults, --machines-dir,
                                          # --root, --out

uv run generate-download-script           # interactive; writes scripts/<model>.sh
```

After `uv sync` you can also invoke the entry points directly from
`.venv/bin/` (or activate the venv).

## Download scripts & HF_TOKEN

The generated `scripts/*.sh` read `HF_TOKEN` from `./.env` (gitignored;
copy `.env.example` → `.env` and fill in your token) before calling the
`hf` CLI. Public repos work without a token; gated repos do not.

## Testing

Unit tests live in `tests/` (plain pytest; no network or real model
files needed at test time — `uv sync` provides pytest (dev group) and
huggingface-hub (project dependency)): run:

```sh
uv run pytest            # all tests
uv run pytest -q         # quiet
uv run pytest tests/test_generate_config.py   # one file
uv run pytest -k group_shards                 # by name pattern
```

`--model` wins over `--family`. A machine file may set a top-level
`include = ["<dir key>", ...]` to restrict which models it serves; its
`[defaults]`, `[models."<dir key>"]` and `[[models."<dir key>".overrides]]`
sections override the shared defaults and catalog (see
`machines/nevua-ketana.toml`).

Per-model MTP / speculative-decoding settings (spec-type,
spec-draft-n-max, model-draft) and chat-template info live in the
`[models.*]` catalog in `defaults.toml`, sourced from the unsloth.ai
model pages. A relative `model-draft` path is resolved against the
model dir; the generator warns if the draft file isn't on disk yet.

The generated `scripts/*.sh` are meant to be run where `uv` is installed
(e.g. inside this project's dev container; they call `uvx hf` (the
official `hf` CLI package) directly — no container wrapping). The file
lists live in the generated scripts, not in the toml files.

## TODO

- [x] AGENTS.md
- [x] make the hf script output json (using `--json`)
- [x] make sure the perms are correct for the hf volume mount (add `:z` to the end?)
  — resolved: added `:z` to the download-script volume mount so it
  matches the llama-server quadlet (both mount the shared `models/`
  tree with the same shared label). Currently inert — SELinux is
  disabled on the host (verified with `getenforce`) — but correct if it
  is ever enabled.
- [ ] sync the changes to the directory structure and podman quadlet back with ignition repo
- [x] add a per-machine generate command (e.g. one for nevua-ketana, one for hava-amina)
- [ ] add a machine toml for hava-amina
- [ ] actually read the code and make sure I understand how to run commands
- [x] add model size in GB to the name in the llama-config
- [x] create an actual uv project
- [x] add tests
- [x] use uvx instead of uv in the podman container? https://huggingface.co/docs/huggingface_hub/en/guides/cli
