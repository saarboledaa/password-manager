import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
VAULT_DIR = ROOT_DIR / "vault"
VAULT_PATH = VAULT_DIR / "vault.json"


def file_exists() -> bool:
    return VAULT_PATH.is_file()

def save(data: dict) -> None:
    VAULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = VAULT_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(VAULT_PATH)

def load() -> dict:
    return json.loads(VAULT_PATH.read_text(encoding="utf-8"))
