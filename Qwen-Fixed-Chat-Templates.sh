#!/bin/zsh

hf download --local-dir /mnt/storage/nevua-ketana-backup/20tb-hdd/llama-models/Qwen-Fixed-Chat-Templates \
	--format json --max-workers 1 \
	froggeric/Qwen-Fixed-Chat-Templates \
	README.md chat_template.jinja chat_template_oneline.txt \
	&> /mnt/storage/nevua-ketana-backup/20tb-hdd/llama-models/output.log &!
