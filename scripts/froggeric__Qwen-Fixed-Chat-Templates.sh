#!/bin/sh
# Download script for froggeric__Qwen-Fixed-Chat-Templates.
# Generated from models.toml — do not edit by hand.
# Re-run any time to sync files with the HF repo.
# Original: hf download froggeric/Qwen-Fixed-Chat-Templates README.md chat_template.jinja chat_template_oneline.txt
set -eu
cd "$(dirname "$0")/.."
set -a; . ./.env 2>/dev/null || true; set +a
podman run --rm -e HF_TOKEN \
	-v "$PWD/models/froggeric__Qwen-Fixed-Chat-Templates:/data" \
	ghcr.io/astral-sh/uv:python3.12-bookworm \
	uv run --quiet --with huggingface_hub hf download --local-dir /data --max-workers 1 \
	froggeric/Qwen-Fixed-Chat-Templates \
	README.md chat_template.jinja chat_template_oneline.txt
