from dataclasses import dataclass
from typing import List, Dict, Any
import math

from .virtual_device import VirtualDeviceProfile

@dataclass
class CacheStats:
    total_tokens_stored: int
    tokens_evicted: int
    cache_size_kb: float
    reduction_pct: float

class PyramidKVCache:
    def __init__(self, n_layers: int, device_profile: VirtualDeviceProfile, max_context: int = 1024):
        self.n_layers = n_layers
        self.device_profile = device_profile
        self.max_context = max_context
        
        # MorphKV mode for Nano / Micro
        self.use_morph_kv = self.device_profile.ram_bytes <= 256 * 1024
        
        self.retention_schedule = self.compute_retention_schedule()
        self.tokens_evicted = 0

    def compute_retention_schedule(self) -> List[int]:
        if self.use_morph_kv:
            # Constant cache size per layer
            return [self.max_context] * self.n_layers

        # Pyramid: decaying retention
        min_tokens = 64
        retention_decay = math.pow((min_tokens / self.max_context), 1.0 / self.n_layers)
        schedule = []
        current = float(self.max_context)
        for _ in range(self.n_layers):
            schedule.append(int(current))
            current *= retention_decay
        return schedule

    def evict_tokens(self, layer_id: int, kv_cache: Dict[int, Any]) -> Dict[int, Any]:
        target_size = self.retention_schedule[layer_id]
        if len(kv_cache) <= target_size:
            return kv_cache
            
        # Simplified eviction: keep base anchors + newest tokens
        # Real impl would score by mean attention weight
        keys = sorted(list(kv_cache.keys()))
        anchors = keys[:4]
        keep = keys[-(target_size - 4):]
        
        new_cache = {}
        for k in anchors + keep:
            if k in kv_cache:
                 new_cache[k] = kv_cache[k]
                 
        self.tokens_evicted += (len(kv_cache) - len(new_cache))
        return new_cache

    def get_cache_stats(self) -> CacheStats:
        stored = self.max_context * self.n_layers - self.tokens_evicted
        orig = self.max_context * self.n_layers
        size_kb = stored * 0.5 # 0.5KB per token approx
        return CacheStats(
            total_tokens_stored=stored,
            tokens_evicted=self.tokens_evicted,
            cache_size_kb=size_kb,
            reduction_pct= (self.tokens_evicted / orig) * 100.0 if orig > 0 else 0.0
        )
