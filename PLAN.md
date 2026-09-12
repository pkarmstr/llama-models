# Implementation plan — hardening + test + doc fixes for llama-models

Audience: an implementation agent. Work task-by-task in order; after each task
run `uv run pytest -q` (must stay green) and, for tasks touching
`generate_config`, also run `uv run generate-config nevua-ketana --out
/tmp/cfg-test.ini` and eyeball-diff against `llama-server-config.ini`.

Repo rules (from AGENTS.md): NEVER grep/search/index `models/`. All commands
here respect that.

---

## Task 1 — `generate_config.py`: skip incomplete shard groups

**Problem:** `group_shards()` (line 101) computes `"complete"` and warns on
missing shards (line 135), but `generate()` (line 218) never reads
`g["complete"]`, so incomplete groups still get an ini section whose first
shard references absent companion files — the server section can never load.

**Change:** in `generate()`, inside the `for g in groups:` loop (line 247),
immediately after the `settings = resolve_settings(...)` line, add:

```python
if not g["complete"]:
    continue
```

The warning already exists in `group_shards`, so no new message needed.
Do NOT add a `--force` flag; out of scope.

**Acceptance:** a model dir with `m-00001-of-00003.gguf` +
`m-00003-of-00003.gguf` (missing shard 2) produces NO section for that group,
and the stderr warning "incomplete shard group" is still emitted.

---

## Task 2 — `generate_config.py`: bound the orphan-dir scan

**Problem:** `warn_orphan_dirs()` (line 198) walks `ROOT.iterdir()` and for
every non-excluded top-level dir calls `any(iter_gguf(d))` (line 214), which is
a full recursive `rglob("*.gguf")`. The exclusion tuple (lines 209–210)
hardcodes `(".git", "models", "machines", "scripts", "__pycache__")`, so
`.venv`, `.pytest_cache`, and any future top-level dir get a deep recursive
walk.

**Change:** replace the top-level branch (lines 208–214) with a bounded scan.
The only layouts this must catch are `ROOT/<key>/<file>.gguf` (legacy
top-level, depth 1) — `models/` is handled by the first branch. Use:

```python
    for d in sorted(ROOT.iterdir()):
        if not d.is_dir() or d.name.startswith("."):
            continue
        if d.name in ("machines", "scripts", "__pycache__") or d.name in models:
            continue
        try:
            has_gguf = any(p.suffix == ".gguf" for p in d.iterdir())
        except OSError:
            continue
        if has_gguf:
            warn(f"dir on disk not in defaults.toml: {d.name}")
```

Notes:
- `d.name.startswith(".")` replaces the `.git` special case and also skips
  `.venv`/`.pytest_cache`.
- Drop the recursive `iter_gguf` here; keep `iter_gguf` itself unchanged
  (it's used by `group_shards`/`find_mmproj` where recursion is wanted).
- `models` no longer needs to be in the exclusion tuple because the first
  branch covers it — but keep it in the tuple to be safe if the first
  branch's `is_dir()` check ever changes. (Implementation choice: either way
  is acceptable; the behavior must be identical for the current layout.)

**Acceptance:** `uv run generate-config nevua-ketana --out /tmp/cfg-test.ini`
completes fast with the same warnings as before for the current layout
(no spurious warnings; all model dirs are in `models/` and in
`defaults.toml`, so stderr should be empty).

---

## Task 3 — `generate_config.py`: robust stat + friendly `--out` error

**3a. stat crash.** In `generate()`, `size_gb = math.ceil(sum((dirpath /
s).stat().st_size for s in g["shards"]) / 1e9)` (lines 256–257) raises a bare
`FileNotFoundError` if a shard disappears between the scan and the stat.
Wrap it:

```python
try:
    size_bytes = sum((dirpath / s).stat().st_size for s in g["shards"])
except OSError as e:
    warn(f"{key}: cannot stat shard for {g['relpath']}: {e}; skipping group")
    continue
size_gb = math.ceil(size_bytes / 1e9)
```

**3b. `--out` parent missing.** `main()` does `tmp = out.with_name(out.name +
".tmp")` / `tmp.write_text(text)` (lines 328–329) and crashes with
`FileNotFoundError` if the output dir doesn't exist. Before writing, add:

```python
out.parent.mkdir(parents=True, exist_ok=True)
```

**Acceptance:** new tests in Task 5 cover both; manual run unchanged.

---

## Task 4 — `generate_download_script.py`: key validation + script safety

