from llama_cpp import Llama
import os
import time

def test_local_model():
    model_path = "F:/vscodebtp/micro-swarm/models/qwen.gguf"
    
    if not os.path.exists(model_path):
        print(f"Error: Model not found at {model_path}")
        print("Please make sure you copied 'qwen.gguf' into the models/ folder.")
        return

    print(f"Loading real AI model from {model_path}...")
    print("This might take a few seconds depending on your hardware...")
    
    start_load = time.time()
    
    # Load the model with minimal context to save RAM (ideal for Edge AI testing)
    llm = Llama(
        model_path=model_path,
        n_ctx=512,          # Max context window
        n_threads=4,        # Number of CPU threads
        verbose=False       # Hide the massive C++ logs
    )
    
    load_time = time.time() - start_load
    print(f"Model loaded successfully in {load_time:.2f} seconds!")
    print("-" * 50)
    
    prompt = "Q: What is the capital of France? A:"
    print(f"Running inference...\nPrompt: {prompt}")
    
    start_infer = time.time()
    
    output = llm(
        prompt,
        max_tokens=32,
        stop=["Q:", "\n"],
        echo=False
    )
    
    infer_time = time.time() - start_infer
    response = output['choices'][0]['text'].strip()
    
    print(f"Response: {response}")
    print("-" * 50)
    print(f"Inference Time: {infer_time:.2f} seconds")
    print(f"Tokens/sec: {output['usage']['completion_tokens'] / infer_time:.2f}")

if __name__ == "__main__":
    test_local_model()
