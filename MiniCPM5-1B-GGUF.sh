#!/bin/zsh

hf download --local-dir /mnt/20tb-hdd/llama-models/MiniCPM5-1B-GGUF --format json --max-workers 1 Abiray/MiniCPM5-1B-GGUF &> /mnt/20tb-hdd/llama-models/output.log &!