**4a. Validate the local key.** In `main()` after
`key = prompt("Local directory key (dir under models/): ", default=default_key)`
(line 175), reject anything that isn't a plain filename component. A key with
spaces/quotes/`/` produces a broken mount line
(`-v "$PWD/models/{key}:/data"`, line 48) and/or a path-traversing script
path (`SCRIPTS / f"{key}.sh"`, line 63). Add a module-level constant:

```python
KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
```

and loop:

```python
while not KEY_RE.match(key):
    print("  Invalid key: use letters, digits, '.', '_' or '-', "
          "starting with a letter or digit.")
    key = prompt("Local directory key (dir under models/): ", default=default_key)
```

(Requires `import re`.) Note: `defaults.toml` catalog keys already all match
this pattern (verified: e.g. `Qwen3.6-35B-A3B-MTP-GGUF`,
`froggeric__Qwen-Fixed-Chat-Templates` — the double underscore is allowed by
the pattern).

**4b. `mkdir -p` in generated scripts.** In `script_text()` (line 36), insert
after the `set -a; . ./.env ...` line:

```sh
mkdir -p "$PWD/models/<key>"
```

Rationale: without it, `podman run -v` auto-creates a missing host mount dir
on the container runtime's behalf (root-owned for rootful podman), so a
multi-GB download lands in a tree the user doesn't own. The trailing
"Reminder: ... mkdir -p" print in `main()` (lines 189–191) then becomes
redundant; update it to say the script handles directory creation.

**4c. Empty HF_TOKEN guard.** In `script_text()`, after the env-sourcing
line, add:

```sh
[ -n "${HF_TOKEN:-}" ] || echo "warning: HF_TOKEN not set (copy .env.example to .env?)" >&2
```

Do not abort: some repos are public.

**Acceptance:** running `generate-download-script` with key `../evil`
re-prompts instead of writing `scripts/../evil.sh`; generated scripts now
contain `mkdir -p` and the token guard; `sh -n scripts/<new>.sh` passes.

---

## Task 5 — tests

Fix one broken existing test first, then add the missing coverage.
All new tests go in the existing two files; keep the existing style
(no fixtures file, `tmp_path` + `monkeypatch`, no network).

**5.0. Fix the no-op assert in `tests/test_generate_config.py`
`test_generate_full_roundtrip`.** Lines 218–219 currently read:

```python
    assert "model = /llama-cpp/models/org__my-model-GGUF/"
    "my-model-Q4_K_M-00001-of-00002.gguf" in text
```

Line 219 is a bare string expression (no `assert`) — the concatenated
`model = ...` line is never actually checked. Replace both lines with:

```python
    assert ("model = /llama-cpp/models/org__my-model-GGUF/"
            "my-model-Q4_K_M-00001-of-00002.gguf") in text
```

**5.1. `find_model_dir` (currently untested; the migration fallback is
documented in the module docstring but has zero tests).** Monkeypatch
`gc.ROOT`. Cases:
- `models/<key>` exists, top-level `<key>` also exists → returns `models/<key>` (models/ wins).
- only top-level `<key>` exists → returns it.
- neither exists → `None`.

**5.2. `group_shards` with nested subdirectories** (all real layouts with
quant subdirs, e.g. `BF16/`, are untested). In a tmp dir create
`BF16/x-00001-of-00002.gguf`, `BF16/x-00002-of-00002.gguf`, and a top-level
`y.gguf`. Assert the `BF16/` shards are grouped under
`relpath == "BF16/x-00001-of-00002.gguf"` with both shard relpaths listed,
and `y.gguf` is a separate group. (Verified: the gkey logic
`rel[:-len(base)] + base + ".gguf"` preserves the dir prefix.)

**5.3. `generate()` behaviors:**
- incomplete shard group is skipped (covers Task 1): dir with
  `m-00001-of-00003.gguf` + `m-00003-of-00003.gguf` → no `[` section in the
  output, warning in stderr.
- `model-draft` relative path: with the draft file present, the ini line is
  `model-draft = <root>/<key>/<draft>` and no warning; with it absent, the
  "model-draft file not found on disk" warning appears exactly once even with
  two groups in the dir (covers the `draft_warned` flag, line 245).
- model dir without `mmproj*` → no `mmproj =` line (existing roundtrip test
  only covers the present case).

