import os
import re

target_modules = ['formal_engine', 'firewall', 'judge', 'scanner_v2', 'rooms', 
                  'attack_generator', 'evolution_engine', 'feature_engine', 
                  'fingerprint_engine', 'pattern_engine', 'risk_engine', 'session_graph']

def replace_in_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original = content
    for mod in target_modules:
        content = re.sub(rf'from {mod}\b', f'from app.core.{mod}', content)
        content = re.sub(rf'import {mod}\b', f'import app.core.{mod} as {mod}', content)
    
    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Patched {filepath}")

for root, dirs, files in os.walk('.'):
    if 'app' in root.split(os.sep) or 'frontend' in root.split(os.sep) or '.venv' in root:
        continue
    for file in files:
        if file.endswith('.py'):
            replace_in_file(os.path.join(root, file))
