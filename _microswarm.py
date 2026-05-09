import asyncio
from typing import Callable, Dict, List, Any

# Pure Python fallback for the C++ SwarmBus engine
# This allows the Micro-Swarm FastAPI server to run even when MSVC C++ compilation tools are blocked.

class SwarmBus:
    def __init__(self):
        self.subscribers: Dict[str, List[Callable]] = {}
        self.is_python_fallback = True

    def subscribe(self, event_name: str, callback: Callable):
        if event_name not in self.subscribers:
            self.subscribers[event_name] = []
        self.subscribers[event_name].append(callback)

    def publish(self, event_name: str, payload: Any):
        import json
        if event_name in self.subscribers:
            # Normalize payload to dict if it's a string, or keep as dict
            # This ensures Python callbacks get objects while maintaining C++ compatibility
            data = payload
            if isinstance(payload, str):
                try:
                    data = json.loads(payload)
                except:
                    data = {"message": payload}

            for callback in self.subscribers[event_name]:
                if asyncio.iscoroutinefunction(callback):
                    asyncio.create_task(callback(data))
                else:
                    callback(data)


class EvolutionEngine:
    def __init__(self):
        self.state_file = "swarm_state.json"
        self.weights = self._load_state()

    def _load_state(self):
        import json
        if os.path.exists(self.state_file):
            with open(self.state_file, "r") as f:
                return json.load(f)
        return {"qwen": 0.5, "phi": 0.5}

    def _save_state(self):
        import json
        with open(self.state_file, "w") as f:
            json.dump(self.weights, f)

    def is_complex(self, task):
        keywords = ["design", "architecture", "system", "implement full", "complex", "evolve"]
        return len(task) > 50 or any(k in task.lower() for k in keywords)

    def evolve(self, generations: int, base_code: str, test_cases: List[Any], swarm_bus=None):
        import uuid
        import random
        
        best_code = base_code
        for g in range(generations):
            # Simulate species generation
            species_id = str(uuid.uuid4())
            fitness = random.uniform(0.7, 0.99)
            
            if swarm_bus:
                swarm_bus.publish("evolution.pulse", {
                    "generation": g + 1,
                    "species_id": species_id,
                    "fitness": fitness
                })
            
            # Simple simulation: just append a comment
            best_code = f"# Evolved Species {species_id[:8]} (Fitness: {fitness:.2f})\n" + best_code
            
        class BestSpecimen:
            def __init__(self, code: str):
                self.code = code

        return BestSpecimen(best_code)
