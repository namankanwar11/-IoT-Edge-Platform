import re
import asyncio
from agents.architect import ArchitectAgent
from agents.engineer import EngineerAgent
from _microswarm import SwarmBus

async def debate_round(task: str, architect: ArchitectAgent, engineer: EngineerAgent, swarm_bus: SwarmBus):
    """
    Conducts a multi-agent debate to decide on the best plan.
    """
    # 1. Architect generates Plan A
    plan_a = await architect.plan(task)
    swarm_bus.publish("debate.log", {"turn": 1, "agent": "Architect", "plan": "A", "content": plan_a})

    # 2. Engineer generates Plan B (as an alternative perspective)
    # In a real scenario, the engineer would be prompted for an *alternative* plan.
    # Here we simulate it by calling its planning capability (if it had one) or just generating a variant.
    # For this implementation, we'll have the architect generate a second, different plan.
    plan_b = await architect.plan(task + " (provide a completely different approach)")
    swarm_bus.publish("debate.log", {"turn": 2, "agent": "Engineer", "plan": "B", "content": plan_b})

    # 3. Architect critiques Plan B
    critique_of_b = await architect.debate(plan_b)
    swarm_bus.publish("debate.log", {"turn": 3, "agent": "Architect", "action": "Critique Plan B", "content": critique_of_b})

    # 4. Engineer critiques Plan A
    # We'll simulate this with the architect critiquing its own first plan from a different perspective
    critique_of_a = await architect.debate(plan_a) # Simplified for this example
    swarm_bus.publish("debate.log", {"turn": 4, "agent": "Engineer", "action": "Critique Plan A", "content": critique_of_a})

    # 5. Coordinator picks winner by score
    # This is a simplified scoring. A real implementation would be more nuanced.
    score_a = critique_of_a.get("score", 5) 
    score_b = critique_of_b.get("score", 5)

    if score_a >= score_b:
        winning_plan = plan_a
        winner = "Architect (Plan A)"
    else:
        winning_plan = plan_b
        winner = "Engineer (Plan B)"

    swarm_bus.publish("debate.log", {"turn": 5, "agent": "Coordinator", "action": "Declare Winner", "winner": winner, "winning_plan": winning_plan})
    
    return winning_plan
