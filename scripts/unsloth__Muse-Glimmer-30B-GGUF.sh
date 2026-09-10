#!/bin/sh
# Download script for unsloth__Muse-Glimmer-30B-GGUF.
# Generated from models.toml — do not edit by hand.
# Re-run any time to sync files with the HF repo.
# Original: hf download unsloth/Muse-Glimmer-30B-GGUF Muse-Glimmer-30B-Q8_0.gguf Muse-Glimmer-30B-UD-IQ2_M.gguf Muse-Glimmer-30B-UD-IQ2_XS.gguf Muse-Glimmer-30B-UD-IQ2_XXS.gguf Muse-Glimmer-30B-UD-IQ3_M.gguf Muse-Glimmer-30B-UD-IQ3_XXS.gguf Muse-Glimmer-30B-UD-Q2_K_XL.gguf Muse-Glimmer-30B-UD-Q3_K_XL.gguf Muse-Glimmer-30B-UD-Q4_K_XL.gguf Muse-Glimmer-30B-UD-Q5_K_L.gguf Muse-Glimmer-30B-UD-Q5_K_M.gguf Muse-Glimmer-30B-UD-Q5_K_XL.gguf Muse-Glimmer-30B-UD-Q6_K_XL.gguf Muse-Glimmer-30B-UD-Q8_K_XL.gguf BF16/Muse-Glimmer-30B-BF16-00001-of-00002.gguf BF16/Muse-Glimmer-30B-BF16-00002-of-00002.gguf dflash-kquant.gguf mmproj-Muse-Glimmer-30B-BF16.gguf mmproj-Muse-Glimmer-30B-Q8_0.gguf mmproj-kquant.gguf .gitattributes README.md
set -eu
cd "$(dirname "$0")/.."
set -a; . ./.env 2>/dev/null || true; set +a
podman run --rm -e HF_TOKEN \
	-v "$PWD/models/unsloth__Muse-Glimmer-30B-GGUF:/data" \
	ghcr.io/astral-sh/uv:python3.12-bookworm \
	uv run --quiet --with huggingface_hub hf download --local-dir /data --max-workers 1 \
	unsloth/Muse-Glimmer-30B-GGUF \
	Muse-Glimmer-30B-Q8_0.gguf Muse-Glimmer-30B-UD-IQ2_M.gguf Muse-Glimmer-30B-UD-IQ2_XS.gguf Muse-Glimmer-30B-UD-IQ2_XXS.gguf Muse-Glimmer-30B-UD-IQ3_M.gguf Muse-Glimmer-30B-UD-IQ3_XXS.gguf Muse-Glimmer-30B-UD-Q2_K_XL.gguf Muse-Glimmer-30B-UD-Q3_K_XL.gguf Muse-Glimmer-30B-UD-Q4_K_XL.gguf Muse-Glimmer-30B-UD-Q5_K_L.gguf Muse-Glimmer-30B-UD-Q5_K_M.gguf Muse-Glimmer-30B-UD-Q5_K_XL.gguf Muse-Glimmer-30B-UD-Q6_K_XL.gguf Muse-Glimmer-30B-UD-Q8_K_XL.gguf BF16/Muse-Glimmer-30B-BF16-00001-of-00002.gguf BF16/Muse-Glimmer-30B-BF16-00002-of-00002.gguf dflash-kquant.gguf mmproj-Muse-Glimmer-30B-BF16.gguf mmproj-Muse-Glimmer-30B-Q8_0.gguf mmproj-kquant.gguf .gitattributes README.md
