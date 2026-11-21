import requests
import base64

# RADIUS API token (from secrets)
token = "test-radius-token"

# Test RADIUS authentication endpoint
resp = requests.post(
    "http://127.0.0.1:8000/api/internal/radius/authenticate",
    headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    },
    json={
        "username": "Test",
        "password": "test123",
        "nas_identifier": "mikrotik-test",
        "nas_ip_address": "192.168.88.1",
        "calling_station_id": "AA:BB:CC:DD:EE:FF",
        "framed_ip_address": "10.0.0.100"
    }
)
print(f"Status: {resp.status_code}")
print(f"Response: {resp.text}")
