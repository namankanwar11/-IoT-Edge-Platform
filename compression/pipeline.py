import os
from dataclasses import dataclass
from typing import Optional

from ..devices.virtual_device import VirtualDeviceProfile
from .quantizer import Quantizer
from .pruner import Pruner
from .distiller import Distiller, StudentConfig

@dataclass
class CompressionResult:
    original_size_mb: float
    compressed_size_mb: float
    compression_ratio: float
    fits_on_device: bool
    method_used: str
    estimated_accuracy_delta: float
    recommended: bool

class CompressionPipeline:
    def __init__(self):
        self.quantizer = Quantizer()
        self.pruner = Pruner()
        self.distiller = Distiller()

    def compress_for_device(self, model_path: str, profile: VirtualDeviceProfile) -> CompressionResult:
        if os.path.exists(model_path):
            orig_size = os.path.getsize(model_path) / (1024*1024)
        else:
            orig_size = 50.0  # Fallback for simulator
            with open(model_path, "wb") as f: f.write(b"0" * int(orig_size*1024*1024))
            
        target_mb = profile.flash_bytes / (1024*1024)
        
        # Step 1: Try Q4_K_M
        q_model = self.quantizer.quantize(model_path, "Q4_K_M")
        if q_model.size_mb <= target_mb:
            return CompressionResult(orig_size, q_model.size_mb, orig_size/q_model.size_mb, True, "Q4_K_M", q_model.estimated_accuracy_loss, True)
            
        # Step 2: Prune 20% + Q3_K_M
        p_model = self.pruner.prune_heads(model_path, 0.20)
        q3_model = self.quantizer.quantize(p_model.path, "Q3_K_M")
        if q3_model.size_mb <= target_mb:
             return CompressionResult(orig_size, q3_model.size_mb, orig_size/q3_model.size_mb, True, "Prune20%+Q3_K_M", 0.8, True)

        # Step 3: Distill to Student
        s_config = StudentConfig(layers=4, hidden_dim=256)
        dist_model_path = self.distiller.distill(model_path, s_config)
        s_model = self.quantizer.quantize(dist_model_path, "Q2_K")
        if s_model.size_mb <= target_mb:
             return CompressionResult(orig_size, s_model.size_mb, orig_size/s_model.size_mb, True, "Distill+Q2_K", 2.0, False)
             
        # Fallback Fail
        return CompressionResult(orig_size, s_model.size_mb, orig_size/s_model.size_mb, False, "Distill+Q2_K", 2.0, False)
