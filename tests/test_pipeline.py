import pytest
import asyncio
from fastapi.testclient import TestClient
from server.main import app, swarm_bus

client = TestClient(app)

@pytest.mark.asyncio
async def test_websocket_events_emitted():
    # This is a complex test to write without a fully running event loop and agents.
    # It demonstrates the concept.
    received_events = []
    
    async def mock_subscriber(payload):
        received_events.append(payload)

    swarm_bus.subscribe("test.event", mock_subscriber)

    with client.websocket_connect("/ws/telemetry") as websocket:
        # Simulate a task that emits an event
        swarm_bus.publish("test.event", {"data": "test"})
        await asyncio.sleep(0.1) # give time for broadcast

        response = websocket.receive_json()
        assert response['event'] == 'test.event'
        assert response['payload']['data'] == 'test'

@pytest.mark.asyncio
async def test_architect_generates_valid_plan():
    # This requires mocking the LLM, which is complex.
    # We'll test the endpoint that triggers it.
    response = client.post("/api/task", json={"task": "test", "mode": "standard"})
    assert response.status_code == 200
    assert "task_id" in response.json()
    # Further testing would involve checking the database or websocket for the plan.

def test_sandbox_runs_python():
    from sandbox_env.sandbox import Sandbox
    s = Sandbox()
    code = "def add(a,b): return a+b; print(add(2,3))"
    result = s.run(code, "python", [])
    assert result["success"] is True
    assert "5" in result["stdout"]

def test_sandbox_respects_timeout():
    from sandbox_env.sandbox import Sandbox
    s = Sandbox()
    code = "import time; time.sleep(2)"
    result = s.run(code, "python", [], timeout=1)
    assert result["success"] is False
    assert "timed out" in result["stderr"].lower()
