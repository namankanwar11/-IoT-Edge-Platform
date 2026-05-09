import os
import torch
import torch.nn as nn

# Define an extremely small Neural Network designed for microcontrollers
# This model will easily fit into 64KB RAM limits
class TinyCNN(nn.Module):
    def __init__(self):
        super(TinyCNN, self).__init__()
        # 1 input channel (e.g. grayscale sensor data), 4 output channels
        self.conv1 = nn.Conv2d(1, 4, kernel_size=3, padding=1)
        # 4 input channels, 8 output channels
        self.conv2 = nn.Conv2d(4, 8, kernel_size=3, padding=1)
        # Flattened layer assuming 28x28 input pooled twice -> 7x7
        self.fc1 = nn.Linear(8 * 7 * 7, 10)

    def forward(self, x):
        x = torch.relu(self.conv1(x))
        x = torch.max_pool2d(x, 2)
        x = torch.relu(self.conv2(x))
        x = torch.max_pool2d(x, 2)
        x = x.view(x.size(0), -1)
        x = self.fc1(x)
        return x

def main():
    print("Initializing TinyML PyTorch Model...")
    model = TinyCNN()
    
    # Calculate the exact byte size of the model
    param_size = sum(p.nelement() * p.element_size() for p in model.parameters())
    buffer_size = sum(b.nelement() * b.element_size() for b in model.buffers())
    size_kb = (param_size + buffer_size) / 1024
    
    print(f"TinyCNN Model Architecture configured.")
    print(f"Total Model Weight Size: {size_kb:.2f} KB (Perfect for Nano devices!)")
    
    # Save the initial random weights locally
    save_path = "F:/vscodebtp/micro-swarm/models/tiny_cnn_initial.pth"
    torch.save(model.state_dict(), save_path)
    print(f"Real physical PyTorch model saved to: {save_path}")

if __name__ == "__main__":
    main()
