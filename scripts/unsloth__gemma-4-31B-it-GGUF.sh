#!/bin/sh
# Download script for unsloth__gemma-4-31B-it-GGUF.
# Generated from models.toml — do not edit by hand.
# Re-run any time to sync files with the HF repo.
# Original: hf download unsloth/gemma-4-31B-it-GGUF gemma-4-31B-it-IQ4_XS.gguf gemma-4-31B-it-Q6_K.gguf gemma-4-31B-it-UD-Q2_K_XL.gguf gemma-4-31B-it-UD-Q3_K_XL.gguf gemma-4-31B-it-UD-Q4_K_XL.gguf gemma-4-31B-it-UD-Q5_K_XL.gguf gemma-4-31B-it-UD-Q8_K_XL.gguf mmproj-BF16.gguf README.md
set -eu
cd "$(dirname "$0")/.."
set -a; . ./.env 2>/dev/null || true; set +a
podman run --rm -e HF_TOKEN \
	-v "$PWD/models/unsloth__gemma-4-31B-it-GGUF:/data" \
	ghcr.io/astral-sh/uv:python3.12-bookworm \
	uv run --quiet --with huggingface_hub hf download --local-dir /data --max-workers 1 \
	unsloth/gemma-4-31B-it-GGUF \
	gemma-4-31B-it-IQ4_XS.gguf gemma-4-31B-it-Q6_K.gguf gemma-4-31B-it-UD-Q2_K_XL.gguf gemma-4-31B-it-UD-Q3_K_XL.gguf gemma-4-31B-it-UD-Q4_K_XL.gguf gemma-4-31B-it-UD-Q5_K_XL.gguf gemma-4-31B-it-UD-Q8_K_XL.gguf mmproj-BF16.gguf README.md
