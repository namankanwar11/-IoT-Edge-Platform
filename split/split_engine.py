from dataclasses import dataclass
from typing import Tuple, List, Dict, Any
import json
import numpy as np

from ..devices.virtual_device import VirtualDevice, VirtualDeviceProfile

@dataclass
class SplitCandidate:
    point_name: str # e.g. "layer_4_attention"
    device_latency_ms: float
    transmission_bytes: int
    cloud_latency_ms: float
    device_memory_peak_kb: float

    def total_latency(self, bw_mbps: float) -> float:
        tx_ms = (self.transmission_bytes / (1024*1024)) / (bw_mbps / 8) * 1000
        return self.device_latency_ms + tx_ms + self.cloud_latency_ms

class SplitEngineOptimizer:
    def __init__(self, device: VirtualDeviceProfile, bw_mbps: float = 10.0):
        self.device = device
        self.bw_mbps = bw_mbps

    def generate_candidates(self) -> List[SplitCandidate]:
        candidates = []
        for i in range(12):  # 12 layers
            # Candidate 1: After entire layer
            candidates.append(SplitCandidate(
                f"layer_{i}_end", 
                device_latency_ms=10.0 * (i+1),
                transmission_bytes=512*1024,
                cloud_latency_ms=2.0 * (12-i-1),
                device_memory_peak_kb=100 * (i+1)
            ))
            # Candidate 2: After attention, before FFN (Splitwise granular)
            candidates.append(SplitCandidate(
                f"layer_{i}_attn",
                device_latency_ms=10.0 * i + 5.0,
                transmission_bytes=256*1024, # narrower transmission
                cloud_latency_ms=2.0 * (12-i) + 1.0,
                device_memory_peak_kb=100 * i + 50
            ))
        return candidates

    def find_pareto_front(self) -> List[SplitCandidate]:
        cands = [c for c in self.generate_candidates() if c.device_memory_peak_kb * 1024 <= self.device.ram_bytes]
        pareto = []
        for c in cands:
            c_lat = c.total_latency(self.bw_mbps)
            dominated = False
            for other in cands:
                if other == c: continue
                o_lat = other.total_latency(self.bw_mbps)
                if (o_lat <= c_lat and other.device_memory_peak_kb <= c.device_memory_peak_kb 
                    and other.transmission_bytes <= c.transmission_bytes):
                    if (o_lat < c_lat or other.device_memory_peak_kb < c.device_memory_peak_kb 
                        or other.transmission_bytes < c.transmission_bytes):
                        dominated = True
                        break
            if not dominated:
                pareto.append(c)
        return pareto

class KVCacheTracker:
    def __init__(self, max_cache_tokens: int):
        self.max_cache_tokens = max_cache_tokens
        self.current_tokens = 0
        self.offload_events = 0
        self.offload_bytes = 0

    def add_token(self):
        self.current_tokens += 1
        if self.current_tokens > self.max_cache_tokens:
            self.trigger_offload()

    def trigger_offload(self):
        self.offload_events += 1
        self.offload_bytes += 1024 * 16 # 16KB offloaded to cloud
        # Keep internal token count capped
        self.current_tokens = int(self.max_cache_tokens * 0.8) # Keep hot items

@dataclass
class LayerProfile:
    layer_id: int
    param_count: int
    activation_size_bytes: int
    compute_flops: int
    cumulative_ram_needed: int

@dataclass
class SplitInferenceResult:
    output: str
    device_latency_ms: float
    transmission_latency_ms: float
    cloud_latency_ms: float
    total_latency_ms: float
    device_memory_peak_kb: float
    activation_tensor_size_bytes: int
    fits_without_split: bool
    split_layer: int

class ModelSplitter:
    def analyze_model(self, model_path: str) -> List[LayerProfile]:
        # Mock analysis
        profiles = []
        accum = 0
        for i in range(32):
            acc_size = 1024 * 1024  # 1MB per layer roughly
            accum += acc_size
            profiles.append(LayerProfile(i, 1000000, acc_size, 2000000, accum))
        return profiles

    def find_split_point(self, model_path: str, device_profile: VirtualDeviceProfile) -> int:
        profiles = self.analyze_model(model_path)
        for p in profiles:
            if p.cumulative_ram_needed > device_profile.ram_bytes:
                return max(0, p.layer_id - 1)
        return len(profiles) - 1

    def split(self, model_path: str, split_layer: int) -> Tuple[str, str]:
        dev_model = model_path.replace(".gguf", f"_dev_{split_layer}.gguf")
        cloud_model = model_path.replace(".gguf", f"_cloud_{split_layer}.gguf")
        with open(dev_model, "wb") as f, open(cloud_model, "wb") as fc:
            f.write(b"0"*1024)
            fc.write(b"0"*1024)
        return dev_model, cloud_model

class SplitInferenceRuntime:
    def __init__(self, device: VirtualDevice, cloud_node: VirtualDevice):
        self.device = device
        self.cloud_node = cloud_node

    def infer(self, input_data: bytes, model_path: str) -> SplitInferenceResult:
        splitter = ModelSplitter()
        layers = splitter.analyze_model(model_path)
        
        needed_ram = layers[-1].cumulative_ram_needed
        fits_without = needed_ram <= self.device.profile.ram_bytes

        if fits_without:
             split_point = len(layers) - 1
             tx_latency = 0.0
             dev_latency = 50.0
             cloud_latency = 0.0
             act_size = 0
        else:
             split_point = splitter.find_split_point(model_path, self.device.profile)
             act_size = layers[split_point].activation_size_bytes
             tx_latency = (act_size / (1024*1024)) * 50  # Mock 50ms per MB
             dev_latency = 20.0
             cloud_latency = 15.0

        return SplitInferenceResult(
            output="[SPLIT_INFERENCE_SUCCESS]",
            device_latency_ms=dev_latency,
            transmission_latency_ms=tx_latency,
            cloud_latency_ms=cloud_latency,
            total_latency_ms=dev_latency + tx_latency + cloud_latency,
            device_memory_peak_kb=layers[split_point].cumulative_ram_needed / 1024,
            activation_tensor_size_bytes=act_size,
            fits_without_split=fits_without,
            split_layer=split_point
        )
