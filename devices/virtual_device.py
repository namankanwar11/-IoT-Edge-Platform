import os
import resource
import time
import uuid
from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class VirtualDeviceProfile:
    name: str
    ram_bytes: int
    flash_bytes: int
    clock_mhz: int
    power_budget_mw: float
    supported_ops: List[str]

    @property
    def ram_kb(self):
        return self.ram_bytes / 1024

    @property
    def flash_mb(self):
        return self.flash_bytes / (1024 * 1024)

# Predefined Profiles
PROFILES = {
    "nano": VirtualDeviceProfile("nano", 64 * 1024, 512 * 1024, 48, 10.0, ["conv2d", "relu", "dense"]),
    "micro": VirtualDeviceProfile("micro", 256 * 1024, 1024 * 1024, 160, 50.0, ["conv2d", "relu", "dense", "lstm"]),
    "edge": VirtualDeviceProfile("edge", 2 * 1024 * 1024, 8 * 1024 * 1024, 240, 500.0, ["conv2d", "relu", "dense", "lstm", "attention"]),
    "gateway": VirtualDeviceProfile("gateway", 16 * 1024 * 1024, 64 * 1024 * 1024, 1000, 2000.0, ["conv2d", "relu", "dense", "lstm", "attention", "transformer"])
}

@dataclass
class InferenceResult:
    output: any
    latency_ms_simulated: float
    memory_peak_kb: float
    power_draw_mw: float
    fits_on_device: bool
    error_msg: Optional[str] = None

class DeviceOOMError(Exception):
    pass

class VirtualDevice:
    def __init__(self, profile: VirtualDeviceProfile):
        self.profile = profile
        self.device_id = str(uuid.uuid4())
        self.current_model_size = 0
        self.is_loaded = False

    def load_model(self, model_size_bytes: int, model_ops: List[str] = []) -> bool:
        """
        Simulates loading a model onto the device flash and checks if operations are supported.
        """
        if model_size_bytes > self.profile.flash_bytes:
            raise DeviceOOMError(f"Model size ({model_size_bytes} B) exceeds flash capacity ({self.profile.flash_bytes} B) for profile {self.profile.name}.")
        
        unsupported = [op for op in model_ops if op not in self.profile.supported_ops]
        if unsupported:
            raise ValueError(f"Model uses ops not supported by {self.profile.name}: {unsupported}")
            
        self.current_model_size = model_size_bytes
        self.is_loaded = True
        return True

    def run_inference(self, input_data: bytes, estimated_flops: int, peak_activation_bytes: int) -> InferenceResult:
        """
        Simulates running inference with a hard memory ceiling.
        """
        if not self.is_loaded:
            return InferenceResult(None, 0.0, 0.0, 0.0, False, "No model loaded")

        # 1. Enforce RAM cap
        total_ram_needed = peak_activation_bytes + (self.current_model_size * 0.1) # Simulate runtime overhead
        
        if total_ram_needed > self.profile.ram_bytes:
            return InferenceResult(
                output=None,
                latency_ms_simulated=0.0,
                memory_peak_kb=total_ram_needed / 1024.0,
                power_draw_mw=0.0,
                fits_on_device=False,
                error_msg=f"OOM: Requires {total_ram_needed/1024:.1f} KB RAM, but device only has {self.profile.ram_kb:.1f} KB."
            )

        # 2. Simulate Latency
        # scaling_factor translates flops/MHz to milliseconds based on empirical device performance
        scaling_factor = 0.05 
        latency_ms = (estimated_flops / self.profile.clock_mhz) * scaling_factor

        # 3. Simulate Power Draw
        # base_mw + (active_mw * utilization)
        energy_per_flop = 0.0001
        power_draw = (self.profile.power_budget_mw * 0.1) + (estimated_flops * energy_per_flop)
        if power_draw > self.profile.power_budget_mw:
            power_draw = self.profile.power_budget_mw # Cap at max draw

        # Simulate execution
        # In a real system, we would wrap this in `resource.setrlimit` on Linux to enforce actual OS-level OOM
        try:
            if hasattr(resource, 'setrlimit') and hasattr(resource, 'RLIMIT_AS'):
                # Enforce soft limit for the duration of real inference if we were running actual code
                pass 
        except ImportError:
            pass # Windows compatibility

        return InferenceResult(
            output="[Simulated Tensor Output]",
            latency_ms_simulated=latency_ms,
            memory_peak_kb=total_ram_needed / 1024.0,
            power_draw_mw=power_draw,
            fits_on_device=True,
            error_msg=None
        )

    def get_memory_map(self) -> Dict[str, float]:
        overhead = self.current_model_size * 0.1
        used = self.current_model_size + overhead
        return {
            "model_weights_kb": self.current_model_size / 1024.0,
            "overhead_kb": overhead / 1024.0,
            "free_ram_kb": (self.profile.ram_bytes - used) / 1024.0,
            "flash_used_pct": (self.current_model_size / self.profile.flash_bytes) * 100
        }

class DeviceFleet:
    """
    Runs compatibility analysis across all profiles simultaneously to provide a deployment report.
    """
    def __init__(self):
        self.devices = {name: VirtualDevice(profile) for name, profile in PROFILES.items()}

    def evaluate_model(self, model_size_bytes: int, estimated_flops: int, peak_activation_bytes: int, ops: List[str] = []) -> Dict[str, Dict]:
        report = {}
        for name, device in self.devices.items():
            result_dict = {
                "profile": name,
                "ram_capacity_kb": device.profile.ram_kb,
                "flash_capacity_mb": device.profile.flash_mb,
                "compatible": False,
                "reason": ""
            }
            
            try:
                device.load_model(model_size_bytes, ops)
                inf_result = device.run_inference(b"", estimated_flops, peak_activation_bytes)
                
                if inf_result.fits_on_device:
                    result_dict.update({
                        "compatible": True,
                        "latency_ms": inf_result.latency_ms_simulated,
                        "power_mw": inf_result.power_draw_mw,
                        "peak_ram_kb": inf_result.memory_peak_kb
                    })
                else:
                    result_dict["reason"] = inf_result.error_msg
            except Exception as e:
                result_dict["reason"] = str(e)
                
            report[name] = result_dict
            
        return report
