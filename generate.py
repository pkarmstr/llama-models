#!/usr/bin/env python3
"""Generate a zsh download script for Hugging Face repos.

Pulls the file list from Hugging Face via the huggingface_hub API and
presents an interactive 'git add -i' style menu for selecting files,
then writes a download script matching the style of existing scripts.
"""

import os
import sys

from huggingface_hub import HfApi

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_LOG = os.path.join(SCRIPT_DIR, "output.log")
api = HfApi()


# ── helpers ──────────────────────────────────────────────────────────

def fmt_size(bytes_: int) -> str:
    """Human-readable file size."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(bytes_) < 1024:
            return f"{bytes_:8.1f} {unit}"
        bytes_ /= 1024
    return f"{bytes_:8.1f} PB"


def prompt_input(prompt_text: str, default=None):
    if default is not None:
        prompt_text = f"{prompt_text} [{default}]"
    result = input(prompt_text).strip()
    return result if result else (default if default is not None else "")


# ── interactive file picker ──────────────────────────────────────────

def print_header(repo_id: str, files_info: list[dict], selected: set[int]):
    """Print the git-add-i style header."""
    total = len(files_info)
    sel = len(selected)
    print()
    print(f" Repo: {repo_id}")
    print(f" Files: {total} total, {sel} selected")
    print()
    print(" staged")
    print("───────")


def print_file_list(files_info: list[dict], selected: set[int]):
    """Print the numbered file list with selection markers."""
    for idx, info in enumerate(files_info, 1):
        marker = "*" if idx in selected else " "
        name = info["name"]
        size = fmt_size(info["size"])
        print(f"  {marker} ({idx}) {name:60s} {size}")

    print()


def parse_selection(raw: str, count: int) -> set[int]:
    """Parse a selection string like '1,3,5-8' into a set of indices."""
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


def interactive_pick(repo_id: str) -> tuple[list[dict], set[int]]:
    """
    Fetch files from HF and present an interactive picker.

    Returns (files_info, selected_indices) where selected_indices is 1-based.
    """
    print(f"Fetching file list for {repo_id} ...")
    try:
        file_names = api.list_repo_files(repo_id, repo_type="model")
    except Exception as e:
        print(f"Error fetching repo files: {e}")
        sys.exit(1)

    # Try to grab sizes via repo_info (includes file metadata)
    try:
        repo_info = api.repo_info(repo_id, repo_type="model", files_metadata=True)
        size_map = {
            f.rfilename: f.size or 0
            for f in (repo_info.siblings or [])
            if f.size is not None
        }
    except Exception:
        size_map = {}

    files_info = [
        {"name": name, "size": size_map.get(name, 0)}
        for name in sorted(file_names)
    ]

    selected: set[int] = set()

    # Main loop
    while True:
        print_header(repo_id, files_info, selected)
        print_file_list(files_info, selected)

        print("Commands:")
        print("  <number>       toggle selection of that file")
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

        if raw == "q" or raw == "quit":
            print("Aborted.")
            sys.exit(0)
        elif raw == "s" or raw == "script":
            return files_info, selected
        elif raw == "a" or raw == "all":
            selected = set(range(1, len(files_info) + 1))
        elif raw == "n" or raw == "none":
            selected.clear()
        elif raw == "g" or raw == "gguf":
            selected = {
                i for i, fi in enumerate(files_info, 1)
                if fi["name"].endswith(".gguf")
            }
        elif raw == "mm" or raw == "mmproj":
            selected = {
                i for i, fi in enumerate(files_info, 1)
                if fi["name"].startswith("mmproj")
            }
        elif raw == "r" or raw == "readme":
            for i, fi in enumerate(files_info, 1):
                if fi["name"].lower() == "readme.md":
                    if i in selected:
                        selected.discard(i)
                    else:
                        selected.add(i)
                    break
        else:
            # Treat as file index / range
            try:
                toggled = parse_selection(raw, len(files_info))
                for idx in toggled:
                    if idx in selected:
                        selected.discard(idx)
                    else:
                        selected.add(idx)
            except ValueError:
                print(f"  Unknown command: {raw}")


# ── script generation ────────────────────────────────────────────────

def generate_script(
    repo: str,
    local_dir: str,
    files_info: list[dict],
    selected: set[int],
):
    """Write the download shell script."""
    chosen = [files_info[i - 1]["name"] for i in sorted(selected)]
    if not chosen:
        print("No files selected. Nothing to do.")
        sys.exit(0)

    script_name = f"{local_dir}.sh"
    script_path = os.path.join(SCRIPT_DIR, script_name)

    shebang = "#!/bin/zsh"
    lines = [shebang, ""]

    if len(chosen) > 1:
        # Multi-line format
        lines.append(
            "hf download --local-dir "
            + SCRIPT_DIR
            + "/"
            + local_dir
            + " \\"
        )
        lines.append("\t--format json --max-workers 1 \\")
        lines.append("\t" + repo + " \\")
        lines.append("\t" + " ".join(chosen) + " \\")
        lines.append(f"\t&> {OUTPUT_LOG} &!")
    else:
        # Single-line format
        lines.append(
            "hf download --local-dir "
            + SCRIPT_DIR
            + "/"
            + local_dir
            + " --format json --max-workers 1 "
            + repo
            + " "
            + " ".join(chosen)
            + f" &> {OUTPUT_LOG} &!"
        )

    script_content = "\n".join(lines) + "\n"

    with open(script_path, "w") as f:
        f.write(script_content)
    os.chmod(script_path, 0o755)

    print(f"\nScript written to: {script_path}")
    print(f"  Repo: {repo}")
    print(f"  Files ({len(chosen)}): {', '.join(chosen)}")
    print(f"  Local dir: {local_dir}")
    print(f"\nTo run it:  ./{script_name}")


# ── main ─────────────────────────────────────────────────────────────

def main():
    print(f"Generating download script in: {SCRIPT_DIR}")
    print()

    # Repo name
    repo = prompt_input(
        "Hugging Face repo name (e.g. unsloth/gemma-4-31B-it-GGUF)"
    )
    if not repo:
        print("No repo name given. Exiting.")
        sys.exit(1)

    # Local directory name
    repo_slug = repo.split("/")[-1]
    local_dir = prompt_input(
        "Local directory name (where files will be downloaded)",
        default=repo_slug,
    )

    # Interactive file picker
    files_info, selected = interactive_pick(repo)

    # Generate the script
    generate_script(repo, local_dir, files_info, selected)


if __name__ == "__main__":
    main()
