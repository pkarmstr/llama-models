#!/usr/bin/env python3
"""Generate podman-wrapped download scripts from models.toml.

Usage:
    python3 generate-downloads.py           # regenerate all scripts/
    python3 generate-downloads.py add       # interactive: pick a repo's
                                            # files, append a [models.*]
                                            # block to models.toml, and
                                            # generate its script

The generated scripts are run by the USER ON THE HOST (they need podman
and the public ghcr.io/astral-sh/uv image, which runs `hf` on the fly
via `uv run --with huggingface_hub`); they are never executed by the
generator. See PLAN.md section 6.

Stdlib only, except add-mode, which imports huggingface_hub lazily
(pip install huggingface_hub — only needed for add-mode).
"""

import argparse
import os
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"
# No official HF-CLI container image exists (the ghcr.io/huggingface/
# huggingface-cli name in the original plan was a hallucination).
# ghcr.io/astral-sh/uv is public and is the default image Hugging Face
# itself uses for its Jobs; `uv run` installs huggingface_hub on the fly.
IMAGE = "ghcr.io/astral-sh/uv:python3.12-bookworm"


# ── script generation (shared by both modes) ─────────────────────────

def script_text(key: str, repo: str, files: list[str]) -> str:
    original = "hf download " + repo + (" " + " ".join(files) if files else "")
    lines = [
        "#!/bin/sh",
        f"# Download script for {key}.",
        "# Generated from models.toml — do not edit by hand.",
        "# Re-run any time to sync files with the HF repo.",
        f"# Original: {original}",
        "set -eu",
        'cd "$(dirname "$0")/.."',
        "set -a; . ./.env 2>/dev/null || true; set +a",
        "podman run --rm -e HF_TOKEN \\",
        f'\t-v "$PWD/models/{key}:/data" \\',
        f"\t{IMAGE} \\",
        "\tuv run --quiet --with huggingface_hub "
        "hf download --local-dir /data --max-workers 1 \\",
    ]
    if files:
        lines.append(f"\t{repo} \\")
        lines.append("\t" + " ".join(files))
    else:
        lines.append(f"\t{repo}")
    return "\n".join(lines) + "\n"


def write_script(key: str, repo: str, files: list[str]) -> Path:
    SCRIPTS.mkdir(exist_ok=True)
    path = SCRIPTS / f"{key}.sh"
    path.write_text(script_text(key, repo, files))
    os.chmod(path, 0o755)
    return path


def regenerate_all(data: dict) -> None:
    count = 0
    for key, model in data["models"].items():
        path = write_script(key, model["repo"], model.get("files", []))
        print(f"wrote {path}")
        count += 1
    print(f"{count} script(s) in {SCRIPTS}/")


# ── add-mode (interactive file picker, port of the old generate.py) ──

