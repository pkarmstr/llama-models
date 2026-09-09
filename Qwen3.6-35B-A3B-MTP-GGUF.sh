#!/bin/zsh

hf download --local-dir /mnt/20tb-hdd/llama-models/Qwen3.6-35B-A3B-MTP-GGUF \
	--format json --max-workers 1 \
	unsloth/Qwen3.6-35B-A3B-MTP-GGUF \
	BF16/Qwen3.6-35B-A3B-BF16-00001-of-00002.gguf BF16/Qwen3.6-35B-A3B-BF16-00002-of-00002.gguf Qwen3.6-35B-A3B-UD-Q6_K_XL.gguf Qwen3.6-35B-A3B-UD-Q8_K_XL.gguf README.md imatrix_unsloth.gguf_file mmproj-BF16.gguf mmproj-F16.gguf mmproj-F32.gguf \
	&> /mnt/20tb-hdd/llama-models/output.log &!
