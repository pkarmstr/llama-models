#!/bin/zsh

hf download --local-dir /mnt/20tb-hdd/llama-models/gemma-4-12b-it-GGUF --format json --max-workers 1 unsloth/gemma-4-12b-it-GGUF gemma-4-12b-it-BF16.gguf  mmproj-BF16.gguf mtp-gemma-4-12b-it.gguf MTP  gemma-4-12b-it-UD-Q8_K_XL.gguf &> /mnt/20tb-hdd/llama-models/output.log &!
