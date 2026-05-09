# MICRO-SWARM v3.7 Omega — IoT Edge AI Orchestration Platform

A real-time, AI-driven IoT simulation engine that uses local LLM models (DeepSeek + Qwen) to autonomously generate, test, audit, and deploy Python scripts for IoT edge devices.

![Status](https://img.shields.io/badge/Status-Active-brightgreen) ![Python](https://img.shields.io/badge/Python-3.10+-blue) ![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 🧠 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  MICRO-SWARM ENGINE                     │
├──────────┬──────────┬───────────┬──────────┬────────────┤
│ Planning │ Genetic  │ Sandbox   │ Red Team │ Skill      │
│ (DeepSk) │ Spawning │ QA Test   │ Audit    │ Cache/RAG  │
│          │ (Qwen)   │ (subprocess)│         │ (skills/)  │
└──────────┴──────────┴───────────┴──────────┴────────────┘
         ▲                                      │
         │          FastAPI REST API            │
         └──────────────────────────────────────┘
                        ▲
                        │  WebSocket/Polling
                        ▼
              ┌──────────────────┐
              │  Matrix Dashboard │
              │  (HTML/JS/Canvas) │
              └──────────────────┘
```

## ✨ Features

- **Evolutionary Code Generation** — Spawns up to 3 code variants, tests each in a sandboxed subprocess, and self-repairs failures by feeding errors back into the LLM
- **Live AI Thinking Panel** — Watch the Architect model's implementation plan stream token-by-token in real-time
- **Dynamic Canvas Simulator** — Device-specific circuit topology visualization (Sensor, Wearable, Camera, Industrial MCU, Gateway)
- **Edge Fleet Compatibility** — Dynamically calculates RAM/latency/power for NANO, MICRO, EDGE, and GATEWAY profiles based on actual generated code
- **Skill Library (RAG)** — Caches successful solutions for instant retrieval on repeated tasks
- **Red Team Security Audit** — Scans generated code for dangerous syscalls (os.system, subprocess, eval, exec)
- **Performance Metrics** — ASCII bar chart showing Architect/Evolution/Total execution times

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- GGUF model files (place in `models/` directory):
  - `deepseek.gguf` — Architect/Planner model
  - `qwen.gguf` — Coder/Engineer model

### Installation

```bash
pip install fastapi uvicorn llama-cpp-python
```

### Run

```bash
cd micro-swarm
python mock_server.py
```

Open `http://localhost:8888` in your browser.

## 📁 Project Structure

```
micro-swarm/
├── mock_server.py          # Main orchestrator (FastAPI + LLM pipeline)
├── frontend/
│   ├── dashboard.html      # Matrix-themed UI
│   └── dashboard.js        # Canvas simulator + real-time polling
├── core/
│   ├── main.cpp            # Native C++ orchestrator (WIP)
│   ├── SwarmOrchestrator.cpp/h
│   ├── LLMEngine.cpp       # llama.cpp integration
│   ├── Logger.h
│   └── CMakeLists.txt
├── models/                 # GGUF model files (not tracked)
├── skills/                 # Cached solutions (auto-generated)
├── output/                 # Generated script variants
└── devices/
    └── virtual_device.py   # Virtual IoT device simulator
```

## 🎯 Usage

1. Select a **Target IoT Environment** (Smart Sensor, Wearable, Camera, Industrial MCU, Gateway)
2. Choose a **Hardware Profile** (NANO 64KB → GATEWAY 16MB)
3. Type your IoT task in the **Command Uplink**
4. Click **DEPLOY TO SWARM**
5. Watch the AI think, code, test, and deploy in real-time

### Example Prompts
- `Write a Python script to detect temperature anomalies from a sensor using a moving average window`
- `Write a script that monitors a humidity sensor and triggers a fan if humidity exceeds 80%`
- `Write a Python script for a Smart Sensor that calculates the EMA of a temperature stream`

## 🛠 Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | FastAPI + Uvicorn |
| AI Models | llama-cpp-python (GGUF) |
| Frontend | Vanilla HTML/JS/Canvas |
| Native (WIP) | C++ with llama.cpp + httplib |

## 📄 License

MIT License — See [LICENSE](LICENSE) for details.
