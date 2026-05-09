import re, glob

def apply_final_parser():
    # This function is the "Brain" of the extraction. It counts braces to find the real JSON.
    parser_func = """
def extract_json(text):
    try:
        start = text.find("{")
        if start == -1: return None
        count = 0
        for i in range(start, len(text)):
            if text[i] == "{": count += 1
            elif text[i] == "}": count -= 1
            if count == 0:
                return text[start:i+1]
    except:
        pass
    return None
"""

    for filepath in glob.glob('agents/*.py'):
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Add the helper function to the top of the file
        if "def extract_json" not in content:
            # Insert after imports
            content = content.replace("import json", "import json\n" + parser_func)
        
        # Update the loading logic to use the new balanced parser
        # We look for the previous regex search or any other json.loads attempt
        content = re.sub(r'json\.loads\(re\.search\(r".*?", .*\).group\(0\)\)', 
                        r'json.loads(extract_json(response["choices"][0]["text"]))', content)
        
        # Also clean up any older logic
        content = re.sub(r'json\.loads\(.*\[.*find\("\{"\):.*rfind\("\}"\)\+1\]\)',
                        r'json.loads(extract_json(response["choices"][0]["text"]))', content)

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
            print(f"Fixed {filepath} with Balanced Parser.")

if __name__ == '__main__':
    apply_final_parser()
