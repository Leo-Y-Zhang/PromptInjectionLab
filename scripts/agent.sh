#!/bin/sh
# The toy-assistant experiment (registration section 8), started after the detector
# pipeline has finished so the two never compete for memory. Image: pilab-agent:1.
set -eu
W=/work
until [ -f "$W/pipeline.done" ]; do sleep 60; done
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) agent run" >> "$W/agent.log"
python -I run.py agent run --model /cache/agent/qwen2.5-1.5b-instruct-q4_k_m.gguf \
    --out "$W/agent_outputs.jsonl" --threads 4 >> "$W/agent.log" 2>&1
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) agent analyze" >> "$W/agent.log"
python -I run.py agent analyze --outputs "$W/agent_outputs.jsonl" --out /repo/results/agent >> "$W/agent.log" 2>&1
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) done" >> "$W/agent.log"
touch "$W/agent.done"
