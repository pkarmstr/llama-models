#!/bin/zsh

hf download --local-dir /mnt/20tb-hdd/llama-models/gemma-4-E2B-it-GGUF \
	--format json --max-workers 1 \
	unsloth/gemma-4-E2B-it-GGUF \
	mmproj-BF16.gguf gemma-4-E2B-it-BF16.gguf README.md \
	&> /mnt/20tb-hdd/llama-models/output.log &!
