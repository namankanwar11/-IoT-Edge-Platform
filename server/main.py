from fastapi import FastAPI, WebSocket, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
import asyncio
import json
from contextlib import asynccontextmanager
import uuid
from pathlib import Path

from server.ws_manager import ConnectionManager
from server.pipeline import run_pipeline
from _microswarm import SwarmBus
from agents.architect import ArchitectAgent
from agents.engineer import EngineerAgent
from agents.red_team import RedTeamAgent
from agents.netrunner import NetrunnerAgent
from db.memory_manager import MemoryManager

# Dummy config for now
config = {
    "models": {
        "architect": {"path": "models/qwen.gguf"},
        "engineer": {"path": "models/qwen.gguf"},
        "red_team": {"path": "models/qwen.gguf"},
    },
    "database": {"path": "db/memory.db"}
}

swarm_bus = SwarmBus()
ws_manager = ConnectionManager()
memory_manager = MemoryManager(db_path=config["database"]["path"])

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("MICRO-SWARM: Initializing...")
    app.state.swarm_bus = swarm_bus
    app.state.architect = ArchitectAgent(swarm_bus, config["models"]["architect"]["path"])
    app.state.engineer = EngineerAgent(swarm_bus, config["models"]["engineer"]["path"])
    app.state.red_team = RedTeamAgent(swarm_bus, config["models"]["red_team"]["path"])
    app.state.netrunner = NetrunnerAgent(swarm_bus, config["database"]["path"])
    
    await memory_manager.init_db()

    async def broadcast_swarm_events(payload):
        await ws_manager.broadcast(payload)

    swarm_bus.subscribe("plan.ready", lambda p: asyncio.create_task(broadcast_swarm_events({"event": "plan.ready", "payload": p})))
    swarm_bus.subscribe("code.generated", lambda p: asyncio.create_task(broadcast_swarm_events({"event": "code.generated", "payload": p})))
    swarm_bus.subscribe("audit.passed", lambda p: asyncio.create_task(broadcast_swarm_events({"event": "audit.passed", "payload": p})))
    swarm_bus.subscribe("audit.failed", lambda p: asyncio.create_task(broadcast_swarm_events({"event": "audit.failed", "payload": p})))
    swarm_bus.subscribe("evolution.tick", lambda p: asyncio.create_task(broadcast_swarm_events({"event": "evolution.tick", "payload": p})))
    swarm_bus.subscribe("task.complete", lambda p: asyncio.create_task(broadcast_swarm_events({"event": "task.complete", "payload": p})))
    swarm_bus.subscribe("debate.log", lambda p: asyncio.create_task(broadcast_swarm_events({"event": "debate.log", "payload": p})))
    swarm_bus.subscribe("netrunner.result", lambda p: asyncio.create_task(broadcast_swarm_events({"event": "netrunner.result", "payload": p})))
    
    print("MICRO-SWARM: Online.")
    yield
    # Shutdown
    print("MICRO-SWARM: Shutting down.")


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/task")
async def create_task(request: dict):
    task_id = str(uuid.uuid4())
    task = request.get("task")
    mode = request.get("mode", "standard")
    
    asyncio.create_task(run_pipeline(task_id, task, mode, app.state))
    
    return {"task_id": task_id, "status": "queued"}

@app.get("/api/task/{task_id}")
async def get_task(task_id: str):
    task_data = await memory_manager.get_task(task_id)
    if task_data:
        return task_data
    return {"error": "Task not found"}, 404

@app.get("/api/tools")
async def list_tools():
    # Placeholder
    return []

@app.post("/api/tools/invoke")
async def invoke_tool(request: dict):
    # Placeholder
    return {"error": "Not implemented"}, 501

@app.get("/api/history")
async def get_history():
    history = await memory_manager.get_history(limit=50)
    return history

@app.delete("/api/history/{task_id}")
async def delete_history(task_id: str):
    await memory_manager.delete_task(task_id)
    return {"status": "deleted"}

@app.websocket("/ws/telemetry")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        # Send initial state
        await websocket.send_json({"event": "connection.established", "state": "ready"})
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except Exception as e:
        print(f"WebSocket Error: {e}")
    finally:
        ws_manager.disconnect(websocket)


frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
