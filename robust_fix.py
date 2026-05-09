import re, glob, os

def fix():
    for file in glob.glob('agents/*.py'):
        with open(file, 'r', encoding='utf-8') as f:
            code = f.read()
        
        # This regex matches the previous re.sub calls and replaces them with a much more 
        # robust substring search that finds the JSON block even if there is text around it.
        pattern = r'json\.loads\(re\.sub\(r\'```\(\?:json\)\?\|```\', \'\', ([a-zA-Z0-9_]+)\)\.strip\(\)\)'
        replacement = r'json.loads(\1[\1.find("{"): \1.rfind("}")+1])'
        
        new_code = re.sub(pattern, replacement, code)
        
        if new_code != code:
            print(f"Fixed {file}")
            with open(file, 'w', encoding='utf-8') as f:
                f.write(new_code)

if __name__ == '__main__':
    fix()
