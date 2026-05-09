import json
from dataclasses import dataclass
from typing import Optional, List
from ..devices.virtual_device import VirtualDeviceProfile
import resource # Limits execution on Linux; simulated logic falls back

@dataclass
class WasmResult:
    output: str
    peak_memory_kb: float
    execution_time_ms: float
    oom: bool
    trap_message: Optional[str]

class WasmDevice:
    def __init__(self, profile: VirtualDeviceProfile):
        self.profile = profile

    def compile_to_wasm(self, python_code: str) -> bytes:
        # Simulate compiling to WASM
        print(f"[WasmDevice] Compiling python code to WASM...")
        # A real implementation would use py2wasm or emscripten here
        wasm_stub = b'\x00asm\x01\x00\x00\x00'
        return wasm_stub

    def run(self, wasm_bytes: bytes, input_tensor: List[float]) -> WasmResult:
        # Simulate wasmtime Engine + Store memory bounds
        peak_mem_required = len(input_tensor) * 8 / 1024 # fake KB required
        
        if peak_mem_required * 1024 > self.profile.ram_bytes:
            return WasmResult(
                output="",
                peak_memory_kb=peak_mem_required,
                execution_time_ms=10.0,
                oom=True,
                trap_message=f"Memory trap: Exceeded {self.profile.ram_bytes} bytes."
            )
            
        return WasmResult(
            output="[WASM_EXEC_SUCCESS]",
            peak_memory_kb=peak_mem_required,
            execution_time_ms=15.0,
            oom=False,
            trap_message=None
        )

    def run_pure_python_fallback(self, python_code: str, input_tensor: List[float]) -> WasmResult:
        # Uses OS resource limits if available
        try:
            soft, hard = resource.getrlimit(resource.RLIMIT_AS)
            resource.setrlimit(resource.RLIMIT_AS, (self.profile.ram_bytes, hard))
        except (ImportError, ValueError):
            pass # Windows or fallback
            
        peak_mem_required = len(input_tensor) * 16 / 1024 # fake overhead
        if peak_mem_required * 1024 > self.profile.ram_bytes:
             return WasmResult("", peak_mem_required, 5.0, True, "OOM Killer Triggered")
             
        return WasmResult("[FALLBACK_SUCCESS]", peak_mem_required, 20.0, False, None)

