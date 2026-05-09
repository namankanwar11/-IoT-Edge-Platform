import subprocess
import tempfile
import os
from pathlib import Path
import json

try:
    import resource
except ImportError:
    resource = None

class Sandbox:
    def run(self, code: str, language: str, test_stubs: list[str], timeout: int = 10):
        if language == "python":
            return self.run_python(code, test_stubs, timeout)
        elif language == "javascript":
            return self.run_javascript(code, test_stubs, timeout)
        elif language == "bash":
            return self.run_bash(code, timeout)
        else:
            return {"success": False, "stderr": "Unsupported language", "exit_code": -1}

    def _set_limits(self, memory_mb: int):
        # This is for Linux/macOS. Windows would use Job Objects.
        if os.name != 'nt' and resource is not None:
            memory_bytes = memory_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))

    def run_python(self, code, tests, timeout):
        # RestrictedPython should be used here for real security
        full_code = code + "\n\n" + "\n".join(tests)
        temp_file = self._write_temp(full_code, ".py")
        
        try:
            kwargs = {}
            if os.name != 'nt':
                kwargs['preexec_fn'] = lambda: self._set_limits(256)
            
            process = subprocess.Popen(
                ["python", str(temp_file)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                **kwargs
            )
            stdout, stderr = process.communicate(timeout=timeout)
            
            return {
                "success": process.returncode == 0,
                "stdout": stdout,
                "stderr": stderr,
                "exit_code": process.returncode,
                # more fields to be added
            }
        except subprocess.TimeoutExpired:
            process.kill()
            return {"success": False, "stderr": "Execution timed out", "exit_code": -1}
        finally:
            self._cleanup(temp_file)

    def run_javascript(self, code, tests, timeout):
        # Similar to Python, but with Node.js
        full_code = code + "\n\n" + "\n".join(tests)
        temp_file = self._write_temp(full_code, ".js")
        
        try:
            kwargs = {}
            if os.name != 'nt':
                kwargs['preexec_fn'] = lambda: self._set_limits(256)
            
            process = subprocess.Popen(
                ["node", "--experimental-vm-modules", "--max-old-space-size=128", str(temp_file)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                **kwargs
            )
            stdout, stderr = process.communicate(timeout=timeout)
            return {"success": process.returncode == 0, "stdout": stdout, "stderr": stderr, "exit_code": process.returncode}
        except subprocess.TimeoutExpired:
            process.kill()
            return {"success": False, "stderr": "Execution timed out", "exit_code": -1}
        finally:
            self._cleanup(temp_file)

    def run_bash(self, code, timeout):
        temp_file = self._write_temp(code, ".sh")
        try:
            kwargs = {}
            if os.name != 'nt':
                kwargs['preexec_fn'] = lambda: self._set_limits(256)
            
            process = subprocess.Popen(
                ["bash", str(temp_file)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                **kwargs
            )
            stdout, stderr = process.communicate(timeout=timeout)
            return {"success": process.returncode == 0, "stdout": stdout, "stderr": stderr, "exit_code": process.returncode}
        except subprocess.TimeoutExpired:
            process.kill()
            return {"success": False, "stderr": "Execution timed out", "exit_code": -1}
        finally:
            self._cleanup(temp_file)

    def _write_temp(self, code, suffix):
        temp_dir = Path(tempfile.gettempdir()) / "microswarm_sandbox"
        temp_dir.mkdir(exist_ok=True)
        
        fd, temp_path = tempfile.mkstemp(suffix=suffix, dir=temp_dir, text=True)
        with os.fdopen(fd, 'w') as tmp:
            tmp.write(code)
        return Path(temp_path)

    def _cleanup(self, path: Path):
        if path.exists():
            os.remove(path)
