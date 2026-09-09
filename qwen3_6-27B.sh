#!/bin/zsh

hf download --local-dir /mnt/20tb-hdd/llama-models/qwen3_6-27B --format json --max-workers 1 unsloth/Qwen3.6-27B-GGUF Qwen3.6-27B-UD-Q8_K_XL.gguf Qwen3.6-27B-Q8_0.gguf mmproj-BF16.gguf README.md Qwen3.6-27B-Q6_K.gguf Qwen3.6-27B-UD-Q5_K_XL.gguf &> /mnt/20tb-hdd/llama-models/output.log &!

