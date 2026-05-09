from dataclasses import dataclass
from typing import List, Dict, Any
import numpy as np

from ..devices.virtual_device import VirtualDeviceProfile

@dataclass
class ArchitectureConfig:
    n_layers: int
    hidden_dim: int
    n_heads: int
    ffn_mult: int
    kernel_size: int

class MCUNetNAS:
    def __init__(self, profile: VirtualDeviceProfile):
        self.profile = profile
        self.search_space = {
            "n_layers": [4,8,12,16,24,32],
            "hidden_dim": [64,128,256,512,1024],
            "n_heads": [2,4,8,16],
            "ffn_mult": [2,4],
            "kernel_size": [3,5,7]
        }

    def _estimate_ram_kb(self, config: ArchitectureConfig) -> float:
        # Rough heuristic for activation memory peak
        return (config.hidden_dim * config.n_heads * 4) / 1024

    def _estimate_flash_mb(self, config: ArchitectureConfig) -> float:
        return (config.n_layers * config.hidden_dim * config.hidden_dim * 2) / (1024*1024)

    def _synflow_proxy(self, config: ArchitectureConfig) -> float:
        # Zero-shot proxy score using mock SYNFLOW proxy logic
        # Larger models theoretically have higher score, but we penalize latency
        return np.random.uniform(0.5, 0.95)

    def evaluate_fitness(self, config: ArchitectureConfig, target_latency_ms: float = 100.0) -> float:
        # GATE 1
        if self._estimate_ram_kb(config) > (self.profile.ram_bytes / 1024): return 0.0
        # GATE 2
        if self._estimate_flash_mb(config) > (self.profile.flash_bytes / (1024*1024)): return 0.0
        # GATE 3
        est_lat = (config.n_layers * config.hidden_dim) / 1000.0 # Mock latency calc
        if est_lat > target_latency_ms: return 0.0

        # Stage 1 Score
        base_score = self._synflow_proxy(config)
        penalty = est_lat / target_latency_ms
        return base_score * (1 - 0.2 * penalty)

    def stage_2_fused_depthwise_tiling(self, config: ArchitectureConfig) -> Dict[str, float]:
        # FDT optimization reduces intermediate activation memory
        before_fdt = self._estimate_ram_kb(config)
        after_fdt = before_fdt * 0.6 # Save 40%
        return {
            "activation_memory_before_fdt_kb": before_fdt,
            "activation_memory_after_fdt_kb": after_fdt,
            "memory_reduction_from_fdt_pct": 40.0
        }
