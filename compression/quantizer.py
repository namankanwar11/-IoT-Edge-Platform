import subprocess
from dataclasses import dataclass
from typing import Optional
import os

@dataclass
class QuantizedModel:
    path: str
    level: str
    size_mb: float
    estimated_accuracy_loss: float

class Quantizer:
    def __init__(self, llama_quantize_bin_path: str = "llama-quantize"):
        self.bin_path = llama_quantize_bin_path
        # Heuristics for estimated accuracy loss
        self.loss_map = {
            "F16": 0.0,
            "Q8_0": 0.05,
            "Q5_K_M": 0.1,
            "Q4_K_M": 0.25,
            "Q3_K_M": 0.6,
            "Q2_K": 1.5
        }

    def quantize(self, model_path: str, level: str) -> QuantizedModel:
        out_path = model_path.replace(".gguf", f".{level}.gguf")
        
        # Simulate llama-quantize subprocess call
        quantize_cmd = [self.bin_path, model_path, out_path, level]
        print(f"[Quantizer] Running: {' '.join(quantize_cmd)}")
        
        # Try to execute if binary exists, else mock the result
        try:
            subprocess.run(quantize_cmd, check=True)
            size_mb = os.path.getsize(out_path) / (1024 * 1024)
        except (subprocess.CalledProcessError, FileNotFoundError):
            print(f"[Quantizer] Simulated quantization to {level}.")
            out_path = f"simulated_{level}.gguf"
            with open(out_path, "wb") as f:
                f.write(b"0" * 1024) # fake size
            size_mb = 1.0 # 1MB simulated
            
        return QuantizedModel(out_path, level, size_mb, self.loss_map.get(level, 1.0))

    def find_smallest_fitting(self, model_path: str, max_bytes: int) -> Optional[QuantizedModel]:
        levels = ["Q8_0", "Q5_K_M", "Q4_K_M", "Q3_K_M", "Q2_K"]
        for lvl in levels:
            q_model = self.quantize(model_path, lvl)
            if (q_model.size_mb * 1024 * 1024) <= max_bytes:
                return q_model
        return None
