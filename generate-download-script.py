#!/usr/bin/env python3
"""Generate a zsh download script for Hugging Face repos.

Prompts for a repo name and optionally specific files, then writes
a script matching the style of existing scripts in this directory.
"""

import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_LOG = os.path.join(SCRIPT_DIR, "output.log")


def prompt_input(prompt_text, default=None):
    if default is not None:
        prompt_text = f"{prompt_text} [{default}]"
    result = input(prompt_text).strip()
    return result if result else (default if default is not None else "")


def main():
    print(f"Generating download script in: {SCRIPT_DIR}")
    print()

    # --- Repo name ---
    repo = prompt_input("Hugging Face repo name (e.g. unsloth/gemma-4-31B-it-GGUF)")
    if not repo:
        print("No repo name given. Exiting.")
        sys.exit(1)

    # --- Local directory name ---
    # Derive a sensible default from the repo name
    repo_slug = repo.split("/")[-1]  # last segment of the repo path
    local_dir = prompt_input(
        "Local directory name (where files will be downloaded)",
        default=repo_slug,
    )

    # Always use zsh
    shebang = "#!/bin/zsh"

    # --- Script filename ---
    script_name = f"{local_dir}.sh"
    script_path = os.path.join(SCRIPT_DIR, script_name)

    # --- Specific files ---
    files_input = prompt_input(
        "Specific files to download (comma-separated, or press Enter to download all)",
        default="",
    )

    files = [f.strip() for f in files_input.split(",") if f.strip()] if files_input else []

    # --- Build the command ---
    lines = [shebang, ""]

    # Base command
    cmd_parts = [
        "hf download",
        f"--local-dir {os.path.join(SCRIPT_DIR, local_dir)}",
        "--format json --max-workers 1",
    ]

    # Repo (always on its own line for readability)
    if files:
        cmd_parts.append(repo)
    else:
        cmd_parts.append(repo)

    # Files (if any)
    if files:
        # Put files on their own line for multi-file downloads
        cmd_parts.append(" ".join(files))

    # Redirection and background
    cmd_parts.append(f"&> {OUTPUT_LOG} &!")

    # Join with line continuation for multi-line style
    if len(files) > 1:
        # Multi-line format (like gemma4-31-download.sh)
        lines.append("hf download --local-dir " + SCRIPT_DIR + "/" + local_dir + " \\")
        lines.append("\t--format json --max-workers 1 \\")
        lines.append("\t" + repo + " \\")
        lines.append("\t" + " ".join(files) + " \\")
        lines.append(f"\t&> {OUTPUT_LOG} &!")
    else:
        # Single-line format (like nomic-embed-text-1_5.sh or qwen3_5-9B.sh)
        lines.append(
            "hf download --local-dir "
            + SCRIPT_DIR
            + "/"
            + local_dir
            + " --format json --max-workers 1 "
            + repo
            + (" " + " ".join(files) if files else "")
            + f" &> {OUTPUT_LOG} &!"
        )

    script_content = "\n".join(lines) + "\n"

    # --- Write ---
    with open(script_path, "w") as f:
        f.write(script_content)
    os.chmod(script_path, 0o755)

    print(f"\nScript written to: {script_path}")
    if files:
        print(f"  Repo: {repo}")
        print(f"  Files: {', '.join(files)}")
    else:
        print(f"  Repo: {repo} (will download all files)")
    print(f"  Local dir: {local_dir}")
    print()
    print(f"To run it:  ./{script_name}")


if __name__ == "__main__":
    main()