def fmt_size(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024:
            return f"{n:8.1f} {unit}"
        n /= 1024
    return f"{n:8.1f} PB"


def prompt(prompt_text: str, default: str | None = None) -> str:
    if default is not None:
        prompt_text = f"{prompt_text} [{default}]"
    result = input(prompt_text).strip()
    return result if result else (default if default is not None else "")


def parse_selection(raw: str, count: int) -> set[int]:
    """Parse a selection string like '1,3,5-8' into 1-based indices."""
    indices: set[int] = set()
    for part in raw.replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-", 1)
            for i in range(int(lo), int(hi) + 1):
                if 1 <= i <= count:
                    indices.add(i)
        else:
            i = int(part)
            if 1 <= i <= count:
                indices.add(i)
    return indices


def interactive_pick(repo_id: str, api) -> list[str]:
    """git-add-i style picker. Returns the selected file paths (sorted)."""
    print(f"Fetching file list for {repo_id} ...")
    file_names = api.list_repo_files(repo_id, repo_type="model")
    try:
        repo_info = api.repo_info(repo_id, repo_type="model", files_metadata=True)
        size_map = {f.rfilename: f.size or 0
                    for f in (repo_info.siblings or []) if f.size is not None}
    except Exception:
        size_map = {}
    files_info = [{"name": n, "size": size_map.get(n, 0)} for n in sorted(file_names)]

    selected: set[int] = set()
    while True:
        print()
        print(f" Repo: {repo_id}")
        print(f" Files: {len(files_info)} total, {len(selected)} selected")
        print(" staged")
        print("───────")
        for idx, info in enumerate(files_info, 1):
            marker = "*" if idx in selected else " "
            print(f"  {marker} ({idx}) {info['name']:60s} {fmt_size(info['size'])}")
        print()
        print("Commands:")
        print("  <number>       toggle selection of that file (ranges: 5-8)")
        print("  <a>ll          select all files")
        print("  <n>one         clear all selections")
        print("  <g>guf         select only *.gguf files")
        print("  <mm>proj       select only mmproj* files")
        print("  <r>eadme       toggle README.md")
        print("  <s>cript       generate download script and exit")
        print("  <q>uit         exit without generating")
        print()

        raw = input("main> ").strip().lower()
        if not raw:
            continue
        if raw in ("q", "quit"):
            print("Aborted.")
            sys.exit(0)
        elif raw in ("s", "script"):
            break
        elif raw in ("a", "all"):
            selected = set(range(1, len(files_info) + 1))
        elif raw in ("n", "none"):
            selected.clear()
        elif raw in ("g", "gguf"):
            selected = {i for i, fi in enumerate(files_info, 1)
                        if fi["name"].endswith(".gguf")}
        elif raw in ("mm", "mmproj"):
            selected = {i for i, fi in enumerate(files_info, 1)
                        if fi["name"].startswith("mmproj")}
        elif raw in ("r", "readme"):
            for i, fi in enumerate(files_info, 1):
                if fi["name"].lower() == "readme.md":
                    selected.symmetric_difference_update({i})
                    break
        else:
            try:
                toggled = parse_selection(raw, len(files_info))
            except ValueError:
                print(f"  Unknown command: {raw}")
                continue
            selected.symmetric_difference_update(toggled)

    return [files_info[i - 1]["name"] for i in sorted(selected)]


def append_toml_entry(toml_path: Path, key: str, repo: str,
                      family: str | None, files: list[str]) -> None:
    """Append a new [models."<key>"] block. Safe: a new top-level table
    cannot invalidate existing TOML. Refuses if the key already exists."""
    text = toml_path.read_text()
    if f'models."{key}"' in text:
        sys.exit(f"error: models.\"{key}\" already exists in {toml_path}")
    block = [f'\n[models."{key}"]', f'repo = "{repo}"']
    if family:
        block.append(f'family = "{family}"')
    if files:
        block.append("files = [")
        block.extend(f'\t"{f}",' for f in files)
        block.append("]")
    else:
        block.append("files = []")
    with toml_path.open("a") as f:
        f.write("\n".join(block) + "\n")
    print(f"appended [models.\"{key}\"] to {toml_path}")


def add_mode() -> None:
    try:
        from huggingface_hub import HfApi
    except ImportError:
        sys.exit("error: add-mode needs huggingface_hub "
                 "(pip install huggingface_hub)")

    toml_path = ROOT / "models.toml"
    with open(toml_path, "rb") as f:
        data = tomllib.load(f)

    repo = prompt("Hugging Face repo name (e.g. unsloth/gemma-4-31B-it-GGUF)")
    if not repo:
        sys.exit("No repo name given. Exiting.")
    default_key = repo.replace("/", "__")
    key = prompt("Local directory key (dir under models/)", default=default_key)
    if key in data["models"]:
        sys.exit(f"error: models.\"{key}\" already exists in {toml_path}")

    families = data.get("families", {})
    family = prompt("Family (one of: " + ", ".join(sorted(families)) +
                    "; empty for none)")
    if family and family not in families:
        sys.exit(f"error: unknown family {family!r} (known: {sorted(families)})")

    api = HfApi()
    files = interactive_pick(repo, api)
    if not files:
        print("No files selected. Nothing to do.")
        sys.exit(0)

    append_toml_entry(toml_path, key, repo, family or None, files)
    path = write_script(key, repo, files)
    print(f"wrote {path}")
    print("\nReminder: the model dir models/"
          f"{key} must exist before running the script "
          "(mkdir -p models/" + key + ")")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", nargs="?", default="all",
                    choices=["all", "add"],
                    help="'all' (default) regenerate every script; "
                         "'add' interactive new-model mode")
    args = ap.parse_args()

    with open(ROOT / "models.toml", "rb") as f:
        data = tomllib.load(f)

    if args.mode == "add":
        add_mode()
    else:
        regenerate_all(data)


if __name__ == "__main__":
    main()
