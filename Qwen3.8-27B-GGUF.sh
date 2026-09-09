#!/bin/zsh

hf download --local-dir /mnt/20tb-hdd/llama-models/Qwen3.8-27B-GGUF \
	--format json --max-workers 1 \
	unsloth/Qwen3.8-27B-GGUF \
	BF16/Qwen3.8-27B-BF16-00001-of-00002.gguf BF16/Qwen3.8-27B-BF16-00002-of-00002.gguf Qwen3.8-27B-Q6_K.gguf Qwen3.8-27B-Q8_0.gguf Qwen3.8-27B-UD-Q4_K_XL.gguf Qwen3.8-27B-UD-Q5_K_XL.gguf Qwen3.8-27B-UD-Q6_K_XL.gguf Qwen3.8-27B-UD-Q8_K_XL.gguf README.md config.json mmproj-BF16.gguf mmproj-F16.gguf \
	&> /mnt/20tb-hdd/llama-models/output.log &!
