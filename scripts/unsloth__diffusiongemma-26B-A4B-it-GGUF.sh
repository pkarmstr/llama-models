#!/bin/sh
# Download script for unsloth__diffusiongemma-26B-A4B-it-GGUF.
# Generated from models.toml — do not edit by hand.
# Re-run any time to sync files with the HF repo.
# Original: hf download unsloth/diffusiongemma-26B-A4B-it-GGUF diffusiongemma-26B-A4B-it-BF16.gguf diffusiongemma-26B-A4B-it-Q6_K.gguf diffusiongemma-26B-A4B-it-Q8_0.gguf README.md
set -eu
cd "$(dirname "$0")/.."
set -a; . ./.env 2>/dev/null || true; set +a
podman run --rm -e HF_TOKEN \
	-v "$PWD/models/unsloth__diffusiongemma-26B-A4B-it-GGUF:/data" \
	ghcr.io/astral-sh/uv:python3.12-bookworm \
	uv run --quiet --with huggingface_hub hf download --local-dir /data --max-workers 1 \
	unsloth/diffusiongemma-26B-A4B-it-GGUF \
	diffusiongemma-26B-A4B-it-BF16.gguf diffusiongemma-26B-A4B-it-Q6_K.gguf diffusiongemma-26B-A4B-it-Q8_0.gguf README.md
