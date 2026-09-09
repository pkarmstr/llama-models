#!/bin/bash

hf download \
	--local-dir /mnt/20tb-hdd/llama-models/qwen3_5-9B \
	--max-workers 1 \
	unsloth/Qwen3.5-9B-GGUF \
	Qwen3.5-9B-UD-Q8_K_XL.gguf mmproj-BF16.gguf Qwen3.5-9B-BF16.gguf README.md \
	| tee /mnt/20tb-hdd/llama-models/output.log

