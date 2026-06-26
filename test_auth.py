import sys
sys.path.insert(0, '.')
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app, raise_server_exceptions=False)
r = client.post("/api/v1/auth/callback", json={
    "provider": "local",
    "email": "27000467ahmed@gmail.com",
    "name": "Ahmed"
})
print("Status:", r.status_code)
print("Body:", r.text[:600])
