#!/bin/sh
# Download script for unsloth__gemma-4-12b-it-GGUF.
# Generated from models.toml — do not edit by hand.
# Re-run any time to sync files with the HF repo.
# Original: hf download unsloth/gemma-4-12b-it-GGUF gemma-4-12b-it-BF16.gguf gemma-4-12b-it-UD-Q8_K_XL.gguf mmproj-BF16.gguf
set -eu
cd "$(dirname "$0")/.."
set -a; . ./.env 2>/dev/null || true; set +a
podman run --rm -e HF_TOKEN \
	-v "$PWD/models/unsloth__gemma-4-12b-it-GGUF:/data" \
	ghcr.io/astral-sh/uv:python3.12-bookworm \
	uv run --quiet --with huggingface_hub hf download --local-dir /data --max-workers 1 \
	unsloth/gemma-4-12b-it-GGUF \
	gemma-4-12b-it-BF16.gguf gemma-4-12b-it-UD-Q8_K_XL.gguf mmproj-BF16.gguf
