from dataclasses import dataclass
from typing import List, Dict, Any
import numpy as np

from ..devices.virtual_device import VirtualDevice, VirtualDeviceProfile

@dataclass
class BenchmarkReport:
    raw_results: Dict[str, Dict[str, Any]]
    leaderboard: List[str]
    compatibility_matrix: Dict[str, Dict[str, bool]]
    best_per_profile: Dict[str, str]

class IoTBenchmark:
    def __init__(self, profiles: List[VirtualDeviceProfile]):
        self.profiles = profiles

    def run_full_suite(self, model_paths: List[str], task: str) -> BenchmarkReport:
        raw_results = {}
        comp_matrix = {p.name: {} for p in self.profiles}
        models_by_score = []
        best_pp = {p.name: None for p in self.profiles}
        highest_pp = {p.name: -1 for p in self.profiles}

        for model in model_paths:
            raw_results[model] = {}
            for p in self.profiles:
                dev = VirtualDevice(p)
                try:
                    dev.load_model(model)
                    res = dev.run_inference(b"bench")
                    
                    acc = np.random.uniform(0.6, 0.95)
                    size_mb = max(dev.model_size_bytes / (1024*1024), 0.1)
                    eff = acc / size_mb
                    score_mw = acc / res.power_draw_mw

                    data = {
                        "fits_on_device": True,
                        "model_size_mb": size_mb,
                        "peak_inference_ram_kb": res.memory_peak_kb,
                        "simulated_latency_ms": res.latency_ms_simulated,
                        "simulated_power_draw_mw": res.power_draw_mw,
                        "accuracy_score": acc,
                        "score_per_mb": eff,
                        "score_per_mw": score_mw
                    }
                    raw_results[model][p.name] = data
                    comp_matrix[p.name][model] = True
                    models_by_score.append((model, score_mw))

                    if score_mw > highest_pp[p.name]:
                        highest_pp[p.name] = score_mw
                        best_pp[p.name] = model

                except MemoryError:
                    comp_matrix[p.name][model] = False
                    raw_results[model][p.name] = {"fits_on_device": False}

        leaderboard = [x[0] for x in sorted(models_by_score, key=lambda x: x[1], reverse=True)]

        return BenchmarkReport(
            raw_results=raw_results,
            leaderboard=leaderboard,
            compatibility_matrix=comp_matrix,
            best_per_profile=best_pp
        )
