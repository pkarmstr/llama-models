#!/bin/sh
# Download script for unsloth__Qwen3.6-35B-A3B-GGUF.
# Generated from models.toml — do not edit by hand.
# Re-run any time to sync files with the HF repo.
# Original: hf download unsloth/Qwen3.6-35B-A3B-GGUF Qwen3.6-35B-A3B-MXFP4_MOE.gguf Qwen3.6-35B-A3B-Q8_0.gguf Qwen3.6-35B-A3B-UD-IQ1_M.gguf Qwen3.6-35B-A3B-UD-IQ2_M.gguf Qwen3.6-35B-A3B-UD-IQ2_XXS.gguf Qwen3.6-35B-A3B-UD-IQ3_S.gguf Qwen3.6-35B-A3B-UD-IQ3_XXS.gguf Qwen3.6-35B-A3B-UD-IQ4_NL.gguf Qwen3.6-35B-A3B-UD-IQ4_NL_XL.gguf Qwen3.6-35B-A3B-UD-IQ4_XS.gguf Qwen3.6-35B-A3B-UD-Q2_K_XL.gguf Qwen3.6-35B-A3B-UD-Q3_K_M.gguf Qwen3.6-35B-A3B-UD-Q3_K_S.gguf Qwen3.6-35B-A3B-UD-Q3_K_XL.gguf Qwen3.6-35B-A3B-UD-Q4_K_M.gguf Qwen3.6-35B-A3B-UD-Q4_K_S.gguf Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf Qwen3.6-35B-A3B-UD-Q5_K_M.gguf Qwen3.6-35B-A3B-UD-Q5_K_S.gguf Qwen3.6-35B-A3B-UD-Q5_K_XL.gguf Qwen3.6-35B-A3B-UD-Q6_K.gguf Qwen3.6-35B-A3B-UD-Q6_K_XL.gguf Qwen3.6-35B-A3B-UD-Q8_K_XL.gguf BF16/Qwen3.6-35B-A3B-BF16-00001-of-00002.gguf BF16/Qwen3.6-35B-A3B-BF16-00002-of-00002.gguf imatrix_unsloth.gguf_file mmproj-BF16.gguf mmproj-F16.gguf mmproj-F32.gguf .gitattributes README.md
set -eu
cd "$(dirname "$0")/.."
set -a; . ./.env 2>/dev/null || true; set +a
podman run --rm -e HF_TOKEN \
	-v "$PWD/models/unsloth__Qwen3.6-35B-A3B-GGUF:/data" \
	ghcr.io/astral-sh/uv:python3.12-bookworm \
	uv run --quiet --with huggingface_hub hf download --local-dir /data --max-workers 1 \
	unsloth/Qwen3.6-35B-A3B-GGUF \
	Qwen3.6-35B-A3B-MXFP4_MOE.gguf Qwen3.6-35B-A3B-Q8_0.gguf Qwen3.6-35B-A3B-UD-IQ1_M.gguf Qwen3.6-35B-A3B-UD-IQ2_M.gguf Qwen3.6-35B-A3B-UD-IQ2_XXS.gguf Qwen3.6-35B-A3B-UD-IQ3_S.gguf Qwen3.6-35B-A3B-UD-IQ3_XXS.gguf Qwen3.6-35B-A3B-UD-IQ4_NL.gguf Qwen3.6-35B-A3B-UD-IQ4_NL_XL.gguf Qwen3.6-35B-A3B-UD-IQ4_XS.gguf Qwen3.6-35B-A3B-UD-Q2_K_XL.gguf Qwen3.6-35B-A3B-UD-Q3_K_M.gguf Qwen3.6-35B-A3B-UD-Q3_K_S.gguf Qwen3.6-35B-A3B-UD-Q3_K_XL.gguf Qwen3.6-35B-A3B-UD-Q4_K_M.gguf Qwen3.6-35B-A3B-UD-Q4_K_S.gguf Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf Qwen3.6-35B-A3B-UD-Q5_K_M.gguf Qwen3.6-35B-A3B-UD-Q5_K_S.gguf Qwen3.6-35B-A3B-UD-Q5_K_XL.gguf Qwen3.6-35B-A3B-UD-Q6_K.gguf Qwen3.6-35B-A3B-UD-Q6_K_XL.gguf Qwen3.6-35B-A3B-UD-Q8_K_XL.gguf BF16/Qwen3.6-35B-A3B-BF16-00001-of-00002.gguf BF16/Qwen3.6-35B-A3B-BF16-00002-of-00002.gguf imatrix_unsloth.gguf_file mmproj-BF16.gguf mmproj-F16.gguf mmproj-F32.gguf .gitattributes README.md
