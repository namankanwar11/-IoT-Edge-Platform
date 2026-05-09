import glob

def fix():
    for filepath in glob.glob('agents/*.py'):
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Remove the stop sequence that was cutting off JSON responses
        new_content = content.replace(', stop=["\\n\\n"]', '')
        
        if new_content != content:
            print(f"Removed stop sequence from {filepath}")
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_content)

if __name__ == '__main__':
    fix()
