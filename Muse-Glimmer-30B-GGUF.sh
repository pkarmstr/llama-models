#!/bin/zsh

hf download --local-dir /mnt/20tb-hdd/llama-models/Muse-Glimmer-30B-GGUF \
	--format json --max-workers 1 \
	unsloth/Muse-Glimmer-30B-GGUF \
	.gitattributes BF16/Muse-Glimmer-30B-BF16-00001-of-00002.gguf BF16/Muse-Glimmer-30B-BF16-00002-of-00002.gguf Muse-Glimmer-30B-Q8_0.gguf Muse-Glimmer-30B-UD-IQ2_M.gguf Muse-Glimmer-30B-UD-IQ2_XS.gguf Muse-Glimmer-30B-UD-IQ2_XXS.gguf Muse-Glimmer-30B-UD-IQ3_M.gguf Muse-Glimmer-30B-UD-IQ3_XXS.gguf Muse-Glimmer-30B-UD-Q2_K_XL.gguf Muse-Glimmer-30B-UD-Q3_K_XL.gguf Muse-Glimmer-30B-UD-Q4_K_XL.gguf Muse-Glimmer-30B-UD-Q5_K_L.gguf Muse-Glimmer-30B-UD-Q5_K_M.gguf Muse-Glimmer-30B-UD-Q5_K_XL.gguf Muse-Glimmer-30B-UD-Q6_K_XL.gguf Muse-Glimmer-30B-UD-Q8_K_XL.gguf README.md dflash-kquant.gguf mmproj-Muse-Glimmer-30B-BF16.gguf mmproj-Muse-Glimmer-30B-Q8_0.gguf mmproj-kquant.gguf \
	&> /mnt/20tb-hdd/llama-models/output.log &!
