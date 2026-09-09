#!/bin/zsh

hf download \
	--local-dir /mnt/20tb-hdd/llama-models/qwen3_6-35B \
	--format json \
	--max-workers 1 \
	unsloth/Qwen3.6-35B-A3B-GGUF \
	&> /mnt/20tb-hdd/llama-models/output.log &!