**5.4. `resolve_settings` override break semantics** (currently only a
single-override case exists). Catalog overrides
`[{"match": "*Q4*", "threads": "1"}]`, machine overrides
`[{"match": "*Q4*", "threads": "2"}, {"match": "*Q8*", "threads": "3"}]`,
group `m-Q4_K_M.gguf` → `threads == "1"` (first match across the concatenated
list wins; machine's Q4 override is ignored). Same inputs with group
`m-Q8_0.gguf` → `threads == "3"`. This PINS the documented-but-surprising
semantics so a future "make machine overrides win" change fails tests loudly.

**5.5. `quant_of` negatives.** Cases: a name with a quant-like substring that
is not a tag (e.g. `model-Qwen3-8B.gguf` → fallback, no `Q3`-style false
match — assert it does NOT return `3` or `Q3`; expected is the sanitized
fallback `model-Qwen3-8B`); `BF16` appearing after another tag
(`model-Q8_0-BF16.gguf` → `Q8_0`, first match wins with `re.search`).

**5.6. CLI `main()` tests** (currently zero CLI coverage). Use
`monkeypatch.setattr(gc.sys, "argv", [...])` and point `--defaults` /
`--machines-dir` / `--out` at `tmp_path` so the real repo files are never
touched. Cases:
- missing defaults file → `SystemExit`, message contains "defaults file not found".
- unknown machine name → `SystemExit`, message lists available machines.
- `--model` for a key listed in machine `include` vs not listed: `--model`
  wins regardless of `include` (returns just that model) — assert the ini
  contains only that model's section.
- `--out` to a nested nonexistent path (`tmp_path/"a"/"b"/"c.ini"`) → file
  created (covers Task 3b).
- valid run with `--family` → only matching sections.

**5.7. `parse_selection` error paths.** `gds.parse_selection("5-", 10)`,
`gds.parse_selection("-3", 10)`, `gds.parse_selection("x-2", 10)` each raise
`ValueError` (the caller in `interactive_pick` catches it and prints
"Unknown command").

**5.8. `script_text` / `write_script` safety** (covers Tasks 4a/4b/4c):
- `script_text("k", "org__k", [])` output contains
  `mkdir -p "$PWD/models/k"` and the `HF_TOKEN` guard line; `sh -n` on the
  written file passes (use `subprocess.run(["sh", "-n", path], check=True)` —
  no network needed).
- `gds.KEY_RE`: `gds.KEY_RE.match("../evil") is None`,
  `gds.KEY_RE.match("a b") is None`,
  `gds.KEY_RE.match("Qwen3.6-35B-A3B-MTP-GGUF")` truthy.

**5.9. `interactive_pick` with a stub api** (currently untestable in a CI
sense). `interactive_pick(repo_id, api)` already takes the api as a
parameter; the file listing comes from
`api.list_repo_files(repo_id, repo_type="model")` and sizes from
`api.repo_info(...)`. Build a tiny stub:

```python
class StubApi:
    def list_repo_files(self, repo_id, repo_type=None):
        return ["a.gguf", "b.gguf", "mmproj-BF16.gguf", "README.md"]
    def repo_info(self, repo_id, repo_type=None, files_metadata=False):
        return types.SimpleNamespace(siblings=[])
```

Drive the prompt loop with a scripted stdin:
`monkeypatch.setattr("builtins.input", lambda *a: next(answers))` with
`answers = iter(["g", "s"])` → returns `["a.gguf", "b.gguf"]`;
`["mm", "s"]` → `["mmproj-BF16.gguf"]`; `["a", "n", "s"]` → `[]`;
`["q"]` → `SystemExit`.

**5.10. `warn_orphan_dirs`.** Monkeypatch `gc.ROOT`; create a top-level
`rogue/` dir containing one empty `.gguf` file (covered by `defaults.toml`)
plus one that isn't → warning names only the unknown one; a dot-dir
`.scratch/` containing a `.gguf` produces no warning (covers Task 2).

---

## Task 6 — documentation

**6.1. README.md line 81** — the TODO
`- [ ] add model size in GB to the name in the llama-config` is stale:
`generate()` already emits `{short}-{quant}-{size_gb}GB` section names
(`generate_config.py` line 258; visible in the generated
`llama-server-config.ini` at the repo root — note that file is gitignored
and is currently stale: it predates the `gemma-4-31B-it-UD-Q6_K_XL` download,
so it has 63 sections vs 64 for a fresh run). Mark it `[x]`.

**6.2. README.md line 45** — "plain pytest, stdlib + pytest only" is wrong:
`tests/test_generate_download_script.py` imports
`generate_download_script`, which imports `huggingface_hub` at module top.
Reword to: "plain pytest; no network or real model files needed at test
time — `uv sync` provides pytest (dev group) and huggingface-hub (project
dependency, see Task 7)".

**6.3. README.md — document `.env`.** Neither README nor AGENTS.md mentions
`.env`/`HF_TOKEN` (verified: `grep -n ".env\|HF_TOKEN" README.md AGENTS.md`
→ no matches), yet `scripts/*.sh` source `./.env` and pass `HF_TOKEN` into
podman, and `.env.example` exists. Add a short section after the usage
block:

```md
## Download scripts & HF_TOKEN

The generated `scripts/*.sh` read `HF_TOKEN` from `./.env` (gitignored;
copy `.env.example` → `.env` and fill in your token) before starting the
podman container. Public repos work without a token; gated repos do not.
```

**6.4. AGENTS.md — clarify the scripts/ line.** Current: "generated
per-model download scripts (run on the host, not in the container)" —
"not in the container" reads as "not in this project's container". Rewrite:
"(run on the host; each script wraps `podman run` + `uv run --with
huggingface_hub` and sources `./.env` for `HF_TOKEN`)".

**6.5. Migration-window notes.** `find_model_dir`'s top-level fallback and
the docstring/comments about "the migration window"
(`generate_config.py` lines 47–49, 66–72; `defaults.toml` catalog comment
"or at the repo top level during the migration window") describe a state
that no longer matches disk (verified: every catalog dir currently lives
under `models/`). Do NOT remove the fallback code — reword the comments to
"legacy top-level layout fallback (pre-migration)" so readers don't expect
top-level model dirs.

---

## Task 7 — `pyproject.toml`: make `huggingface-hub` a project dependency

Currently it sits in the *dev* dependency group
(`[dependency-groups] dev = ["huggingface-hub", "pytest"]`) while
`[project] dependencies = []`, yet `generate_download_script` imports it at
module top (line 24) — so any venv synced without the dev group
(`uv sync --no-group dev`) or any install of the package itself crashes on
import. It is a genuine runtime requirement of one of the two entry points;
declare it as one.

**Change 1 — `pyproject.toml`:**

```toml
[project]
dependencies = ["huggingface-hub"]

[dependency-groups]
dev = ["pytest"]
```

**Change 2 — relock + resync.** `uv.lock` records the dependency groups,
so this is a lockfile change: run `uv lock` then `uv sync`, and keep the
updated `uv.lock` (it's an intended change for the final `git status`
check).

**Change 3 — module docstring.** The last line of
`generate_download_script.py`'s docstring claims
"Stdlib only, except huggingface_hub, which is imported lazily
(pip install huggingface_hub)" — wrong twice (the import is at module top,
and it's a uv project dep, not a pip install). Reword to: "Stdlib only,
except `huggingface_hub` (a project dependency, installed by `uv sync`),
which is imported at module top."

**Acceptance:**
- `uv sync --no-group dev` succeeds and
  `uv run --no-group dev python -c "import llama_models.generate_download_script"`
  imports cleanly (proves huggingface-hub no longer needs the dev group).
- Then run plain `uv sync` to restore pytest, and `uv run pytest -q` is
  green.
- `uv run generate-config nevua-ketana --out /tmp/cfg-test.ini` still works
  (generate_config is stdlib-only; this is a regression check that the
  dep move broke nothing).

---

## Out of scope (noted, intentionally not done)

- Changing override precedence (machine should win over catalog) — Task 5.4
  pins current behavior instead; a precedence change is a follow-up decision.
- `chat-template-file` values in `defaults.toml` are hardcoded to
  `/llama-cpp/models/...` and thus break if `--root` changes. That's a data
  problem with no clean fix today (toml values can't interpolate); leave as
  is, maybe add a one-line comment in `defaults.toml` noting the coupling.
- Friendly ImportError handling for `huggingface_hub` — Task 7 makes it a
  project dependency, so it's present in every sync; no error-message
  polish needed.
- Leaving the unguarded `import readline` alone: the project is POSIX-only
  and will never run on Windows.
- `interactive_pick` refactor for DI — Task 5.9 shows a stub-based test
  works without refactoring.

## Final verification checklist

1. `uv run pytest -q` — all tests pass (baseline was 38; expect ~55+ after
   Task 5).
2. Golden-file check: BEFORE any code change, generate baselines with the
   current code (`uv run generate-config --out /tmp/base-all.ini` and
   `uv run generate-config nevua-ketana --out /tmp/base-nevua.ini`); after
   the changes, regenerate to `/tmp/after-*.ini` and `diff` — output must
   be byte-identical (Tasks 1–3 change behavior only for the untested
   edge cases: incomplete shard groups, vanished files, bad `--out` paths;
   neither occurs in the current tree). Do NOT compare against the
   on-disk `llama-server-config.ini` — it is stale.
3. `uv run generate-config --out /tmp/cfg-all.ini` (no machine) — exit 0.
4. If a new download script was generated during testing, `sh -n` it; do not
   leave stray files in `scripts/` (generated scripts are real artifacts).
5. `git status` — only the intended files changed; nothing under `models/`.
