#!/bin/zsh

hf download --local-dir /mnt/20tb-hdd/llama-models/gemma-4-26B-A4B-it-GGUF \
	--format json --max-workers 1 \
	unsloth/gemma-4-26B-A4B-it-GGUF \
	README.md mmproj-BF16.gguf gemma-4-26B-A4B-it-UD-Q8_K_XL.gguf  gemma-4-26B-A4B-it-UD-Q6_K_XL.gguf  gemma-4-26B-A4B-it-UD-Q5_K_XL.gguf  gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf BF16 \
	&> /mnt/20tb-hdd/llama-models/output.log &!
