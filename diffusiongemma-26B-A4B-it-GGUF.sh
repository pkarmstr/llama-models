#!/bin/zsh

hf download --local-dir /mnt/20tb-hdd/llama-models/diffusiongemma-26B-A4B-it-GGUF \
	--format json --max-workers 1 \
	unsloth/diffusiongemma-26B-A4B-it-GGUF \
	README.md diffusiongemma-26B-A4B-it-BF16.gguf diffusiongemma-26B-A4B-it-Q8_0.gguf diffusiongemma-26B-A4B-it-Q6_K.gguf \
	&> /mnt/20tb-hdd/llama-models/output.log &!
