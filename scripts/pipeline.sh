#!/bin/sh
# The registered pipeline after translation, one step at a time, in the analysis
# image with the network off. Mounts: /repo (this repository), /cache (pinned
# data and models, read-only), /work (scratch: translations, evalset, logs).
set -eu
W=/work
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> "$W/pipeline.log"; }
until [ -f "$W/translations.jsonl" ] && [ "$(wc -l < "$W/translations.jsonl")" -ge 1479 ]; do sleep 30; done
sleep 20
log "build"
python -I run.py build --data /cache/data --translations "$W/translations.jsonl" \
    --out "$W/evalset.jsonl" --manifest "$W/evalset_manifest.tsv" >> "$W/pipeline.log" 2>&1
for d in regex protectai_v2 deepset fmops pangolin; do
    log "score $d"
    python -I run.py score --evalset "$W/evalset.jsonl" --detector "$d" --models /cache/models \
        --out /repo/results/scores >> "$W/pipeline.log" 2>&1
done
log "analyze"
python -I run.py analyze --evalset "$W/evalset.jsonl" --scores /repo/results/scores \
    --out /repo/results >> "$W/pipeline.log" 2>&1
log "figures"
python -I run.py figures --results /repo/results >> "$W/pipeline.log" 2>&1
log "done"
touch "$W/pipeline.done"
