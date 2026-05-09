import glob

def fix():
    for filepath in glob.glob('agents/*.py'):
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
        
        # we know exactly what text it contains because we read the file
        code = code.replace("json.loads(re.sub(r\\'", "json.loads(re.sub(r'")
        code = code.replace("`(?:json)?|`\\'", "```(?:json)?|```'")
        code = code.replace(", \\'\\',", ", '',")
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(code)

if __name__ == '__main__':
    fix()
