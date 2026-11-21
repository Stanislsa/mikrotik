import requests

# Login as admin
login_resp = requests.post(
    "http://127.0.0.1:8000/api/admin/login",
    json={"username": "admin", "password": "Admin-demo-2026-ChangeMe"}
)
print(f"Login status: {login_resp.status_code}")
print(f"Login response: {login_resp.text}")
token = login_resp.json().get("access_token")
if not token:
    print("Failed to get token")
    exit(1)
print(f"Token: {token}")

# Create test user
create_resp = requests.post(
    "http://127.0.0.1:8000/api/admin/users",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    json={"matricule": "Test", "password": "test123", "full_name": "Test Student"}
)
print(f"Status: {create_resp.status_code}")
print(f"Response: {create_resp.text}")
