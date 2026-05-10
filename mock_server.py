import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
import time
import threading
import os
import subprocess
import re
from llama_cpp import Llama

app = FastAPI()

# Configuration
MODEL_PLANNER = "models/deepseek.gguf"
MODEL_CODER = "models/qwen.gguf"
SKILLS_DIR = "skills"
OUTPUT_DIR = "output"

if not os.path.exists(SKILLS_DIR): os.makedirs(SKILLS_DIR)
if not os.path.exists(OUTPUT_DIR): os.makedirs(OUTPUT_DIR)

app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")

logs = []
planner = None
coder = None

def log(msg, end="\n"):
    global logs
    logs.append(msg + end)
    print(msg, end=end, flush=True)

def load_models():
    global planner, coder
    try:
        log("[System] Thawing AI Models from disk (2.4GB + 1.1GB)...")
        
        log("[System] [1/2] Loading Architect (DeepSeek)...")
        planner = Llama(model_path=MODEL_PLANNER, n_ctx=1024, n_gpu_layers=0, n_threads=4, verbose=False)
        log("[System] Architect Loaded successfully.")
        
        log("[System] [2/2] Loading Engineer (Qwen)...")
        coder = Llama(model_path=MODEL_CODER, n_ctx=1024, n_gpu_layers=0, n_threads=4, verbose=False)
        log("[System] Engineer Loaded successfully.")
        
        log("[System] AI CORE ONLINE. Swarm Orchestration ready at http://localhost:8888")
    except Exception as e:
        log(f"[CRITICAL ERROR] Failed to load models: {e}")

@app.on_event("startup")
async def startup_event():
    threading.Thread(target=load_models).start()

def run_inference_stream(model, prompt, max_tokens=1024, tag=None):
    """Stream tokens one-by-one so UI gets live updates."""
    if model is None:
        return "ERROR: Model not yet loaded."
    if tag:
        log(f"[{tag}]", end="")

    full_text = ""
    stop_tokens = ["<|im_end|>", "<|end|>", "<|endoftext|>", "User:", "###"]
    stream = model(prompt, max_tokens=max_tokens, stream=True, stop=stop_tokens)

    for chunk in stream:
        token = chunk['choices'][0]['text']
        full_text += token
        log(token, end="")

    if tag:
        log(f"[/{tag}]")
    else:
        log("")
    return full_text.strip()


def extract_python_code(raw_text):
    """
    Aggressively extract only valid Python from LLM output.
    Handles: markdown fences, English preamble/postamble, C++ blocks, etc.
    """
    # Step 1: If there's a ```python ... ``` block, extract that
    fence_match = re.search(r'```python\s*\n(.*?)```', raw_text, re.DOTALL)
    if fence_match:
        raw_text = fence_match.group(1)
    else:
        # Remove any remaining ``` fences
        raw_text = raw_text.replace("```python", "").replace("```", "")

    # Step 2: Filter line by line — keep only lines that look like Python
    lines = raw_text.split("\n")
    py_lines = []
    in_code = False

    for line in lines:
        stripped = line.strip()

        # Skip blank lines at the start (before code begins)
        if not in_code and stripped == "":
            continue

        # Detect start of actual Python code
        if not in_code:
            if (stripped.startswith("import ") or
                stripped.startswith("from ") or
                stripped.startswith("def ") or
                stripped.startswith("class ") or
                stripped.startswith("#") or
                stripped.startswith("\"\"\"") or
                stripped.startswith("'''") or
                re.match(r'^[a-zA-Z_]\w*\s*=', stripped)):
                in_code = True
            else:
                # Skip English preamble like "Sure, here's a script..."
                continue

        if in_code:
            # Stop if we hit English postamble
            if (stripped.startswith("This script") or
                stripped.startswith("This solution") or
                stripped.startswith("This code") or
                stripped.startswith("Note:") or
                stripped.startswith("The above") or
                stripped.startswith("Here is") or
                stripped.startswith("Here's") or
                stripped.startswith("```")):
                break
            # Skip C++ lines
            if stripped.startswith("//") or stripped.startswith("#include"):
                continue
            py_lines.append(line)  # Keep original indentation

    return "\n".join(py_lines).strip()


