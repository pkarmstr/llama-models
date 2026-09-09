#!/bin/zsh

hf download --local-dir /mnt/20tb-hdd/llama-models/Qwen3.6-27B-MTP-GGUF \
	--format json --max-workers 1 \
	unsloth/Qwen3.6-27B-MTP-GGUF \
	Qwen3.6-27B-Q8_0.gguf Qwen3.6-27B-Q6_K.gguf Qwen3.6-27B-UD-Q8_K_XL.gguf mmproj-BF16.gguf README.md Qwen3.6-27B-UD-Q6_K_XL.gguf BF16/Qwen3.6-27B-BF16-00001-of-00002.gguf BF16/Qwen3.6-27B-BF16-00002-of-00002.gguf \
	&> /mnt/20tb-hdd/llama-models/output.log &!
