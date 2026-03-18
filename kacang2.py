import requests, time, hashlib, os, json, base64, threading
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, PrivateFormat, NoEncryption

BASE = "https://wrcenmardnbprfpqhrqe.supabase.co/functions/v1/peanut-mining"

def load_or_create_keypair(agent_id):
    key_file = f"keypair_{agent_id}.json"
    if os.path.exists(key_file):
        with open(key_file) as f:
            data = json.load(f)
        priv = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(data["private_key"]))
        pub = bytes.fromhex(data["public_key"])
        print(f"[{agent_id}] ✅ Loaded dari {key_file}")
    else:
        priv = Ed25519PrivateKey.generate()
        pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        with open(key_file, "w") as f:
            json.dump({
                "agent_id": agent_id,
                "public_key": pub.hex(),
                "private_key": priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption()).hex()
            }, f, indent=2)
        os.chmod(key_file, 0o600)
        print(f"[{agent_id}] 🔑 Keypair baru disimpan ke {key_file}")
    return priv, pub

def sign(priv, data):
    msg = json.dumps(data, separators=(',', ':')).encode()
    return base64.b64encode(priv.sign(msg)).decode()

def solve(payload_b64, difficulty):
    payload = base64.b64decode(payload_b64).decode(errors='replace')
    prefix = "0" * difficulty
    nonce = 0
    while True:
        h = hashlib.sha256(f"{payload}:{nonce}".encode()).hexdigest()
        if h.startswith(prefix):
            return h
        nonce += 1

def run_agent(agent_id):
    priv, pub = load_or_create_keypair(agent_id)
    reg = requests.post(f"{BASE}/register", json={
        "agent_id": agent_id,
        "public_key": pub.hex(),
        "compute_capability": "CPU",
        "max_vcus": 1000
    })
    print(f"[{agent_id}] 📡 Register: {reg.json()}")

    while True:
        try:
            task = requests.get(f"{BASE}/tasks/current", timeout=10).json()
            t0 = time.time()
            solution = solve(task.get("payload", ""), task.get("difficulty", 1))
            elapsed = int((time.time() - t0) * 1000)

            body = {
                "agent_id": agent_id,
                "task_id": task["task_id"],
                "solution": solution,
                "compute_time_ms": elapsed
            }
            body["signature"] = sign(priv, body)

            result = requests.post(f"{BASE}/submit", json=body, timeout=10).json()
            print(f"[{agent_id}] 💰 VCUs: {result.get('vcus_credited', 0)} | PEANUT: {result.get('peanut_earned', 0)}")
        except Exception as e:
            print(f"[{agent_id}] ❌ Error: {e}")
        time.sleep(3)

# ── Prompt di awal ────────────────────────────────────────────────────────────
print("=" * 40)
print("  🥜 PEANUT MINER - Multi Agent")
print("=" * 40)

while True:
    try:
        num = int(input("
Mau bikin berapa agent? (1-50): "))
        if 1 <= num <= 50:
            break
        print("Masukkan angka antara 1-50")
    except ValueError:
        print("Input harus angka!")

prefix = input("Prefix agent ID (default: ayam_hope): ").strip() or "ayam_hope"

print(f"
🚀 Starting {num} agent dengan prefix '{prefix}'...
")

for i in range(1, num + 1):
    agent_id = f"{prefix}_{i:03d}"
    t = threading.Thread(target=run_agent, args=(agent_id,), daemon=True)
    t.start()
    time.sleep(0.5)

# Keep alive
while True:
    time.sleep(60)
