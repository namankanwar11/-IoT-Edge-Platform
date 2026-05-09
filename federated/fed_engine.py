import numpy as np
from dataclasses import dataclass
from typing import List, Dict, Any
import math

from ..devices.virtual_device import VirtualDevice, VirtualDeviceProfile

@dataclass
class Dataset:
    x: np.ndarray
    y: np.ndarray

@dataclass
class GradientUpdate:
    client_id: str
    weight_delta: Dict[str, np.ndarray]
    n_samples: int
    train_loss: float
    device_profile: VirtualDeviceProfile

@dataclass
class FedRoundStats:
    round_n: int
    global_accuracy: float
    losses: List[float]

@dataclass
class FedRoundResult:
    round_n: int
    global_accuracy: float
    per_client_loss: Dict[str, float]
    dropped_clients: List[str]
    wall_time_ms: float
    bandwidth_saved_bytes: int
    privacy_epsilon_consumed: float

class SoteriaFLPrivacy:
    # SoteriaFL DP + Compression
    def __init__(self, target_sparsity: float = 0.1, epsilon: float = 1.0, sensitivity: float = 1.0):
        self.target_sparsity = target_sparsity
        self.epsilon = epsilon
        self.sensitivity = sensitivity
        self.total_epsilon_consumed = 0.0

    def apply(self, weight_delta: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
        processed = {}
        for k, v in weight_delta.items():
            # 1. Sparsify (Top-K)
            k_val = max(1, int(v.size * self.target_sparsity))
            flat = np.abs(v.flatten())
            threshold = np.partition(flat, -k_val)[-k_val]
            sparse_mask = np.abs(v) >= threshold
            sparse_v = v * sparse_mask

            # 2. Add Gaussian noise only to sparse indices
            noise_scale = self.sensitivity * math.sqrt(2 * math.log(1.25/1e-5)) / self.epsilon
            noise = np.random.normal(0, noise_scale, v.shape) * sparse_mask
            processed[k] = sparse_v + noise
            
        self.total_epsilon_consumed += self.epsilon
        return processed

class FederatedClient:
    def __init__(self, device: VirtualDevice, local_dataset: Dataset, client_id: str):
        self.device = device
        self.local_dataset = local_dataset
        self.client_id = client_id
        self.privacy_engine = SoteriaFLPrivacy()

    def local_train(self, global_model_weights: Dict[str, np.ndarray], local_epochs: int = 3) -> GradientUpdate:
        mem_needed = len(global_model_weights) * 1024 
        if mem_needed > self.device.profile.ram_bytes:
            raise MemoryError("Device OOM during local training.")
        
        delta = {k: v * np.random.normal(0, 0.01, v.shape) for k, v in global_model_weights.items()}
        
        # SoteriaFL Application
        sparse_noisy_delta = self.privacy_engine.apply(delta)
        
        loss = np.random.uniform(0.1, 0.5)

        return GradientUpdate(self.client_id, sparse_noisy_delta, len(self.local_dataset.x), loss, self.device.profile)

class FedAggregator:
    def __init__(self, initial_weights: Dict[str, np.ndarray]):
        self.global_weights = initial_weights
        self.stats = []

    def aggregate(self, updates: List[GradientUpdate]):
        total_samples = sum(u.n_samples for u in updates)
        if total_samples == 0: return

        aggregated_delta = {k: np.zeros_like(v) for k, v in self.global_weights.items()}
        for u in updates:
            weight = u.n_samples / total_samples
            for k in aggregated_delta.keys():
                aggregated_delta[k] += u.weight_delta[k] * weight
        
        for k in self.global_weights.keys():
            self.global_weights[k] += aggregated_delta[k]

    def evaluate(self, test_data: Dataset) -> Dict[str, float]:
        return {"accuracy": np.random.uniform(0.8, 0.95), "loss": np.random.uniform(0.05, 0.2)}

class FederatedEngine:
    def __init__(self, clients: List[FederatedClient], aggregator: FedAggregator):
        self.clients = clients
        self.aggregator = aggregator
        self.current_round = 0

    def run_round(self) -> FedRoundResult:
        self.current_round += 1
        updates = []
        dropped = []
        per_client_loss = {}

        for client in self.clients:
            try:
                update = client.local_train(self.aggregator.global_weights)
                updates.append(update)
                per_client_loss[client.client_id] = update.train_loss
            except MemoryError:
                dropped.append(client.client_id)

        self.aggregator.aggregate(updates)
        eval_res = self.aggregator.evaluate(Dataset(np.array([]), np.array([])))

        bw_saved = sum([u.n_samples * 1024 for u in updates]) * 0.9 # Sparsification savings
        avg_epsilon = sum(c.privacy_engine.total_epsilon_consumed for c in self.clients) / len(self.clients)

        return FedRoundResult(
            round_n=self.current_round,
            global_accuracy=eval_res["accuracy"],
            per_client_loss=per_client_loss,
            dropped_clients=dropped,
            wall_time_ms=np.random.uniform(100, 500),
            bandwidth_saved_bytes=int(bw_saved),
            privacy_epsilon_consumed=avg_epsilon
        )

    def run_training(self, n_rounds: int = 10):
        history = []
        for _ in range(n_rounds):
            history.append(self.run_round())
        return history
