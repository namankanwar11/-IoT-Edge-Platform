import os
import json
from pathlib import Path
import datetime
from .sandbox import Sandbox

class ToolForge:
    def __init__(self, tools_dir="tools"):
        self.tools_dir = Path(tools_dir)
        self.tools_dir.mkdir(exist_ok=True)

    def save_tool(self, name: str, code: str, description: str):
        tool_py_path = self.tools_dir / f"{name}.py"
        tool_json_path = self.tools_dir / f"{name}.json"

        with open(tool_py_path, "w") as f:
            f.write(code)

        manifest = {
            "name": name,
            "description": description,
            "created_at": datetime.datetime.utcnow().isoformat(),
            "last_run": None,
            "run_count": 0,
            "author": "engineer"
        }
        with open(tool_json_path, "w") as f:
            json.dump(manifest, f, indent=2)
        
        return manifest

    def list_tools(self):
        tools = []
        for manifest_path in self.tools_dir.glob("*.json"):
            with open(manifest_path, "r") as f:
                tools.append(json.load(f))
        return tools

    def load_tool(self, name: str):
        manifest_path = self.tools_dir / f"{name}.json"
        if not manifest_path.exists():
            return None
        with open(manifest_path, "r") as f:
            return json.load(f)

    def invoke_tool(self, name: str, args: dict):
        tool_py_path = self.tools_dir / f"{name}.py"
        if not tool_py_path.exists():
            return {"success": False, "stderr": "Tool not found"}

        sandbox = Sandbox()
        with open(tool_py_path, "r") as f:
            code = f.read()
        
        # This is a simplified invocation. A real implementation would
        # need to handle stdin/stdout for args.
        return sandbox.run(code, "python", test_stubs=[], timeout=15)

    def delete_tool(self, name: str):
        tool_py_path = self.tools_dir / f"{name}.py"
        tool_json_path = self.tools_dir / f"{name}.json"
        
        deleted = False
        if tool_py_path.exists():
            os.remove(tool_py_path)
            deleted = True
        if tool_json_path.exists():
            os.remove(tool_json_path)
            deleted = True
        return deleted
