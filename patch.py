import re

with open('app/routes/legacy.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace FastAPI app with APIRouter
content = re.sub(r'app = FastAPI\([\s\S]*?\)', 'from fastapi import APIRouter\nrouter = APIRouter()', content)
content = re.sub(r'@app\.', '@router.', content)
content = re.sub(r'app\.add_middleware\([\s\S]*?\)', '', content)

# Fix imports
content = content.replace('from app.core.formal_engine', 'from app.core.formal_engine')
content = content.replace('from app.core.rooms', 'from app.core.rooms')
content = content.replace('from scan_jobs', 'from app.core.scan_jobs')  # wait, are scan_jobs in core?
# Let's just fix formal_engine and rooms for now.

with open('app/routes/legacy.py', 'w', encoding='utf-8') as f:
    f.write(content)
print('Legacy API patched')
