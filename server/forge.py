import os
import importlib.util
import inspect

class ToolForge:
    def __init__(self, tools_dir="tools"):
        self.tools_dir = tools_dir
        if not os.path.exists(self.tools_dir):
            os.makedirs(self.tools_dir)

    def get_available_tools(self):
        """Scan tools/ directory and return a list of tool descriptions."""
        tools = []
        for filename in os.listdir(self.tools_dir):
            if filename.endswith(".py") and not filename.startswith("__"):
                tool_name = filename[:-3]
                description = self._get_tool_description(tool_name)
                tools.append({"name": tool_name, "description": description})
        return tools

    def _get_tool_description(self, tool_name):
        """Extract docstring from the tool file."""
        try:
            path = os.path.join(self.tools_dir, f"{tool_name}.py")
            spec = importlib.util.spec_from_file_location(tool_name, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return inspect.getdoc(module) or "No description available."
        except Exception as e:
            return f"Error loading tool: {str(e)}"

    def save_tool(self, name, code):
        """Save a new tool to the forge."""
        path = os.path.join(self.tools_dir, f"{name}.py")
        with open(path, "w") as f:
            f.write(code)
        return f"Tool '{name}' forged and saved to {path}"
