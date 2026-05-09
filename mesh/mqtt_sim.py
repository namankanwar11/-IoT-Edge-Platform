import asyncio
import json
import uuid
import random
from typing import Callable, Dict
from dataclasses import dataclass
from ..devices.virtual_device import VirtualDevice, VirtualDeviceProfile, InferenceResult

@dataclass
class SensorReading:
    temp_c: float
    humidity: float
    vib_x: float
    vib_y: float
    vib_z: float

class MqttMesh:
    def __init__(self, broker: str = "localhost", port: int = 1883):
        self.broker = broker
        self.port = port
        self.devices: Dict[str, "MqttDevice"] = {}
        # In a real app we'd use aiomqtt or asyncio-mqtt

    def register_device(self, device: "MqttDevice") -> str:
        dev_id = str(uuid.uuid4())
        device.device_id = dev_id
        device.mesh = self
        self.devices[dev_id] = device
        return dev_id

    async def start_telemetry_loop(self):
        while True:
            for dev_id, device in self.devices.items():
                print(f"[MQTT] {dev_id}/telemetry => {device.get_memory_map()}")
            await asyncio.sleep(5)

    def broadcast_model_update(self, model_bytes: bytes):
        for dev_id, device in self.devices.items():
            print(f"[MQTT] swarm/devices/{dev_id}/ota => Sending update {len(model_bytes)} bytes")
            device.receive_ota(model_bytes)

    def listen_for_anomalies(self, callback: Callable):
        # Hooks into swarm/fleet/anomaly
        pass

class MqttDevice(VirtualDevice):
    def __init__(self, profile: VirtualDeviceProfile):
        super().__init__(profile)
        self.device_id = ""
        self.mesh: MqttMesh = None

    def publish_inference(self, result: InferenceResult):
        topic = f"swarm/devices/{self.device_id}/inference"
        payload = json.dumps({"latency": result.latency_ms_simulated, "power": result.power_draw_mw})
        print(f"[MQTT] {topic} => {payload}")

    def receive_ota(self, model_bytes: bytes):
        # Simulates fetching and saving an OTA block
        with open(f"ota_{self.device_id}.gguf", "wb") as f:
            f.write(model_bytes)
        self.load_model(f"ota_{self.device_id}.gguf")

    def simulate_sensor_data(self) -> SensorReading:
        return SensorReading(
            temp_c=20 + (random.random() * 60),
            humidity=30 + (random.random() * 60),
            vib_x=random.random(),
            vib_y=random.random(),
            vib_z=random.random()
        )
