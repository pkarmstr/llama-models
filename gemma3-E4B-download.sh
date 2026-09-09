#!/bin/zsh

hf download --local-dir /mnt/20tb-hdd/llama-models/gemma4-E4B \
	--format json --max-workers 1 \
	unsloth/gemma-4-E4B-it-GGUF \
	mmproj-BF16.gguf gemma-4-E4B-it-BF16.gguf gemma-4-E4B-it-UD-Q8_K_XL.gguf gemma-4-E4B-it-UD-Q2_K_XL.gguf gemma-4-E4B-it-UD-Q4_K_XL.gguf README.md \
	&> /mnt/20tb-hdd/llama-models/output.log &!

