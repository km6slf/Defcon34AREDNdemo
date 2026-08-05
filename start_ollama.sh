#!/usr/bin/env bash
mkdir -p /home/bill/logs
export CUDA_VISIBLE_DEVICES=0
export OLLAMA_NUM_GPU=999
export OLLAMA_DEBUG=1

pkill -f "ollama serve" 2>/dev/null || true
nohup /home/bill/bin/ollama serve > /tmp/ollama.log 2>&1 &
echo "Ollama server started with OLLAMA_NUM_GPU=999 (100% Full GPU VRAM Offloading)."
