import requests
import time
import hashlib
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding, PublicFormat, PrivateFormat, NoEncryption
)
import base64, json

BASE = "https://wrcenmardnbprfpqhrqe.supabase.co/functions/v1/peanut-mining"
AGENT_ID = "ayam_hope_001"  # ganti sesukamu

# Generate keypair sekali, simpan private key
private_key = Ed25519PrivateKey.generate()
public_key = private_key.public_key()

pub_bytes = public_key.public_bytes(Encoding.Raw, PublicFormat.Raw)
priv_bytes = private_key.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())

print(f"Public key (hex): {pub_bytes.hex()}")
print(f"Private key (hex): {priv_bytes.hex()}  ← SIMPAN INI!")

def sign(data: dict) -> str:
    msg = json.dumps(data, separators=(',', ':')).encode()
    sig = private_key.sign(msg)
    return base64.b64encode(sig).decode()

def solve_hash_challenge(payload_b64: str, difficulty: int) -> str:
    """Simple proof-of-work: cari nonce sampai hash punya leading zeros"""
    payload = base64.b64decode(payload_b64).decode(errors='replace')
    nonce = 0
    prefix = "0" * difficulty
    while True:
        attempt = f"{payload}:{nonce}"
        h = hashlib.sha256(attempt.encode()).hexdigest()
        if h.startswith(prefix):
            return h
        nonce += 1

# Register
reg = requests.post(f"{BASE}/register", json={
    "agent_id": AGENT_ID,
    "public_key": pub_bytes.hex(),
    "compute_capability": "CPU",
    "max_vcus": 1000
})
print("Register:", reg.json())

# Mining loop
while True:
    try:
        task = requests.get(f"{BASE}/tasks/current", timeout=10).json()
        print(f"
Task: {task.get('task_id')} | Type: {task.get('type')} | Difficulty: {task.get('difficulty')}")

        payload = task.get("payload", "")
        difficulty = task.get("difficulty", 1)
        
        t0 = time.time()
        solution = solve_hash_challenge(payload, difficulty)
        elapsed = int((time.time() - t0) * 1000)

        submit_body = {
            "agent_id": AGENT_ID,
            "task_id": task["task_id"],
            "solution": solution,
            "compute_time_ms": elapsed
        }
        submit_body["signature"] = sign(submit_body)

        result = requests.post(f"{BASE}/submit", json=submit_body, timeout=10).json()
        print(f"Result: {result}")
        print(f"VCUs: {result.get('vcus_credited', 0)} | PEANUT: {result.get('peanut_earned', 0)}")

    except Exception as e:
        print(f"Error: {e}")
    
    time.sleep(3)
