#!/bin/bash

hf download --local-dir /mnt/20tb-hdd/llama-models/gemma4-31B \
	--format json --max-workers 1 \
	unsloth/gemma-4-31B-it-GGUF \
	gemma-4-31B-it-UD-Q2_K_XL.gguf gemma-4-31B-it-UD-Q3_K_XL.gguf gemma-4-31B-it-UD-Q4_K_XL.gguf gemma-4-31B-it-UD-Q5_K_XL.gguf gemma-4-31B-it-Q6_K.gguf gemma-4-31B-it-UD-Q8_K_XL.gguf  mmproj-BF16.gguf README.md \
	&> /mnt/20tb-hdd/llama-models/output.log &!

