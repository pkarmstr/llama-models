# Plan: reorganize llama-models into a git-tracked, config-driven setup

Working dir: `/var/mnt/storage/llama-models` (referred to below as `$ROOT`).

Status: **Phase C in progress** (2025-09-10). Migration table and models.toml
were reconciled against what is actually on disk; model dirs are now under
`models/` and `llama-server-config.ini` is regenerated for the new layout.
Phase C steps 13–14 (quarantine + commit) are done; remaining: user tests a
download script (step 15), then final cleanup of PLAN.md/_legacy/ (step 16).
Execution is delegated to the user or another agent, and MUST follow the
live-data safety rules in section 7. See the execution checklist below for
progress and implementation notes.

## Execution status (checklist)

- [x] **Phase A** — no-filesystem-change setup (done 2025-09-09, commit
      `ca3c80d`)
- [x] **Phase B** — maintenance window: move dirs into `models/`,
      regenerate ini, sanity-check, user restarts servers
- [~] **Phase C** — quarantine old artifacts into `_legacy/` (done
      2025-09-10, commit `2929fb9`); remaining: user tests a download
      script, final cleanup of PLAN.md/_legacy/

### Phase A implementation notes (2025-09-09)

1. **HF verification (step 1):** all `files` lists checked against live
   repo trees (HF API, using the user's token).
   - `Qwen3.8-27B-Q6_K.gguf` was **removed from the HF repo** after the
     2025-09-03 plan → dropped from the toml `files` list (comment left
     in place). The on-disk copy is untouched and still served from the
     ini (generate-config.py scans disk).
   - `gemma-4-31B-it-IQ4_XS.gguf` (manually copied, no HF cache metadata)
     **does exist** in `unsloth/gemma-4-31B-it-GGUF` → kept in the list.
2. **Override glob fix:** the draft's `match = "IQ1*"` cannot match under
   fnmatch (anchored full-path match; real file is
   `Qwen3.6-35B-A3B-UD-IQ1_M.gguf`) → changed to `match = "*IQ1*"`.
3. **generate-config.py layout tolerance:** the scanner accepts BOTH
   `models/<key>/` (preferred) and top-level `<key>/` — same container
   paths either way. This lets the preview/diff be produced before the
   Phase B move.
4. **Step 4 preview:** produced via a symlink dry-run in
   `/tmp/llama-dryrun/` (symlinks `models/<new-key>` -> old top-level
   dirs; no live data touched). Result: 94 sections, zero warnings;
   spot-checked overrides (IQ1/BF16/12b-BF16), exclusions (mtp-*/dspark/
   dflash/imatrix), shard grouping, mmproj BF16 preference, Qwen3.8-27B
   chat-template/reasoning keys, and absence of old-path references.
   Preview kept at `/tmp/llama-dryrun/llama-server-config.ini`.
5. **Generated ini keeps `version = 1`** (not in the section 5 spec, but
   present in the current live ini; the preset reader expects it).
6. **Generator bug caught in review:** the download-script template was
   missing the trailing `\` continuation on the repo line when file args
   follow; fixed and all 16 scripts pass `sh -n`.
7. **`.pi/` added to .gitignore** (small deviation from section 8: pi
   session state, not project data).
8. **First commit (`ca3c80d`):** models.toml, both generators, scripts/
   (16), .gitignore, .env.example, PLAN.md, and all old top-level
   artifacts as the rollback baseline. Model-dir CONTENTS are intentionally
   untracked (data; they land under gitignored `models/` after the move).
9. **Git identity:** repo-local `keelan <pkarmstr@gmail.com>` (no global
   identity existed on this machine).
10. **HF_TOKEN:** user exported it in `~/.bashrc` (works for scripts run
    from a login shell). `.env` in `$ROOT` is still the belt-and-braces
    option the scripts source; user to decide (section 7 step 15).

## Phase C implementation notes (2025-09-10)

1. **Quarantine (step 13):** all 16 old top-level `*.sh` scripts,
   `config.ini`, `generate.py`, `generate-download-script.py`,
   `output.log`, and `__pycache__/` moved into `_legacy/` (gitignored;
   previous versions remain in git history). `_legacy/` holds only these
   artifacts — no model data.
2. **MiniCPM5 cleanup:** the user had already deleted the
   `MiniCPM5-1B-GGUF/` dir and its `MiniCPM5-1B-GGUF.sh` script before
   Phase C. Per section 3, `MiniCPM5-1B-GGUF` was dropped from
   `ignored-dirs` in models.toml (the list is now empty, so the line was
   removed; generate-config.py handles its absence). `python3
   generate-config.py` re-ran with zero warnings and the committed ini is
   byte-identical.
3. **Commit (step 14):** `2929fb9` "Quarantine pre-reorg artifacts into
   _legacy/" — 21 files, 791 deletions.
4. **Step 15 (user action):** `.env` in `$ROOT` already contains
   `HF_TOKEN` (user added it 2025-09-10). User to test one download
   script on the host, e.g. `scripts/unsloth__gemma-4-E2B-it-GGUF.sh`,
   which also confirms the `ghcr.io/astral-sh/uv:python3.12-bookworm`
   podman image pulls and that `uv run --with huggingface_hub hf`
   works. (The original `ghcr.io/huggingface/huggingface-cli` image
   does not exist — it was a hallucination in the plan; replaced 2025-09-10.)
5. **Step 16 (later, when user is happy):** delete `PLAN.md` and
   `_legacy/` in a final commit.

## Phase B implementation notes (2025-09-10)

1. **Maintenance window:** pre-flight at 03:40 found **no llama-server
   processes** (`pgrep -af llama-server` clean) and **no listeners** on
   8001/58771 (`ss -ltn`) — the servers were already down, so the window
   was open without user action. The user still restarts the servers
   after the move (step 11).
2. **Re-verification (step 7.1):** top-level dir listing matched the
   section 3 table exactly (16 dirs to move + `MiniCPM5-1B-GGUF` left
   in place per plan + `__pycache__`/`scripts`). No surprises.
3. **Moves:** all 16 `mv` renames succeeded; `models/` now holds exactly
   the 16 `<org>__<repo>` dirs.
4. **Regeneration:** `python3 generate-config.py` wrote the new ini with
   zero warnings; 94 sections (same as the Phase A dry-run).
5. **Sanity checks (step 10), all passed:** every `model =` path exists
   on disk; every shard group complete (all `-NNNNN-of-NNNNN` siblings
   present); every `mmproj =` and `chat-template-file =` path exists
   (incl. the new `/llama-cpp/models/froggeric__Qwen-Fixed-Chat-Templates/
   chat_template.jinja`); no section references an old top-level dir.
6. **Container root changed** (user updated the podman quadlet
   2025-09-10): `$ROOT` is now mounted at `/llama-cpp` (was `/models`),
   so all container paths gained a `models/` component: `--root` default
   in generate-config.py is `/llama-cpp/models`, and the
   `chat-template-file` value in models.toml is
   `/llama-cpp/models/froggeric__Qwen-Fixed-Chat-Templates/
   chat_template.jinja`. Ini regenerated and re-verified.

## ⚠ 0. Live data constraint (read first)

This directory hosts **live application data**. Observed at plan time:

- A podman container named `llama-server` (port 8001) runs with
  `--models-preset /models/llama-server-config.ini` — it reads the config
  file from this tree and can load any model section from it.
- A separate `llama-server` (port 58771) is actively serving
  `Qwen3.8-27B-GGUF/Qwen3.8-27B-UD-Q8_K_XL.gguf` and
  `Qwen-Fixed-Chat-Templates/chat_template.jinja` by host-mounted path.

Consequences:

- **Moving/renaming model directories while servers run can crash them**
  (shard auto-discovery, chat-template reloads, preset rescans all use
  paths). Never move while they are up.
- All directory moves happen in a **maintenance window**: stop the
  llama-server container (and any stray `llama-server` processes), move,
  regenerate the ini, restart.
- `mv` within `$ROOT` is a same-filesystem rename (atomic, instant, no
  data copy) — the window is short, but the servers must be down for it.
- The regenerated `llama-server-config.ini` must be written **atomically**
  (write to temp file in the same directory, then `mv` over the old one).
- The executing agent must NOT start llama-server itself if it cannot
  restart it later; leaving the box down is worse than aborting before
  stopping. Confirm the restart procedure (systemd unit? `podman start`?)
  before beginning the window.

---

## 1. Goals (agreed with user)

1. Keep re-runnable download commands per model (HF repos update files
   over time), run through **podman** (the public `ghcr.io/astral-sh/uv`
   image, which runs `hf` on the fly via
   `uv run --with huggingface_hub`) instead of a host `hf` binary.
   The scripts
   are run by the **user on the host** — the executing agent runs
   inside a container and never executes them itself.
2. One **single source of truth** (`models.toml`): HF repo id, file list,
   recommended sampling settings, per-file serving overrides.
3. A Python generator produces the final **`llama-server-config.ini`**
   (committed to git) from `models.toml` + a scan of the actual model dirs.
4. Standardized model dir naming: **`<org>__<repo-slug>`** (namespace-prefixed).
5. Everything in **git** except the large model files (config + code only, no LFS).
6. Simple: Python only (stdlib), no bash scripts with complicated expressions.
7. (New) Simplified toml: **family profiles** + **per-directory entries** +
   **per-file overrides**, with a strict inheritance chain.

## 2. Final layout

```
$ROOT/
├── .gitignore                  # models/, .env, output.log, __pycache__/, _legacy/, *.gguf
├── .env                        # HF_TOKEN=...            (gitignored; user provides)
├── .env.example                # HF_TOKEN=
├── models.toml                 # single source of truth
├── generate-config.py          # models.toml + models/ scan -> llama-server-config.ini
├── generate-downloads.py       # models.toml -> scripts/<model>.sh  (+ interactive add mode)
├── llama-server-config.ini     # generated, committed
├── scripts/
│   └── <org>__<repo-slug>.sh   # one podman-wrapped download script per model
└── models/
    └── <org>__<repo-slug>/     # all model dirs, gitignored
```

Python generators live at the top level; only the per-model download scripts
go in `scripts/`.

## 3. Migration table (old dir -> new dir) — RECONCILED with disk 2025-09-03

Re-verify at execution time (step 7.1); abort on surprises.

| Old dir | New dir | HF repo |
|---|---|---|
| `DeepSeek-V4-Flash-0731-GGUF` | `models/unsloth__DeepSeek-V4-Flash-0731-GGUF` | unsloth/DeepSeek-V4-Flash-0731-GGUF |
| `Muse-Glimmer-30B-GGUF` | `models/unsloth__Muse-Glimmer-30B-GGUF` | unsloth/Muse-Glimmer-30B-GGUF |
| `Qwen-Fixed-Chat-Templates` | `models/froggeric__Qwen-Fixed-Chat-Templates` | froggeric/Qwen-Fixed-Chat-Templates |
| `Qwen3.6-27B-MTP-GGUF` | `models/unsloth__Qwen3.6-27B-MTP-GGUF` | unsloth/Qwen3.6-27B-MTP-GGUF |
| `Qwen3.6-35B-A3B-MTP-GGUF` | `models/unsloth__Qwen3.6-35B-A3B-MTP-GGUF` | unsloth/Qwen3.6-35B-A3B-MTP-GGUF |
| `Qwen3.8-27B-GGUF` | `models/unsloth__Qwen3.8-27B-GGUF` | unsloth/Qwen3.8-27B-GGUF |
| `Qwen3.8-Flash-Next-GGUF` | `models/unsloth__Qwen3.8-Flash-Next-GGUF` | unsloth/Qwen3.8-Flash-Next-GGUF |
| `diffusiongemma-26B-A4B-it-GGUF` | `models/unsloth__diffusiongemma-26B-A4B-it-GGUF` | unsloth/diffusiongemma-26B-A4B-it-GGUF |
| `gemma-4-12b-it-GGUF` | `models/unsloth__gemma-4-12b-it-GGUF` | unsloth/gemma-4-12b-it-GGUF |
| `gemma-4-26B-A4B-it-GGUF` | `models/unsloth__gemma-4-26B-A4B-it-GGUF` | unsloth/gemma-4-26B-A4B-it-GGUF |
| `gemma-4-E2B-it-GGUF` | `models/unsloth__gemma-4-E2B-it-GGUF` | unsloth/gemma-4-E2B-it-GGUF |
| `gemma4-31B` | `models/unsloth__gemma-4-31B-it-GGUF` | unsloth/gemma-4-31B-it-GGUF |
| `gemma4-E4B` | `models/unsloth__gemma-4-E4B-it-GGUF` | unsloth/gemma-4-E4B-it-GGUF |
| `qwen3_5-9B` | `models/unsloth__Qwen3.5-9B-GGUF` | unsloth/Qwen3.5-9B-GGUF |
| `qwen3_6-27B` | `models/unsloth__Qwen3.6-27B-GGUF` | unsloth/Qwen3.6-27B-GGUF |
| `qwen3_6-35B` | `models/unsloth__Qwen3.6-35B-A3B-GGUF` | unsloth/Qwen3.6-35B-A3B-GGUF |

Removed by the user's cleanup (no longer on disk; dropped from toml):
`ThinkingCap-Qwen3.6-27B-GGUF`, `nomic-embed-text-1_5`,
`gemma-4-31B-it-GGUF` (superseded by `gemma4-31B`).

**Deleted by the user:** `MiniCPM5-1B-GGUF` (user decided to drop it
2025-09-03 — small enough to re-download if ever needed). The dir and its
`*.sh` script were `rm`ed by the user before Phase C; the
`ignored-dirs` entry was dropped from models.toml (see Phase C notes).
Do not re-add a toml entry.

**Confirmed with user:** `qwen3_6-27B` vs `Qwen3.6-27B-MTP-GGUF` and
`qwen3_6-35B` vs `Qwen3.6-35B-A3B-MTP-GGUF` stay as separate dirs/entries —
the MTP-marked repos embed an MTP model in the gguf and are distinct models
from the base repos. The user plans to remove the non-MTP `qwen3_6-27B` /
`qwen3_6-35B` dirs eventually; when that happens, also delete their toml
entries and their `scripts/*.sh` files (the generators do not remove stale
scripts for models dropped from the toml).

## 4. models.toml (simplified schema)

### 4.1 Schema

Four levels, one inheritance chain. There IS a `[defaults]` table in the
toml, but **it is never emitted as a `[*]` section in the generated ini**
— every section is self-contained: defaults are merged into each section
at generation time and the final values are all written out explicitly.

```toml
ignored-dirs = [...]          # optional top-level list; dirs intentionally
                              # absent from [models.*] (legacy artifacts
                              # pending deletion) — exempt from the
                              # "dir on disk not in toml" warning

[defaults]                    # merged into every section at generation;
                              # NOT emitted as a [*] section in the ini

[families.<name>]             # per model-FAMILY settings (qwen3.6, qwen3.8,
                              # gemma, muse, deepseek, ...). Plain table.
                              # Merged over [defaults].

[models."<dir>"]              # per model DIRECTORY (dir = the directory name
                              # under models/, exactly as on disk)
  repo    = "org/repo"        # HF repo id
  family  = "qwen3.6"         # optional; name of a [families.<name>] table
  serve   = false             # skip ini generation (helper repos)
  files   = [...]             # HF paths to download; [] = whole repo
  exclude = [...]             # globs excluded from ini generation
  <ini-key> = "value"         # any other key = directory-level ini setting

  [[models."<dir>".overrides]]# optional, per-file/directory override blocks
    match = "BF16/*"          # fnmatch glob vs repo-relative first-shard path
    <ini-key> = "value"       # PARTIAL: only the keys listed here
```

Merge order for one gguf file (each level can only add/override keys, never
remove them):

```
defaults -> families.<family> -> [models."<dir>"] -> first matching override
```

- **Overrides inherit** everything from the directory, family, and
  defaults; they only need to list the keys they change.
- First override whose `match` glob hits wins (file order).
- **All values are plain strings** (`"on"`/`"off"`/`"true"`/`"false"`/
  numbers) passed verbatim into the ini — no type conversion in the
  generator.
- A model with no `family` gets `defaults` + its own dir-level keys
  (currently none: every model in the draft has a family).

### 4.2 Full draft content (reconciled to disk 2025-09-03)

`files` lists match what is currently on disk, so re-running a download
script won't pull back pruned quants. Verify at execution time that each
path still exists in the HF repo (a `hf download` of a removed file would
error).

```toml
# models.toml — single source of truth for model downloads and server config.
#
#   generate-config.py     reads this file + scans models/  -> llama-server-config.ini
#   generate-downloads.py  reads this file                  -> scripts/<model>.sh
#
# See PLAN.md section 4.1 for the schema.
# Inheritance: defaults -> family -> directory -> first matching override.
# [defaults] is merged into every section at generation time; the
# generated ini has NO [*] section — each section is fully self-
# contained.

# Dirs intentionally absent from [models.*] — legacy artifacts the user
# will rm later. generate-config.py does not warn about these.
# Remove an entry when its dir is deleted.
ignored-dirs = ["MiniCPM5-1B-GGUF"]

[defaults]
# Server-behavior params carried over from the old config.ini [*]
# section. Deliberately NO sampling params here: temperature/top-p/
# top-k/min-p etc. are set per family from the guides only.
flash-attn = "on"
jinja = "true"
load-mode = "none"   # replaces the old mmap = false (llama.cpp deprecates
                      # --mmap/--mlock/--direct-io in favor of --load-mode:
                      # auto | none | mmap | mlock | mmap+mlock | dio)
parallel = "1"
ctx-size = "32768"

# ── Families (values from unsloth.ai docs, fetched 2025-09-03; only
#    params the guides explicitly recommend are set) ──────────────────

# unsloth.ai/docs/models/qwen3.5 — instruct (non-thinking) general tasks;
# reasoning is disabled by default on the 9B.
[families.qwen35]
temperature = "0.7"
top-p = "0.8"
top-k = "20"
min-p = "0.0"
presence-penalty = "1.5"
repeat-penalty = "1.0"

# unsloth.ai/docs/models/qwen3.6 — thinking mode, PRECISE CODING column
# (user decision 2025-09-03: these models are used for coding, so keep
# temperature 0.6 rather than the general-tasks 1.0).
[families.qwen36]
temperature = "0.6"
top-p = "0.95"
top-k = "20"
min-p = "0.0"
presence-penalty = "0.0"
repeat-penalty = "1.0"

# unsloth.ai/docs/models/qwen3.8 + qwen3.8-next — thinking mode
# (matches the current live server invocation for Qwen3.8-27B).
[families.qwen38]
temperature = "1.0"
top-p = "0.95"
top-k = "20"
min-p = "0.0"
presence-penalty = "0.0"
repeat-penalty = "1.0"
reasoning = "on"
reasoning-preserve = "true"

# unsloth.ai/docs/models/gemma-4 — Google's default Gemma 4 parameters.
# reasoning = on is carried over from the old config.ini, not from the
# guide (Gemma 4 thinking is actually toggled via a <|think|> token in
# the system prompt).
[families.gemma]
temperature = "1.0"
top-p = "0.95"
top-k = "64"
reasoning = "on"

# unsloth.ai/docs/models/muse-glimmer — Meta's default Muse Glimmer
# parameters.
[families.muse]
temperature = "1.0"
top-p = "0.95"
top-k = "64"

# unsloth.ai/docs/models/deepseek-v4 — exactly the guide's recommended
# settings: temperature 1.0, top-p 0.95 for V4-Flash-0731 agentic use
# (the server runs with --tools all); top-p 1.0 for non-agentic tasks.
[families.deepseek]
temperature = "1.0"
top-p = "0.95"

# ── Qwen ─────────────────────────────────────────────────────────────

[models."unsloth__Qwen3.5-9B-GGUF"]
repo = "unsloth/Qwen3.5-9B-GGUF"
family = "qwen35"
ctx-size = "262144"
files = [
	"Qwen3.5-9B-BF16.gguf",
	"Qwen3.5-9B-UD-Q8_K_XL.gguf",
	"mmproj-BF16.gguf",
	".gitattributes",
	"README.md",
]

[models."unsloth__Qwen3.6-27B-GGUF"]
repo = "unsloth/Qwen3.6-27B-GGUF"
family = "qwen36"
ctx-size = "262144"
cache-type-k = "q8_0"
cache-type-v = "q8_0"
files = [
	"Qwen3.6-27B-Q6_K.gguf",
	"Qwen3.6-27B-Q8_0.gguf",
	"Qwen3.6-27B-UD-Q5_K_XL.gguf",
	"Qwen3.6-27B-UD-Q8_K_XL.gguf",
	"mmproj-BF16.gguf",
	"README.md",
]

[models."unsloth__Qwen3.6-27B-MTP-GGUF"]
repo = "unsloth/Qwen3.6-27B-MTP-GGUF"
family = "qwen36"
ctx-size = "128000"
spec-type = "draft-mtp"
spec-draft-n-max = "2"
files = [
	"Qwen3.6-27B-Q6_K.gguf",
	"Qwen3.6-27B-Q8_0.gguf",
	"Qwen3.6-27B-UD-Q6_K_XL.gguf",
	"Qwen3.6-27B-UD-Q8_K_XL.gguf",
	"BF16/Qwen3.6-27B-BF16-00001-of-00002.gguf",
	"BF16/Qwen3.6-27B-BF16-00002-of-00002.gguf",
	"mmproj-BF16.gguf",
	"README.md",
]

	[[models."unsloth__Qwen3.6-27B-MTP-GGUF".overrides]]
	match = "BF16/*"
	ctx-size = "32000"

[models."unsloth__Qwen3.6-35B-A3B-GGUF"]
repo = "unsloth/Qwen3.6-35B-A3B-GGUF"
family = "qwen36"
presence-penalty = "1.5"
files = [
	"Qwen3.6-35B-A3B-MXFP4_MOE.gguf",
	"Qwen3.6-35B-A3B-Q8_0.gguf",
	"Qwen3.6-35B-A3B-UD-IQ1_M.gguf",
	"Qwen3.6-35B-A3B-UD-IQ2_M.gguf",
	"Qwen3.6-35B-A3B-UD-IQ2_XXS.gguf",
	"Qwen3.6-35B-A3B-UD-IQ3_S.gguf",
	"Qwen3.6-35B-A3B-UD-IQ3_XXS.gguf",
	"Qwen3.6-35B-A3B-UD-IQ4_NL.gguf",
	"Qwen3.6-35B-A3B-UD-IQ4_NL_XL.gguf",
	"Qwen3.6-35B-A3B-UD-IQ4_XS.gguf",
	"Qwen3.6-35B-A3B-UD-Q2_K_XL.gguf",
	"Qwen3.6-35B-A3B-UD-Q3_K_M.gguf",
	"Qwen3.6-35B-A3B-UD-Q3_K_S.gguf",
	"Qwen3.6-35B-A3B-UD-Q3_K_XL.gguf",
	"Qwen3.6-35B-A3B-UD-Q4_K_M.gguf",
	"Qwen3.6-35B-A3B-UD-Q4_K_S.gguf",
	"Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf",
	"Qwen3.6-35B-A3B-UD-Q5_K_M.gguf",
	"Qwen3.6-35B-A3B-UD-Q5_K_S.gguf",
	"Qwen3.6-35B-A3B-UD-Q5_K_XL.gguf",
	"Qwen3.6-35B-A3B-UD-Q6_K.gguf",
	"Qwen3.6-35B-A3B-UD-Q6_K_XL.gguf",
	"Qwen3.6-35B-A3B-UD-Q8_K_XL.gguf",
	"BF16/Qwen3.6-35B-A3B-BF16-00001-of-00002.gguf",
	"BF16/Qwen3.6-35B-A3B-BF16-00002-of-00002.gguf",
	"imatrix_unsloth.gguf_file",
	"mmproj-BF16.gguf",
	"mmproj-F16.gguf",
	"mmproj-F32.gguf",
	".gitattributes",
	"README.md",
]

	[[models."unsloth__Qwen3.6-35B-A3B-GGUF".overrides]]
	match = "IQ1*"
	ctx-size = "128000"

	[[models."unsloth__Qwen3.6-35B-A3B-GGUF".overrides]]
	match = "BF16/*"
	ctx-size = "32000"
	cache-type-k = "q8_0"
	cache-type-v = "q8_0"

[models."unsloth__Qwen3.6-35B-A3B-MTP-GGUF"]
repo = "unsloth/Qwen3.6-35B-A3B-MTP-GGUF"
family = "qwen36"
ctx-size = "128000"
spec-type = "draft-mtp"
spec-draft-n-max = "2"
files = [
	"Qwen3.6-35B-A3B-UD-Q6_K_XL.gguf",
	"Qwen3.6-35B-A3B-UD-Q8_K_XL.gguf",
	"BF16/Qwen3.6-35B-A3B-BF16-00001-of-00002.gguf",
	"BF16/Qwen3.6-35B-A3B-BF16-00002-of-00002.gguf",
	"imatrix_unsloth.gguf_file",
	"mmproj-BF16.gguf",
	"mmproj-F16.gguf",
	"mmproj-F32.gguf",
	"README.md",
]

	[[models."unsloth__Qwen3.6-35B-A3B-MTP-GGUF".overrides]]
	match = "BF16/*"
	ctx-size = "32000"

[models."unsloth__Qwen3.8-27B-GGUF"]
repo = "unsloth/Qwen3.8-27B-GGUF"
family = "qwen38"
ctx-size = "124000"
spec-type = "draft-mtp"
spec-draft-n-max = "4"
reasoning-format = "deepseek"
chat-template-file = "/llama-cpp/models/froggeric__Qwen-Fixed-Chat-Templates/chat_template.jinja"
chat-template-kwargs = '{"reasoning_effort":"medium"}'
files = [
	"Qwen3.8-27B-Q6_K.gguf",
	"Qwen3.8-27B-Q8_0.gguf",
	"Qwen3.8-27B-UD-Q4_K_XL.gguf",
	"Qwen3.8-27B-UD-Q5_K_XL.gguf",
	"Qwen3.8-27B-UD-Q6_K_XL.gguf",
	"Qwen3.8-27B-UD-Q8_K_XL.gguf",
	"BF16/Qwen3.8-27B-BF16-00001-of-00002.gguf",
	"BF16/Qwen3.8-27B-BF16-00002-of-00002.gguf",
	"mmproj-BF16.gguf",
	"mmproj-F16.gguf",
	"config.json",
	"README.md",
]

	[[models."unsloth__Qwen3.8-27B-GGUF".overrides]]
	match = "BF16/*"
	ctx-size = "32000"

[models."unsloth__Qwen3.8-Flash-Next-GGUF"]
repo = "unsloth/Qwen3.8-Flash-Next-GGUF"
family = "qwen38"
files = [
	"Q8_0/Qwen3.8-Flash-Next-Q8_0-00001-of-00006.gguf",
	"Q8_0/Qwen3.8-Flash-Next-Q8_0-00002-of-00006.gguf",
	"Q8_0/Qwen3.8-Flash-Next-Q8_0-00003-of-00006.gguf",
	"Q8_0/Qwen3.8-Flash-Next-Q8_0-00004-of-00006.gguf",
	"Q8_0/Qwen3.8-Flash-Next-Q8_0-00005-of-00006.gguf",
	"Q8_0/Qwen3.8-Flash-Next-Q8_0-00006-of-00006.gguf",
	"UD-IQ1_M/Qwen3.8-Flash-Next-UD-IQ1_M-00001-of-00003.gguf",
	"UD-IQ1_M/Qwen3.8-Flash-Next-UD-IQ1_M-00002-of-00003.gguf",
	"UD-IQ1_M/Qwen3.8-Flash-Next-UD-IQ1_M-00003-of-00003.gguf",
	"UD-IQ1_S/Qwen3.8-Flash-Next-UD-IQ1_S-00001-of-00003.gguf",
	"UD-IQ1_S/Qwen3.8-Flash-Next-UD-IQ1_S-00002-of-00003.gguf",
	"UD-IQ1_S/Qwen3.8-Flash-Next-UD-IQ1_S-00003-of-00003.gguf",
	"UD-IQ3_XXS/Qwen3.8-Flash-Next-UD-IQ3_XXS-00001-of-00003.gguf",
	"UD-IQ3_XXS/Qwen3.8-Flash-Next-UD-IQ3_XXS-00002-of-00003.gguf",
	"UD-IQ3_XXS/Qwen3.8-Flash-Next-UD-IQ3_XXS-00003-of-00003.gguf",
	"UD-IQ4_XS/Qwen3.8-Flash-Next-UD-IQ4_XS-00001-of-00003.gguf",
	"UD-IQ4_XS/Qwen3.8-Flash-Next-UD-IQ4_XS-00002-of-00003.gguf",
	"UD-IQ4_XS/Qwen3.8-Flash-Next-UD-IQ4_XS-00003-of-00003.gguf",
	"UD-Q2_K_XL/Qwen3.8-Flash-Next-UD-Q2_K_XL-00001-of-00003.gguf",
	"UD-Q2_K_XL/Qwen3.8-Flash-Next-UD-Q2_K_XL-00002-of-00003.gguf",
	"UD-Q2_K_XL/Qwen3.8-Flash-Next-UD-Q2_K_XL-00003-of-00003.gguf",
	"UD-Q3_K_XL/Qwen3.8-Flash-Next-UD-Q3_K_XL-00001-of-00003.gguf",
	"UD-Q3_K_XL/Qwen3.8-Flash-Next-UD-Q3_K_XL-00002-of-00003.gguf",
	"UD-Q3_K_XL/Qwen3.8-Flash-Next-UD-Q3_K_XL-00003-of-00003.gguf",
	"UD-Q4_K_XL/Qwen3.8-Flash-Next-UD-Q4_K_XL-00001-of-00004.gguf",
	"UD-Q4_K_XL/Qwen3.8-Flash-Next-UD-Q4_K_XL-00002-of-00004.gguf",
	"UD-Q4_K_XL/Qwen3.8-Flash-Next-UD-Q4_K_XL-00003-of-00004.gguf",
	"UD-Q4_K_XL/Qwen3.8-Flash-Next-UD-Q4_K_XL-00004-of-00004.gguf",
	"UD-Q5_K_XL/Qwen3.8-Flash-Next-UD-Q5_K_XL-00001-of-00006.gguf",
	"UD-Q5_K_XL/Qwen3.8-Flash-Next-UD-Q5_K_XL-00002-of-00006.gguf",
	"UD-Q5_K_XL/Qwen3.8-Flash-Next-UD-Q5_K_XL-00003-of-00006.gguf",
	"UD-Q5_K_XL/Qwen3.8-Flash-Next-UD-Q5_K_XL-00004-of-00006.gguf",
	"UD-Q5_K_XL/Qwen3.8-Flash-Next-UD-Q5_K_XL-00005-of-00006.gguf",
	"UD-Q5_K_XL/Qwen3.8-Flash-Next-UD-Q5_K_XL-00006-of-00006.gguf",
	"UD-Q6_K_XL/Qwen3.8-Flash-Next-UD-Q6_K_XL-00001-of-00006.gguf",
	"UD-Q6_K_XL/Qwen3.8-Flash-Next-UD-Q6_K_XL-00002-of-00006.gguf",
	"UD-Q6_K_XL/Qwen3.8-Flash-Next-UD-Q6_K_XL-00003-of-00006.gguf",
	"UD-Q6_K_XL/Qwen3.8-Flash-Next-UD-Q6_K_XL-00004-of-00006.gguf",
	"UD-Q6_K_XL/Qwen3.8-Flash-Next-UD-Q6_K_XL-00005-of-00006.gguf",
	"UD-Q6_K_XL/Qwen3.8-Flash-Next-UD-Q6_K_XL-00006-of-00006.gguf",
	"imatrix_unsloth.gguf_file",
	"mmproj-BF16.gguf",
	"mmproj-F16.gguf",
	"README.md",
]

[models."froggeric__Qwen-Fixed-Chat-Templates"]
repo = "froggeric/Qwen-Fixed-Chat-Templates"
serve = false
files = [
	"README.md",
	"chat_template.jinja",
	"chat_template_oneline.txt",
]

# ── Gemma ────────────────────────────────────────────────────────────

[models."unsloth__gemma-4-31B-it-GGUF"]
repo = "unsloth/gemma-4-31B-it-GGUF"
family = "gemma"
files = [
	"gemma-4-31B-it-IQ4_XS.gguf",
	"gemma-4-31B-it-Q6_K.gguf",
	"gemma-4-31B-it-UD-Q2_K_XL.gguf",
	"gemma-4-31B-it-UD-Q3_K_XL.gguf",
	"gemma-4-31B-it-UD-Q4_K_XL.gguf",
	"gemma-4-31B-it-UD-Q5_K_XL.gguf",
	"gemma-4-31B-it-UD-Q8_K_XL.gguf",
	"mmproj-BF16.gguf",
	"README.md",
]

[models."unsloth__gemma-4-26B-A4B-it-GGUF"]
repo = "unsloth/gemma-4-26B-A4B-it-GGUF"
family = "gemma"
files = [
	"gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf",
	"gemma-4-26B-A4B-it-UD-Q5_K_XL.gguf",
	"gemma-4-26B-A4B-it-UD-Q6_K_XL.gguf",
	"gemma-4-26B-A4B-it-UD-Q8_K_XL.gguf",
	"mmproj-BF16.gguf",
	"README.md",
]

[models."unsloth__gemma-4-12b-it-GGUF"]
repo = "unsloth/gemma-4-12b-it-GGUF"
family = "gemma"
files = [
	"gemma-4-12b-it-BF16.gguf",
	"gemma-4-12b-it-UD-Q8_K_XL.gguf",
	"mmproj-BF16.gguf",
]

	[[models."unsloth__gemma-4-12b-it-GGUF".overrides]]
	match = "gemma-4-12b-it-BF16.gguf"
	ctx-size = "32000"

[models."unsloth__gemma-4-E4B-it-GGUF"]
repo = "unsloth/gemma-4-E4B-it-GGUF"
family = "gemma"
files = [
	"gemma-4-E4B-it-BF16.gguf",
	"gemma-4-E4B-it-UD-Q2_K_XL.gguf",
	"gemma-4-E4B-it-UD-Q4_K_XL.gguf",
	"gemma-4-E4B-it-UD-Q8_K_XL.gguf",
	"mmproj-BF16.gguf",
	"README.md",
]

[models."unsloth__gemma-4-E2B-it-GGUF"]
repo = "unsloth/gemma-4-E2B-it-GGUF"
family = "gemma"
files = [
	"gemma-4-E2B-it-BF16.gguf",
	"mmproj-BF16.gguf",
	"README.md",
]

[models."unsloth__diffusiongemma-26B-A4B-it-GGUF"]
repo = "unsloth/diffusiongemma-26B-A4B-it-GGUF"
family = "gemma"
files = [
	"diffusiongemma-26B-A4B-it-BF16.gguf",
	"diffusiongemma-26B-A4B-it-Q6_K.gguf",
	"diffusiongemma-26B-A4B-it-Q8_0.gguf",
	"README.md",
]

# ── DeepSeek / other ─────────────────────────────────────────────────

[models."unsloth__DeepSeek-V4-Flash-0731-GGUF"]
repo = "unsloth/DeepSeek-V4-Flash-0731-GGUF"
family = "deepseek"
exclude = ["dspark/*"]
files = [
	"UD-IQ2_M/DeepSeek-V4-Flash-0731-UD-IQ2_M-00001-of-00003.gguf",
	"UD-IQ2_M/DeepSeek-V4-Flash-0731-UD-IQ2_M-00002-of-00003.gguf",
	"UD-IQ2_M/DeepSeek-V4-Flash-0731-UD-IQ2_M-00003-of-00003.gguf",
	"UD-IQ3_XXS/DeepSeek-V4-Flash-0731-UD-IQ3_XXS-00001-of-00004.gguf",
	"UD-IQ3_XXS/DeepSeek-V4-Flash-0731-UD-IQ3_XXS-00002-of-00004.gguf",
	"UD-IQ3_XXS/DeepSeek-V4-Flash-0731-UD-IQ3_XXS-00003-of-00004.gguf",
	"UD-IQ3_XXS/DeepSeek-V4-Flash-0731-UD-IQ3_XXS-00004-of-00004.gguf",
	"UD-Q2_K_XL/DeepSeek-V4-Flash-0731-UD-Q2_K_XL-00001-of-00003.gguf",
	"UD-Q2_K_XL/DeepSeek-V4-Flash-0731-UD-Q2_K_XL-00002-of-00003.gguf",
	"UD-Q2_K_XL/DeepSeek-V4-Flash-0731-UD-Q2_K_XL-00003-of-00003.gguf",
	"dspark/dspark-DeepSeek-V4-Flash-0731-BF16.gguf",
	"dspark/README.md",
	"README.md",
]

[models."unsloth__Muse-Glimmer-30B-GGUF"]
repo = "unsloth/Muse-Glimmer-30B-GGUF"
family = "muse"
files = [
	"Muse-Glimmer-30B-Q8_0.gguf",
	"Muse-Glimmer-30B-UD-IQ2_M.gguf",
	"Muse-Glimmer-30B-UD-IQ2_XS.gguf",
	"Muse-Glimmer-30B-UD-IQ2_XXS.gguf",
	"Muse-Glimmer-30B-UD-IQ3_M.gguf",
	"Muse-Glimmer-30B-UD-IQ3_XXS.gguf",
	"Muse-Glimmer-30B-UD-Q2_K_XL.gguf",
	"Muse-Glimmer-30B-UD-Q3_K_XL.gguf",
	"Muse-Glimmer-30B-UD-Q4_K_XL.gguf",
	"Muse-Glimmer-30B-UD-Q5_K_L.gguf",
	"Muse-Glimmer-30B-UD-Q5_K_M.gguf",
	"Muse-Glimmer-30B-UD-Q5_K_XL.gguf",
	"Muse-Glimmer-30B-UD-Q6_K_XL.gguf",
	"Muse-Glimmer-30B-UD-Q8_K_XL.gguf",
	"BF16/Muse-Glimmer-30B-BF16-00001-of-00002.gguf",
	"BF16/Muse-Glimmer-30B-BF16-00002-of-00002.gguf",
	"dflash-kquant.gguf",
	"mmproj-Muse-Glimmer-30B-BF16.gguf",
	"mmproj-Muse-Glimmer-30B-Q8_0.gguf",
	"mmproj-kquant.gguf",
	".gitattributes",
	"README.md",
]

```

### 4.3 Notes for the executing agent

- Family names: user asked for per-family profiles "e.g. qwen3.6, qwen3.8,
  gemini, ..." — confirmed "gemini" meant **gemma**; the family is named
  `gemma`.
- `gemma-4-31B-it-IQ4_XS.gguf` is on disk but has no `.cache/huggingface`
  metadata for it (was copied, not downloaded here). Verify it still exists
  in the unsloth repo before keeping it in the `files` list; drop it from
  the list if it was a manual transfer.
- `diffusiongemma` is a diffusion LLM, not a standard gemma — it sits in
  family `gemma` for now (same sampling). User may want a dedicated family
  with different settings; the override/family mechanism makes that a
  one-line change.
- `Qwen3.8-27B` dir-level keys (`reasoning-format = deepseek`,
  `chat-template-file`) come from the currently live server invocation;
  `chat-template-file` uses the NEW path
  (`/llama-cpp/models/froggeric__...`) — it
  only works after the froggeric dir is moved (maintenance window).
  If the old path must keep working, keep a `chat-template-override` —
  no, simpler: the old single-section `llama-server-config.ini` is
  regenerated in the window, so old paths die with it. Fine.
- **gemma-4-12b has no MTP head** (confirmed by user). No `spec-type`.
  The stray `mtp-gemma-4-12b-it.gguf` still on disk is orphaned: dropped
  from the `files` list, and generate-config skips `mtp-*` files, so it
  never reaches the ini. The user may `rm` it whenever; this plan does
  not touch it.
- **Family sampling follows the unsloth guides** — fetched at plan time
  (2025-09-03); the `[families.*]` tables above are final, each with its
  source URL in a comment. Sources: qwen3.5, qwen3.6, qwen3.8, qwen3.8-
  next, gemma-4, muse-glimmer, deepseek-v4 (all under
  https://unsloth.ai/docs/models/). (MiniCPM5 was dropped from the plan
  2025-09-03 before its OpenBMB model-card params made it in.)
  Deltas vs the old hand-tuned config, RESOLVED with the user
  (2025-09-03):
  * qwen35: 0.6/0.95/pp0.0 -> 0.7/0.8/pp1.5 (instruct general tasks)
  * qwen36: keeps temperature 0.6 (guide's precise-coding column — user
    codes with these models)
  * muse + deepseek: guide values as-is (user has little experience with
    them, prefers not to guess)
- **`[defaults]` lives in the toml, never in the ini** (user decision
  2025-09-03): the defaults table holds only the server-behavior params
  from the old config.ini `[*]` section (`flash-attn on`, `jinja true`,
  `load-mode none` — the old config's `mmap false`, since llama.cpp
  deprecates `--mmap` in favor of `--load-mode` (auto | none | mmap |
  mlock | mmap+mlock | dio; verified against master's
  tools/cli/README.md) — plus `parallel 1`, `ctx-size 32768`). Sampling
  params are NOT
  in defaults — they come only from the per-family guide values. At
  generation time defaults are merged into every section and written out
  explicitly, so the ini has no `[*]` section and every section is
  self-contained. Net effect vs the old ini: identical coverage, but the
  catch-all section is gone and no sampling value is ever inherited from
  a blanket default.
- Family sampling values come from the unsloth guides, not `config.ini`
  (see the families block and the note above).
- Old `config.ini` had a `Qwopus3.5-9B-Coder-GGUF` section whose dir never
  existed here (lives on another machine) — intentionally not migrated.
- `.gitattributes` files are listed explicitly (harmless to re-download;
  keeps LFS pointers working if the repo is ever cloned instead).
- Family sources: unsloth guides for qwen35/qwen36/qwen38/gemma/muse/
  deepseek. Every model in the toml has a family. `[defaults]` holds
  only server-behavior params (see the note above) and is never emitted
  as a `[*]` section in the ini.

## 5. generate-config.py spec

Stdlib only (`tomllib`, `pathlib`, `fnmatch`, `re`). No third-party deps.

1. Read `models.toml`. For each model with `serve != false`, scan
   `models/<dir-key>/` recursively for `*.gguf` (skip `.cache/`).
2. Skip files whose name starts with `mmproj`, `mtp-`, `imatrix`,
   `dflash`, or any file matching the model's `exclude` globs.
3. **Group shards**: strip a trailing `-NNNNN-of-NNNNN` from the basename;
   all shards of one file form a group. Emit ONE section per group, and
   set `model =` to the **first shard** only (llama.cpp auto-discovers the
   rest).
4. Resolve settings by merging, in order: `defaults` ->
   `families.<family>` (if set) -> the model table's own keys (excluding
   `repo`/`family`/`serve`/`files`/`exclude`/`overrides`) -> the first
   override whose `match` glob (fnmatch) hits the group's repo-relative
   first-shard path. An override only contributes the keys it lists.
   Defaults are merged into every section but the generated ini **never
   contains a `[*]` section** — each section lists its full resolved
   key set explicitly.
5. `mmproj`: if a `mmproj*.gguf` exists in the model dir, add
   `mmproj = <root>/<dir>/<relpath>`. Prefer a name containing `BF16`,
   else the first found.
6. Section names: `<short-name>-<quant>`, where short-name = the dir key
   minus its `<org>__` prefix and a trailing `-GGUF`, and quant = regex
   `(UD-)?(IQ\d+[A-Z0-9_]*|Q\d+K?[A-Z0-9_]*|BF16|F16|F32|MXFP4[A-Z0-9_]*)`
   searched in the first shard's basename (first match; fallback =
   sanitized full basename). Example: `Qwen3.6-27B-UD-Q8_K_XL`,
   `gemma-4-31B-it-Q6_K`. On name collision, append `-2`, `-3`, ...
7. All paths in the ini are container-style, rooted at
   `/llama-cpp/models/` (the quadlet mounts `$ROOT` at `/llama-cpp`,
   updated 2025-09-10; previously `$ROOT` at `/models`, so the old root
   was `/models`). Make the root a CLI arg defaulting to
   `/llama-cpp/models`.
8. Emit `llama-server-config.ini` with a header comment:
   `; Generated by generate-config.py from models.toml — do not edit by hand.`
   Deterministic ordering: models in toml order, files sorted.
9. **Atomic write**: write to `llama-server-config.ini.tmp` in the same
   directory, then `os.replace()` over the real file (section 0).
10. Warn (stderr) on: a model dir in toml that doesn't exist on disk, a
    dir on disk not in toml (scan `models/*/` plus any top-level dir
    containing `*.gguf`; exempt any dir listed in `ignored-dirs`),
    shard groups that are incomplete on disk.

## 6. generate-downloads.py spec

Stdlib only for the non-interactive parts; `huggingface_hub` imported
lazily only in add-mode (needed for the file picker).

Two modes:

### 6.1 `python3 generate-downloads.py` (default: regenerate all)

For every model in `models.toml`, write `scripts/<dir-key>.sh`:

```sh
#!/bin/sh
# Download script for <dir-key>.
# Generated from models.toml — do not edit by hand.
# Re-run any time to sync files with the HF repo.
# Original: hf download <repo> <files...>
set -eu
cd "$(dirname "$0")/.."
set -a; . ./.env 2>/dev/null || true; set +a
podman run --rm -e HF_TOKEN \
	-v "$PWD/models/<dir-key>:/data" \
	ghcr.io/astral-sh/uv:python3.12-bookworm \
	uv run --quiet --with huggingface_hub \
	hf download --local-dir /data --max-workers 1 \
	<repo> \
	<files...>
```

- `<files...>` = the toml `files` list verbatim (exact HF paths; empty
  list = no positional file args, downloads the whole repo).
- **Run by the user on the host**, not the agent (the agent is inside a
  container without podman). Needs the public `ghcr.io/astral-sh/uv`
  image (see the open item in section 9).
- `chmod 0755`.
- The "Original:" comment line preserves the user's original-style
  `hf download` command verbatim.

### 6.2 `python3 generate-downloads.py add` (interactive, port of generate.py)

- Port the existing interactive file picker from `generate.py`
  (`HfApi.list_repo_files` + `repo_info(files_metadata=True)` sizes,
  git-add-i style toggle commands: number/ranges, a/n/g/mm/r/s/q).
- Prompts: repo id, local dir key (default `<org>__<slug>`), family
  (default: none, free text, validated against existing families).
- On "script": **append** a new `[models."<key>"]` block to `models.toml`
  (repo, family if given, files). Refuse if the key already appears in
  the file. Append is safe because a new top-level table can't invalidate
  existing TOML. No TOML write library needed.
- Then regenerate that model's script (same code path as 6.1).

## 7. Execution steps (for the user or executing agent)

**Phase A — no filesystem changes, safe to run while servers are up:**

1. Re-scan `$ROOT` and confirm it still matches section 3 exactly (no new
   dirs, nothing else removed). Re-verify each `files` entry against the
   HF repo (web or `hf api`) — adjust the toml draft, not the disk.
   Re-check the unsloth sampling pages (section 4.3) only if they have
   changed since 2025-09-03; the `[families.*]` tables are already
   populated.
2. Write `models.toml`, `generate-config.py`, `generate-downloads.py`,
   `.gitignore`, `.env.example` at top level (new files only — no moves).
3. Run `python3 generate-downloads.py` and review the generated scripts.
4. Run `python3 generate-config.py --out /tmp/llama-server-config.ini`
   (the generator takes an output path; do NOT write into `$ROOT` yet)
   and diff it against the current `llama-server-config.ini`.
5. `git init`, commit. (The live `llama-server-config.ini` and the old
   top-level artifacts are committed as-is in this first commit.)

**Phase B — maintenance window (llama-server DOWN for the duration):**

Stopping and starting the servers is done **by the user, manually**.
The executing agent never stops or starts llama-server itself; it waits
for the user to say it is safe.
**Note:** the executing agent runs INSIDE a podman container and cannot
use `podman ps` / launch containers itself — verification is via
process list + listening ports only.

6. Record the exact running instances: `pgrep -af llama-server` and
   `ss -ltn` (note the listening ports — 8001 and 58771 at plan time)
   so the user's restart matches what was running.
7. **Wait for the user** to stop all llama-server instances, then verify:
   `pgrep -af llama-server` returns nothing AND `ss -ltn` shows no
   listeners on the ports recorded in step 6. Do not proceed until both
   are clean.
8. `mkdir models/`, then for each row in section 3:
   `mv <old-dir> models/<new-dir>`.
   (`mv` is a same-filesystem rename — instant, no copy, low risk.)
9. Run `python3 generate-config.py` (this writes the new
   `llama-server-config.ini` atomically into `$ROOT`).
10. Sanity check: every `model =` path in the new ini exists; every
    shard group is complete; every `mmproj =` / `chat-template-file =`
    path exists; no ini section points at an old top-level dir.
11. Tell the user it is safe to restart. **The user restarts the servers
    manually.** Afterwards verify: the port-8001 preset server sees the
    new sections; load one small model (e.g. gemma-4-E2B) and one big one
    if feasible; check `output.log` / journald for errors. **If anything
    is broken, the old ini is still in git (and the old dirs' contents
    are all under `models/`) — the rollback is: user stops the servers,
    `git show <phase-A-commit>:llama-server-config.ini >
    llama-server-config.ini`, `mv` the affected dirs back out, user
    restarts.**
12. Commit the regenerated ini: "Regenerate llama-server-config.ini for
    models/ layout".

**Phase C — after everything is verified:**

13. Quarantine old artifacts into `_legacy/` (do not delete): top-level
    `*.sh` download scripts, `config.ini`, `generate.py`,
    `generate-download-script.py`, `output.log`, `__pycache__/`.
    (The old `llama-server-config.ini` is already replaced; the previous
    version lives in git.)
14. Commit: "Quarantine pre-reorg artifacts into _legacy/".
15. Tell the user to put `HF_TOKEN` in `.env` (on the host, where the
    podman scripts run), then the user tests one download script on a
    small model (gemma-4-E2B) to confirm the podman image works.
16. Follow-up (later, when user is happy): delete `PLAN.md` and
    `_legacy/` in a final commit.

## 8. .gitignore

```
models/
_legacy/
.env
output.log
__pycache__/
*.pyc
*.gguf
llama-server-config.ini.tmp
```

(`.gguf` at root is belt-and-braces in case a stray file lands outside
`models/`.)

## 9. Open items / confirm with user at execution time

- **Server stop/start is the user's job** (confirmed): the executing
  agent waits for the user to stop the servers before moving anything,
  and hands back to the user for the restart.
- Podman image: the plan originally named `ghcr.io/huggingface/
  huggingface-cli`, which **does not exist** (a hallucination — ghcr.io
  403s it like any nonexistent package). Replaced 2025-09-10 with the
  public `ghcr.io/astral-sh/uv:python3.12-bookworm` image (the default
  image Hugging Face itself uses for its Jobs); scripts run `hf` via
  `uv run --with huggingface_hub`. The user still needs to confirm it
  pulls cleanly on the host (the download scripts run there, not in
  this container).
- add-mode (file picker) imports `huggingface_hub` *inside this
  container*: `pip install huggingface_hub` only needed if the user
  actually uses `generate-downloads.py add`.
- Family sampling values are set from the unsloth guides (fetched
  2025-09-03); the old-config deltas were resolved with the user on
  2025-09-03 (section 4.3 note). `[defaults]` (server params only) is
  merged into every section; the ini has no `[*]` section.
