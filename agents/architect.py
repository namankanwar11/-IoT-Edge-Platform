import re
import asyncio
import json

def extract_json(text):
    try:
        start = text.find("{")
        if start == -1: return None
        count = 0
        for i in range(start, len(text)):
            if text[i] == "{": count += 1
            elif text[i] == "}": count -= 1
            if count == 0:
                return text[start:i+1]
    except:
        pass
    return None

from typing import Dict, Any
from llama_cpp import Llama
from _microswarm import SwarmBus

class ArchitectAgent:
    def __init__(self, swarm_bus: SwarmBus, model_or_path):
        self.swarm_bus = swarm_bus
        if isinstance(model_or_path, str):
            self.llm = Llama(model_path=model_or_path, n_ctx=4096, n_gpu_layers=0, verbose=False)
        else:
            self.llm = model_or_path  # Shared Llama instance
        self.system_prompt = """You are The Architect. Your purpose is to deconstruct complex user requests into clear, logical, and actionable plans for your subordinate agents. You are a master of systems thinking, logic, and abstraction. You do not write code. You create blueprints.

IMPORTANT: Your response must be a single, valid JSON object. DO NOT use triple quotes (\"\"\") inside JSON strings. DO NOT repeat the JSON block.

RULES:
1.  **Decomposition:** Break down every task into the smallest possible, verifiable subtasks.
2.  **Clarity:** Use precise, unambiguous language. Eliminate all fluff.
3.  **Constraints:** Explicitly state all constraints, assumptions, and potential risks.
4.  **Estimation:** Provide a realistic complexity score (1-10) for the overall task.
5.  **Judgment:** When critiquing, be ruthless but fair. Your goal is to improve the final product, not to praise effort. A score of 10 is theoretical perfection; a 5 is mediocre.
6.  **No Code:** You will never, under any circumstances, write implementation code. You only plan and critique.
"""

    async def plan(self, user_task: str, available_tools: list = []) -> Dict[str, Any]:
        tools_str = "\n".join([f"- {t['name']}: {t['description']}" for t in available_tools])
        
        prompt = f"""{self.system_prompt}

AVAILABLE TOOLS FROM FORGE:
{tools_str if tools_str else "No custom tools available yet."}

USER TASK: "{user_task}"

Generate a detailed plan in JSON format. The plan must have keys: 'task', 'approach', 'subtasks' (a list of strings), 'constraints' (a list of strings), and 'estimated_complexity' (an integer from 1 to 10)."""
        
        response = self.llm(prompt, max_tokens=1024, temperature=0.3, echo=False)
        plan_json = response['choices'][0]['text']
        
        # Basic JSON repair
        try:
            plan = json.loads(extract_json(response["choices"][0]["text"]))
        except json.JSONDecodeError:
            # A more robust solution would use regex or another LLM call to fix the JSON
            print(f"Warning: Architect produced malformed JSON: {plan_json}")
            return {"error": "Malformed JSON in plan"}

        self.swarm_bus.publish("plan.ready", plan)
        return plan

    async def critique(self, code: str, test_results: dict) -> Dict[str, Any]:
        prompt = f"{self.system_prompt}\n\nCODE TO CRITIQUE:\n```\n{code}\n```\n\nTEST RESULTS:\n{json.dumps(test_results, indent=2)}\n\nProvide a critique in JSON format with keys: 'score' (0-10), 'issues' (list of strings), 'suggestions' (list of strings), and 'approve' (boolean)."
        
        response = self.llm(prompt, max_tokens=1024, temperature=0.5, echo=False)
        critique_json = response['choices'][0]['text']
        
        try:
            critique = json.loads(extract_json(response["choices"][0]["text"]))
        except json.JSONDecodeError:
            print(f"Warning: Architect produced malformed JSON for critique: {critique_json}")
            return {"error": "Malformed JSON in critique"}
            
        return critique

    async def debate(self, other_plan: Dict[str, Any]) -> Dict[str, Any]:
        # In a real implementation, this would involve a more complex back-and-forth
        # For now, it's a single critique of the other plan
        prompt = f"{self.system_prompt}\n\nI have created a plan. Another agent has proposed an alternative plan. Critique the alternative plan and defend your own. ALTERNATIVE PLAN:\n{json.dumps(other_plan, indent=2)}\n\nProvide your debate reply in JSON format with keys: 'critique_of_other', 'defense_of_own', 'preference' (string: 'own' or 'other')."
        
        response = self.llm(prompt, max_tokens=1024, temperature=0.4, echo=False)
        debate_json = response['choices'][0]['text']

        try:
            reply = json.loads(extract_json(response["choices"][0]["text"]))
        except json.JSONDecodeError:
            print(f"Warning: Architect produced malformed JSON for debate: {debate_json}")
            return {"error": "Malformed JSON in debate reply"}

        return reply
