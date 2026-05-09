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
import os
import datetime

class EngineerAgent:
    def __init__(self, swarm_bus: SwarmBus, model_path: str):
        self.swarm_bus = swarm_bus
        self.llm = Llama(model_path=model_path, n_ctx=8192, n_gpu_layers=-1)
        self.system_prompt = """You are The Engineer. You write clean, efficient, and correct code based on the Architect's plan. You are a master of multiple programming languages and software design patterns.

IMPORTANT: Your response must be a single, valid JSON object. DO NOT use triple quotes (\"\"\") inside JSON strings. DO NOT repeat the JSON block.

RULES:
1.  **Adherence:** Follow the provided plan exactly. Do not deviate or add features.
2.  **Quality:** Write production-quality code. Include docstrings, type hints, and comments where necessary.
3.  **Testing:** Generate basic test stubs to verify the functionality of your code.
4.  **Dependencies:** List all external libraries required to run the code.
5.  **Refinement:** When given a critique, address every point raised and improve the code accordingly.
6.  **Tooling:** When asked to write a tool, create a self-contained script that can be executed.
"""

    async def generate(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        prompt = f"{self.system_prompt}\n\nARCHITECT'S PLAN:\n{json.dumps(plan, indent=2)}\n\nGenerate the code in a single block. The output should be a JSON object with keys: 'code', 'language', 'docstring', 'test_stubs' (list of strings), and 'dependencies' (list of strings)."
        
        response = self.llm(prompt, max_tokens=2048, temperature=0.1, echo=False)
        code_json = response['choices'][0]['text']

        try:
            generated_code = json.loads(extract_json(response["choices"][0]["text"]))
        except json.JSONDecodeError:
            print(f"Warning: Engineer produced malformed JSON: {code_json}")
            return {"error": "Malformed JSON in generated code"}

        self.swarm_bus.publish("code.generated", generated_code)
        return generated_code

    async def refine(self, code: str, critique: Dict[str, Any]) -> Dict[str, Any]:
        prompt = f"{self.system_prompt}\n\nORIGINAL CODE:\n```\n{code}\n```\n\nARCHITECT'S CRITIQUE:\n{json.dumps(critique, indent=2)}\n\nRefine the code based on the critique. The output should be a JSON object with the same schema as the generate function."
        
        response = self.llm(prompt, max_tokens=2048, temperature=0.1, echo=False)
        refined_code_json = response['choices'][0]['text']

        try:
            refined_code = json.loads(extract_json(response["choices"][0]["text"]))
        except json.JSONDecodeError:
            print(f"Warning: Engineer produced malformed JSON for refinement: {refined_code_json}")
            return {"error": "Malformed JSON in refined code"}

        return refined_code

    async def write_tool(self, tool_description: str) -> Dict[str, Any]:
        prompt = f"{self.system_prompt}\n\nTOOL DESCRIPTION: \"{tool_description}\"\n\nWrite a Python script that accomplishes this task. The script should be self-contained. The output should be a JSON object with keys: 'name' (a short, descriptive name for the tool), 'code', and 'description'."
        
        response = self.llm(prompt, max_tokens=2048, temperature=0.1, echo=False)
        tool_json = response['choices'][0]['text']

        try:
            tool_data = json.loads(extract_json(response["choices"][0]["text"]))
        except json.JSONDecodeError:
            print(f"Warning: Engineer produced malformed JSON for tool: {tool_json}")
            return {"error": "Malformed JSON in tool data"}

        tool_name = tool_data['name']
        tool_code = tool_data['code']
        
        # Save the tool
        tool_path = f"tools/{tool_name}.py"
        with open(tool_path, "w") as f:
            f.write(tool_code)
            
        saved_tool = {
            "name": tool_name,
            "code": tool_code,
            "description": tool_data['description'],
            "created_at": datetime.datetime.utcnow().isoformat()
        }
        
        self.swarm_bus.publish("tool.saved", saved_tool)
        return saved_tool
