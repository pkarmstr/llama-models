# llama-models

Model download scripts and llama.cpp server config, driven by a single
source of truth:

- `models.toml` — model definitions
- `generate-config.py` — `models.toml` + `models/` scan → `llama-server-config.ini`
- `generate_download_script.py` — interactive file picker → `scripts/<model>.sh`

See `AGENTS.md` for layout and warnings (do not search `models/`).

## TODO

- [x] AGENTS.md
- [ ] make the hf script output json
- [ ] make sure the perms are correct for the hf volume mount (add `:z` to the end?)
- [ ] sync the changes to the directory structure and podman quadlet back with ignition repo
- [ ] add a per-machine generate command (e.g. one for nevua-ketana, one for hava-amina)
- [ ] actually read the code and make sure I understand how to run commands
- [ ] add model size in GB to the name in the llama-config
- [ ] create an actual uv project, add tests
