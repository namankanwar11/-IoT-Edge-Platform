import ast

class DeepLearningAnalyzer(ast.NodeVisitor):
    def __init__(self):
        self.framework = "standard"
        self.is_quantized = False
        self.is_micro = False
        self.estimated_params = 0
        self.complexity = 0

    def visit_Import(self, node):
        for alias in node.names:
            self._check_framework(alias.name)
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        if node.module:
            self._check_framework(node.module)
        self.generic_visit(node)
        
    def _check_framework(self, name):
        name_lower = name.lower()
        if "torch" in name_lower: 
            self.framework = "pytorch"
        if "tensorflow" in name_lower or "keras" in name_lower: 
            self.framework = "tensorflow"
        if "tflite_micro" in name_lower or "tflite_runtime" in name_lower or "micro" in name_lower:
            self.framework = "tflite"
            self.is_micro = True
            
    def visit_Call(self, node):
        self.complexity += 1
        
        # Function name extraction
        func_name = ""
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            func_name = node.func.attr
            
        # Check for quantization or low precision casts
        quant_keywords = ["quantize", "int8", "half", "float16", "optimize"]
        if any(kw in func_name.lower() for kw in quant_keywords):
            self.is_quantized = True
            
        # Param Estimation Heuristics (Linear / Dense layers)
        if func_name in ["Linear", "Dense"]:
            try:
                if len(node.args) >= 2 and isinstance(node.args[0], ast.Constant) and isinstance(node.args[1], ast.Constant):
                    # PyTorch: nn.Linear(in_features, out_features)
                    self.estimated_params += (node.args[0].value * node.args[1].value)
                elif len(node.args) >= 1 and isinstance(node.args[0], ast.Constant):
                    # Keras: Dense(units)
                    units = node.args[0].value
                    self.estimated_params += (units * units) # Rough square approximation for prev layer
            except: pass
            
        # Conv2d estimation
        if func_name in ["Conv2d", "Conv2D"]:
            try:
                if len(node.args) >= 3 and isinstance(node.args[0], ast.Constant) and isinstance(node.args[1], ast.Constant) and isinstance(node.args[2], ast.Constant):
                    # PyTorch: nn.Conv2d(in_channels, out_channels, kernel_size)
                    k = node.args[2].value
                    if isinstance(k, int):
                        self.estimated_params += (node.args[0].value * node.args[1].value * k * k)
            except: pass

        self.generic_visit(node)


class CodeAnalyzer:
    @staticmethod
    def estimate_footprint(code):
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return {"ram_kb": 1024, "flash_kb": 512, "complexity": 10}

        analyzer = DeepLearningAnalyzer()
        analyzer.visit(tree)

        # Calculate bytes per parameter (4 bytes for FP32, 1 byte for INT8)
        bytes_per_param = 1 if analyzer.is_quantized else 4
        model_size_kb = (analyzer.estimated_params * bytes_per_param) / 1024.0
        
        # Fallback if no specific layers were found but it's a DL script
        if model_size_kb == 0:
            if analyzer.framework == "pytorch": model_size_kb = 1024 # 1MB dummy
            elif analyzer.framework == "tensorflow": model_size_kb = 2048 # 2MB dummy
            else: model_size_kb = 5 # 5KB standard script

        # Base Framework Runtime Overhead
        framework_ram_kb = 16 
        if analyzer.framework == "pytorch": 
            framework_ram_kb = 40 * 1024 # PyTorch runtime ~40MB
        elif analyzer.framework == "tensorflow": 
            framework_ram_kb = 60 * 1024 # TF runtime ~60MB
        elif analyzer.framework == "tflite": 
            framework_ram_kb = 120 # TFLite Micro is tiny ~120KB

        # Total RAM = Runtime Overhead + (Model Parameters * 2 for activations)
        ram_kb = framework_ram_kb + (model_size_kb * 2) 
        
        # Total Flash = Script Size + Serialized Model Size + Library Base Size
        flash_kb = (len(code) / 1024.0) + model_size_kb + (framework_ram_kb * 0.5)

        return {
            "ram_kb": round(ram_kb, 2),
            "flash_kb": round(flash_kb, 2),
            "complexity": analyzer.complexity + int(analyzer.estimated_params / 1000)
        }
