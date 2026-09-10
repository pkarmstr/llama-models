#!/bin/sh
# Download script for unsloth__Qwen3.6-27B-GGUF.
# Generated from models.toml — do not edit by hand.
# Re-run any time to sync files with the HF repo.
# Original: hf download unsloth/Qwen3.6-27B-GGUF Qwen3.6-27B-Q6_K.gguf Qwen3.6-27B-Q8_0.gguf Qwen3.6-27B-UD-Q5_K_XL.gguf Qwen3.6-27B-UD-Q8_K_XL.gguf mmproj-BF16.gguf README.md
set -eu
cd "$(dirname "$0")/.."
set -a; . ./.env 2>/dev/null || true; set +a
podman run --rm -e HF_TOKEN \
	-v "$PWD/models/unsloth__Qwen3.6-27B-GGUF:/data" \
	ghcr.io/astral-sh/uv:python3.12-bookworm \
	uv run --quiet --with huggingface_hub hf download --local-dir /data --max-workers 1 \
	unsloth/Qwen3.6-27B-GGUF \
	Qwen3.6-27B-Q6_K.gguf Qwen3.6-27B-Q8_0.gguf Qwen3.6-27B-UD-Q5_K_XL.gguf Qwen3.6-27B-UD-Q8_K_XL.gguf mmproj-BF16.gguf README.md
