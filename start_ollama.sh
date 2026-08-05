#!/usr/bin/env bash
mkdir -p /home/bill/logs
export CUDA_VISIBLE_DEVICES=0
export OLLAMA_RUNNERS_DIR=/home/bill/bin/lib/ollama
export LD_LIBRARY_PATH=/home/bill/bin/lib/ollama/cuda_v12:/home/bill/bin/lib/ollama:/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
export OLLAMA_DEBUG=1

pkill -9 -f "ollama serve" 2>/dev/null || true
sleep 1
nohup /home/bill/bin/ollama serve > /tmp/ollama.log 2>&1 &
echo "Ollama server started with CUDA runners & library path exports (100% Full GPU VRAM Offloading)."
