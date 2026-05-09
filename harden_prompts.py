import glob, os, re

def harden_prompts():
    warning = " IMPORTANT: Your response must be a single, valid JSON object. DO NOT use triple quotes (\\\"\\\"\\\") inside JSON strings. DO NOT repeat the JSON block."
    
    for filepath in glob.glob('agents/*.py'):
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # This regex finds the system_prompt assignment and injects the warning
        # It handles both single and double quotes
        new_content = re.sub(r'(self\.system_prompt = ["\'])(.*?)(["\'])', 
                            r'\1\2' + warning + r'\3', content)
        
        if new_content != content:
            print(f"Hardened prompt in {filepath}")
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_content)

if __name__ == '__main__':
    harden_prompts()
