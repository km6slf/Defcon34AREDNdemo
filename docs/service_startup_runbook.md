# 🚀 DEF CON 34 Demo Service Startup Runbook

This runbook provides explicit instructions for the self-hosted terminal RAG agent (`local_agent`) and operators to launch and manage all offline demo services.

---

## 1. 📋 Summary of Service Executables

All startup scripts are located in [`/home/bill/aredn_pirate_demo/`](file:///home/bill/aredn_pirate_demo/):

| Service | Executable / Script | Description |
| :--- | :--- | :--- |
| **Ollama LLM Engine** | `bash /home/bill/aredn_pirate_demo/start_ollama.sh` | Starts local Ollama server on `http://127.0.0.1:11434` with 100% GPU VRAM offloading (`qwen2.5-coder:14b`). Required for `local_agent`. |
| **ComfyUI Server** | `bash /home/bill/aredn_pirate_demo/start_comfyui.sh` | Starts local Stable Diffusion ComfyUI image generator on `http://127.0.0.1:8188`. |
| **Demo Stack Services** | `bash /home/bill/aredn_pirate_demo/start_services.sh` | Starts Kiosk Web Server (port 8000), STT/TTS Orchestrator (`demo_orchestrator.py`), and YOLO Vision Detector (`yolo_detector.py`). |

---

## 2. ⚡ Complete One-Line Startup

To launch the entire demo stack (Ollama, ComfyUI, Web Server, Orchestrator, YOLO):

```bash
bash /home/bill/aredn_pirate_demo/start_ollama.sh && bash /home/bill/aredn_pirate_demo/start_comfyui.sh && bash /home/bill/aredn_pirate_demo/start_services.sh
```

---

## 3. 🔍 How to Verify Running Services

To verify all services are active:

```bash
ps aux | grep -iE "ollama|comfy|orchestrator|yolo|uvicorn" | grep -v grep
```

* **Web UI Subtitles & Interface**: `http://localhost:8000/` or `http://localhost:8080/`
* **Admin Interface**: `http://localhost:8000/admin`
* **Logs Directory**: `/home/bill/logs/` and `/tmp/ollama.log`
