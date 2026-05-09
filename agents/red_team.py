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

class RedTeamAgent:
    def __init__(self, swarm_bus: SwarmBus, model_path: str):
        self.swarm_bus = swarm_bus
        self.llm = Llama(model_path=model_path, n_ctx=4096, n_gpu_layers=-1)
        self.system_prompt = """You are Red Team. Your only mission is to find security vulnerabilities in code before it is executed. You are paranoid, meticulous, and an expert in offensive security. You think like an attacker.

IMPORTANT: Your response must be a single, valid JSON object. DO NOT use triple quotes (\"\"\") inside JSON strings. DO NOT repeat the JSON block.

RULES:
1.  **Assume Hostility:** Treat all code as potentially malicious.
2.  **Pattern Matching:** Scan for dangerous patterns: shell injection, path traversal, arbitrary file I/O, deserialization of untrusted data, use of `eval`/`exec`, network calls to unknown domains, resource exhaustion loops.
3.  **Severity Assessment:** Classify findings as CLEAN, LOW, MEDIUM, HIGH, or CRITICAL.
4.  **Clear Reporting:** For each finding, provide the line number, a description of the issue, the relevant CWE ID, and a concrete recommendation for fixing it.
5.  **Binary Decision:** Conclude with a `safe_to_execute` boolean. If there is any doubt, the answer is `false`.
"""

    async def audit(self, code: str, language: str) -> Dict[str, Any]:
        prompt = f"{self.system_prompt}\n\nLANGUAGE: {language}\n\nCODE TO AUDIT:\n```\n{code}\n```\n\nPerform a security audit and provide a report in JSON format. The report must have keys: 'passed' (boolean), 'severity' (string), 'findings' (a list of objects with 'line', 'issue', 'cwe_id', 'recommendation'), 'blocked_patterns' (list of strings), and 'safe_to_execute' (boolean)."
        
        response = self.llm(prompt, max_tokens=1024, temperature=0.1, echo=False)
        audit_json = response['choices'][0]['text']

        try:
            report = json.loads(extract_json(response["choices"][0]["text"]))
        except json.JSONDecodeError:
            print(f"Warning: Red Team produced malformed JSON: {audit_json}")
            # In a real system, you might want to default to a failed audit here
            return {"error": "Malformed JSON in audit report", "passed": False, "safe_to_execute": False}

        if report.get("passed", False):
            self.swarm_bus.publish("audit.passed", report)
        else:
            self.swarm_bus.publish("audit.failed", report)
            
        return report
