import asyncio
import time
import uuid
from agents.coordinator import debate_round
from _microswarm import EvolutionEngine
from sandbox_env.sandbox import Sandbox
from devices.virtual_device import DeviceFleet, PROFILES
from devices.analyzer import CodeAnalyzer
from server.forge import ToolForge
import os

from server.forge import ToolForge
from server.library import SkillLibrary

async def run_pipeline(task_id: str, task: str, mode: str, state):
    """
    The main orchestration pipeline for a task.
    """
    forge = ToolForge()
    library = SkillLibrary()
    start_time = time.time()
    
    try:
        # 0. Check Skill Library
        cached_code = library.check_library(task)
        if cached_code:
            state.swarm_bus.publish("netrunner.uplink", {"message": "Memory Fetch: Task recognized in Skill Library."})
            state.swarm_bus.publish("architect.complete", {"task": task, "approach": "Retrieved from Skill Library", "subtasks": []})
            state.swarm_bus.publish("engineer.complete", {"code": cached_code, "language": "python"})
            state.swarm_bus.publish("red_team.complete", {"passed": True, "vulnerabilities": [], "summary": "Retrieved from trusted library."})
            state.swarm_bus.publish("task.complete", {"task_id": task_id, "status": "success", "duration": 0.01})
            return

        # 1. Initialize Tool Forge
        forge = ToolForge()
        available_tools = forge.get_available_tools()
        
        if mode == "debate":
            winning_plan = await debate_round(task, state.architect, state.engineer, state.swarm_bus)
        else:
            winning_plan = await state.architect.plan(task, available_tools)
        state.swarm_bus.publish("architect.complete", winning_plan)

        # Red team audit of the plan (prompt injection) could go here

        if mode == "evolve":
            # Generate base code
            generated_code = await state.engineer.generate(winning_plan)
            base_code = generated_code.get("code", "")
            
            # Evolution
            evo_engine = EvolutionEngine()
            # Dummy test cases for now
            test_cases = []
            best_specimen = evo_engine.evolve(5, base_code, test_cases, state.swarm_bus)
            
            final_code = best_specimen.code
            audit_report = await state.red_team.audit(final_code, "python")
            state.swarm_bus.publish("engineer.complete", {"code": final_code})
            state.swarm_bus.publish("red_team.complete", audit_report)

        else: # Standard mode
            generated_code = await state.engineer.generate(winning_plan)
            state.swarm_bus.publish("engineer.complete", generated_code)
            code_to_audit = generated_code.get("code", "")
            
            # Audit and refine loop
            for i in range(2): # Max 2 retries
                audit_report = await state.red_team.audit(code_to_audit, generated_code.get("language", "python"))
                if audit_report.get("passed"):
                    break
                # Refine code if audit fails
                critique = {"issues": [f["issue"] for f in audit_report.get("findings", [])]}
                refined_code_data = await state.engineer.refine(code_to_audit, critique)
                code_to_audit = refined_code_data.get("code", "")
            
            final_code = code_to_audit
            state.swarm_bus.publish("red_team.complete", audit_report)

        # Sandbox execution
        sandbox = Sandbox()
        # Test stubs would come from the engineer's output
        test_stubs = generated_code.get("test_stubs", [])
        execution_result = sandbox.run(final_code, generated_code.get("language", "python"), test_stubs)

        # Smart Analysis of the code footprint
        analysis = CodeAnalyzer.estimate_footprint(final_code)
        
        # Virtual Device Fleet Simulation
        fleet = DeviceFleet()
        
        # Override fleet calculation with actual simulation
        model_size_bytes = int(analysis.get("flash_kb", 100) * 1024)
        peak_activation_bytes = int(analysis.get("ram_kb", 50) * 1024)
        
        # Provide base FLOPS derived from complexity, ensure non-zero
        complexity = analysis.get("complexity", 1)
        if type(complexity) is not int or complexity <= 0:
            complexity = 1
        estimated_flops = complexity * 50000 
        
        raw_report = fleet.evaluate_model(model_size_bytes, estimated_flops, peak_activation_bytes, ["dense", "relu"])
        
        fleet_report = {}
        for name, data in raw_report.items():
            fleet_report[name] = {
                "fits": data.get("compatible", False),
                "latency_ms": data.get("latency_ms", 0.0),
                "power_mw": data.get("power_mw", 0.0),
                "peak_ram_kb": data.get("peak_ram_kb", 0.0),
                "error": data.get("reason")
            }

        state.swarm_bus.publish("fleet.complete", {"fleet_report": fleet_report})

        # 5. Save to Skill Library if successful
        if audit_report.get("passed"):
            library.save_skill(task, final_code)
            state.swarm_bus.publish("netrunner.uplink", {"message": "Memory Persistence: Task archived in Skill Library."})

        # Final result
        result = {
            "task_id": task_id,
            "status": "complete",
            "plan": winning_plan,
            "code": final_code,
            "audit_report": audit_report,
            "test_results": execution_result,
            "fleet_report": fleet_report,
            "timing": {
                "total_ms": (time.time() - start_time) * 1000
            }
        }
        state.swarm_bus.publish("task.complete", result)

    except Exception as e:
        print(f"Pipeline Error: {e}")
        error_payload = {"event": "error", "task_id": task_id, "reason": str(e)}
        state.swarm_bus.publish("error", error_payload)
