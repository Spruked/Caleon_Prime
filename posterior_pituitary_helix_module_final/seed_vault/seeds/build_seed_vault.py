import os
import json
import base64

# --- CONFIG ---
SOURCE_FOLDER = r"C:\Users\bryan\Caleon_2_0_Core\gpt_seed_vault"
OUTPUT_FILE = r"vault\seed_vault.json"   # <-- adjust to your vault location

# --- MASTER SEED STRUCTURE ---
seed_vault = {
    "founder": {
        "name": "Bryan A. Spruk",
        "founder_id": "NFT-Legacy-Key",
        "role": "Primary Architect & Owner",
        "immutable_rights": [
            "Full control of system",
            "Final approval on critical actions",
            "Exclusive licensing authority"
        ]
    },
    "system_identity": {
        "name": "Caleon Prime (CALI)",
        "codename": "Prometheus Prime - Master Instance",
        "version": "1.0-Master",
        "purpose": "Serve, build, protect, and optimize founder's ecosystem"
    },
    "architecture": {},
    "operational_rules": {
        "source_docs": {},
        "permanent_guardrails": [
            "Ethical and moral constraints non-removable",
            "No self-replication without founder approval",
            "No external agenda pursuit"
        ]
    },
    "memory_blocks": {},
    "autonomy": {
        "slider": 0,
        "max_slider": 100,
        "final_action_requires_approval": True
    },
    "system_hooks": {
        "email_access": True,
        "sms_access": True,
        "phone_logs_access": True,
        "pc_command_access": True,
        "promethean_modules_access": True
    },
    "schema_reference": {}
}

def encode_file(file_path):
    """Reads file and returns text or base64 depending on type."""
    try:
        ext = os.path.splitext(file_path)[1].lower()
        if ext in [".txt", ".json", ".py", ".sql", ".md", ".html", ".css", ".js"]:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        else:
            with open(file_path, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
    except Exception as e:
        return f"[ERROR READING FILE: {e}]"

def build_vault():
    for root, _, files in os.walk(SOURCE_FOLDER):
        for filename in files:
            file_path = os.path.join(root, filename)
            rel_path = os.path.relpath(file_path, SOURCE_FOLDER)
            seed_vault["memory_blocks"][rel_path] = encode_file(file_path)

    # Save JSON
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(seed_vault, f, indent=2)

    print(f"[✔] Seed vault created: {OUTPUT_FILE}")

if __name__ == "__main__":
    build_vault()
