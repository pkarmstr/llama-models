#!/bin/sh
# Download script for unsloth__Qwen3.6-35B-A3B-MTP-GGUF.
# Generated from models.toml — do not edit by hand.
# Re-run any time to sync files with the HF repo.
# Original: hf download unsloth/Qwen3.6-35B-A3B-MTP-GGUF Qwen3.6-35B-A3B-UD-Q6_K_XL.gguf Qwen3.6-35B-A3B-UD-Q8_K_XL.gguf BF16/Qwen3.6-35B-A3B-BF16-00001-of-00002.gguf BF16/Qwen3.6-35B-A3B-BF16-00002-of-00002.gguf imatrix_unsloth.gguf_file mmproj-BF16.gguf mmproj-F16.gguf mmproj-F32.gguf README.md
set -eu
cd "$(dirname "$0")/.."
set -a; . ./.env 2>/dev/null || true; set +a
podman run --rm -e HF_TOKEN \
	-v "$PWD/models/unsloth__Qwen3.6-35B-A3B-MTP-GGUF:/data" \
	ghcr.io/astral-sh/uv:python3.12-bookworm \
	uv run --quiet --with huggingface_hub hf download --local-dir /data --max-workers 1 \
	unsloth/Qwen3.6-35B-A3B-MTP-GGUF \
	Qwen3.6-35B-A3B-UD-Q6_K_XL.gguf Qwen3.6-35B-A3B-UD-Q8_K_XL.gguf BF16/Qwen3.6-35B-A3B-BF16-00001-of-00002.gguf BF16/Qwen3.6-35B-A3B-BF16-00002-of-00002.gguf imatrix_unsloth.gguf_file mmproj-BF16.gguf mmproj-F16.gguf mmproj-F32.gguf README.md
