with open('.env', 'rb') as f:
    content = f.read()

cleaned = content.replace(b'\x00', b'').decode('utf-8', errors='ignore')

with open('.env', 'w', encoding='utf-8') as f:
    f.write(cleaned)
print('Fixed .env file')
