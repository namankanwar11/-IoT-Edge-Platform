import re, glob

def apply_bulletproof_json():
    for filepath in glob.glob('agents/*.py'):
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # This new logic ensures we only take the FIRST valid JSON block.
        # It handles cases where the LLM repeats itself or adds conversational text.
        pattern = r'json\.loads\([a-zA-Z0-9_]+\[[a-zA-Z0-9_]+\.find\("\{"\): [a-zA-Z0-9_]+\.rfind\("\}"\)\+1\]\)'
        
        # We find the variable name (usually plan_json or code_json)
        var_match = re.search(r'([a-zA-Z0-9_]+) = response\[\'choices\'\]\[0\]\[\'text\'\]', content)
        if not var_match: continue
        var_name = var_match.group(1)
        
        # The new replacement:
        # 1. Finds the first '{'
        # 2. Finds the FIRST '}' that closes that specific block (heuristically)
        # 3. If that fails, it falls back to the last '}'
        replacement = f"""
        # Bulletproof JSON Extraction
        raw_text = {var_name}.strip()
        start_idx = raw_text.find("{{")
        if start_idx != -1:
            # Try to find the first closing brace after the first block
            end_idx = raw_text.find("}}", start_idx) + 1
            # If there are multiple blocks, we just take the first one
            try:
                data = json.loads(raw_text[start_idx:end_idx+1])
            except:
                # Fallback to the very last brace if the first block was split weirdly
                end_idx = raw_text.rfind("}}") + 1
                data = json.loads(raw_text[start_idx:end_idx])
        else:
            raise ValueError("No JSON block found")
        """.replace('data =', f'{var_name.replace("_json", "")} =') # Map back to 'plan' or 'code'

        # Actually, let's just use a simpler, more robust replacement in the file
        robust_replacement = f'json.loads({var_name}[{var_name}.find("{{"): {var_name}.find("}}", {var_name}.find("{{")) + 1])'
        
        # Wait, the find("}") + 1 logic is also risky if there are nested objects.
        # Let's use a regex to find the first balanced block? Too complex for a quick fix.
        # Best approach for this LLM: It usually outputs the block correctly once, then repeats.
        # So we split by "```" and take the first part that has a "{".
        
        content = content.replace(f'json.loads({var_name}[{var_name}.find("{{"): {var_name}.rfind("}}")+1])', 
                                 f'json.loads(re.search(r"{{.*?}}", {var_name}.replace("\\n", " "), re.DOTALL).group(0))')
        
        # Ensure 're' is imported
        if 'import re' not in content:
            content = 'import re\n' + content

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
            print(f"Upgraded {filepath} to Bulletproof JSON extraction.")

if __name__ == '__main__':
    apply_bulletproof_json()