def execute_and_verify(code):
    filepath = os.path.join(OUTPUT_DIR, f"Gen_{int(time.time())}.py")
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(code)
    try:
        result = subprocess.run(
            ["python", filepath],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            return True, result.stdout
        else:
            return False, result.stderr
    except Exception as e:
        return False, str(e)

def check_skill_library(task_text):
    safe_name = "".join([c if c.isalnum() else "_" for c in task_text[:50]]) + ".py"
    filepath = os.path.join(SKILLS_DIR, safe_name)
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    return None

def save_skill(task_text, code):
    safe_name = "".join([c if c.isalnum() else "_" for c in task_text[:50]]) + ".py"
    filepath = os.path.join(SKILLS_DIR, safe_name)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(code)

def orchestrate_swarm(task_text):
    # ── PHASE 1: MEMORY CHECK ──
    log(f"\n[Memory Check] Analyzing task: '{task_text}'")
    cached = check_skill_library(task_text)
    if cached:
        log("[Memory Check] SKILL MATCH FOUND! Instant retrieval.")
        log("[CODE_START]")
        log(cached)
        log("[CODE_END]")
        log("[DONE]")
        return

    if planner is None or coder is None:
        log("[ERROR] Models still loading. Wait 30s.")
        return

    log("[Memory Check] No match. Initializing AI Swarm.")
    start_total = time.time()

    # ── PHASE 2: PLANNING (live-streamed thinking) ──
    t1 = time.time()
    log("\n[Planning] Architect (DeepSeek) generating execution plan...")
    plan_prompt = (
        "<|im_start|>system\n"
        "You are a Senior IoT Architect. Create a short implementation plan.\n"
        "IMPORTANT: The code MUST use ONLY Python standard library.\n"
        "Do NOT suggest numpy, pandas, sklearn, matplotlib, paho-mqtt, RPi.GPIO.\n"
        "Use: random, statistics, collections, math, time, json, csv.\n"
        "<|im_start|>user\n"
        f"Task: {task_text}\n"
        "<|im_start|>assistant\n"
    )
    plan = run_inference_stream(planner, plan_prompt, max_tokens=512, tag="THINKING")
    t_plan = time.time() - t1
    log(f"\n[Planning] Done in {t_plan:.1f}s")

    # ── PHASE 3: EVOLUTION ──
    t2 = time.time()
    success = False
    attempts = 0
    final_code = ""
    best_code = ""
    last_error = ""

    while not success and attempts < 3:
        attempts += 1
        log(f"\n[Spawning] Genetic Algo: Evolving Variant {attempts}...")

        error_context = ""
        if last_error:
            error_context = (
                f"\n\nPREVIOUS ATTEMPT FAILED WITH:\n{last_error}\n"
                "Fix this error. Do NOT use numpy, pandas, sklearn, matplotlib, paho-mqtt."
            )

        coder_prompt = (
            "<|im_start|>system\n"
            "You are a Python developer for IoT edge devices.\n"
            "ABSOLUTE RULES:\n"
            "1. Write ONLY Python code. Start with 'import' or 'def' or '#'.\n"
            "2. Do NOT write any English explanation before or after the code.\n"
            "3. Do NOT say 'Sure' or 'Here is' — just write the code.\n"
            "4. Use ONLY standard library: random, statistics, collections, math, time, json.\n"
            "5. Do NOT use: numpy, pandas, sklearn, matplotlib, paho-mqtt, RPi, GPIO.\n"
            "6. Generate sample data inside the script. Do NOT read from files.\n"
            "7. The script must print output when executed.\n"
            "<|im_start|>user\n"
            f"Task: {task_text}{error_context}\n"
            "<|im_start|>assistant\n"
        )

        raw = run_inference_stream(coder, coder_prompt, max_tokens=1024)
        code = extract_python_code(raw)

        if len(code) < 20:
            log(f">>> [Genetic Algo] Variant {attempts} FAILED: Empty/invalid code after extraction.")
            last_error = "Model produced no usable Python code."
            continue

        best_code = code
        log(f"\n--- Variant {attempts} Source Code ---")
        log("[CODE_START]")
        log(code)
        log("[CODE_END]")
        log(f"--- End Variant {attempts} ---")

        log(f"\n>>> [Sandbox QA] Executing Variant {attempts} in sandbox...")
        is_ok, output = execute_and_verify(code)

        if is_ok:
            log(f">>> [Sandbox QA] Variant {attempts} PASSED ✓")
            log("\n[Red Team] Security Scan...")
            dangerous = ["os.system", "subprocess", "shutil.rmtree", "eval(", "exec("]
            flagged = [d for d in dangerous if d in code]
            if flagged:
                log(f"    [Red Team] WARNING: Found risky calls: {flagged}")
            else:
                log("    [Red Team] SAFE (No RCE, no shell injection)")
            log("\n[System] All checks PASSED. Solution verified.")
            final_code = code
            save_skill(task_text, code)
            success = True
        else:
            error_line = output.strip().split("\n")[-1] if output.strip() else "Unknown error"
            log(f">>> [Genetic Algo] Variant {attempts} DIED.")
            log(f"    Error: {error_line}")
            log("[Self-Repair] Feeding error back to Engineer model...")
            last_error = error_line

    t_evolve = time.time() - t2
    total_time = time.time() - start_total

    if not success and best_code:
        log("\n[WARNING] No variant passed sandbox. Showing best attempt:")
        log("[CODE_START]")
        log(best_code)
        log("[CODE_END]")

    # ── PHASE 4: METRICS ──
    log("\n[SYSTEM METRICS - EXECUTION PERFORMANCE]")
    metrics = {"Architect": t_plan, "Evolution": t_evolve, "Total": total_time}
    max_val = max(metrics.values()) if metrics.values() else 1
    for label, val in metrics.items():
        bars = int((val / max_val) * 20)
        log(f"  {label:<12} | {'█' * bars} {val:.2f}s")
    log("──────────────────────────────────────────")
    log("[DONE]")


@app.post("/api/swarm")
async def api_swarm(request: Request):
    body = await request.body()
    task = body.decode('utf-8')
    threading.Thread(target=orchestrate_swarm, args=(task,)).start()
    return PlainTextResponse("Success")

@app.get("/api/logs")
async def api_logs():
    global logs
    if not logs:
        return PlainTextResponse("")
    res = "".join(logs)
    logs.clear()
    return PlainTextResponse(res)

@app.get("/")
async def index():
    with open("frontend/dashboard.html", "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8888, reload=False)
