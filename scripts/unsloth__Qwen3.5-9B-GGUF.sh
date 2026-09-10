#!/bin/sh
# Download script for unsloth__Qwen3.5-9B-GGUF.
# Generated from models.toml — do not edit by hand.
# Re-run any time to sync files with the HF repo.
# Original: hf download unsloth/Qwen3.5-9B-GGUF Qwen3.5-9B-BF16.gguf Qwen3.5-9B-UD-Q8_K_XL.gguf mmproj-BF16.gguf .gitattributes README.md
set -eu
cd "$(dirname "$0")/.."
set -a; . ./.env 2>/dev/null || true; set +a
podman run --rm -e HF_TOKEN \
	-v "$PWD/models/unsloth__Qwen3.5-9B-GGUF:/data" \
	ghcr.io/astral-sh/uv:python3.12-bookworm \
	uv run --quiet --with huggingface_hub hf download --local-dir /data --max-workers 1 \
	unsloth/Qwen3.5-9B-GGUF \
	Qwen3.5-9B-BF16.gguf Qwen3.5-9B-UD-Q8_K_XL.gguf mmproj-BF16.gguf .gitattributes README.md
