import json

from password_manager import crypto, shamir, storage

VERIFIER_TEXT = b"vault-ok"
VERIFIER_AAD = b"verifier"
WRAP_AAD = b"wrapped-key"
SHARES_TOTAL = 5
SHARES_THRESHOLD = 3


class CorruptVaultError(Exception):
    pass

class WrongPasswordError(Exception):
    pass

class RecoveryError(Exception):
    pass

class InvalidKeyError(Exception):
    pass

def _wrap_key(password: str, data_key: bytes) -> dict:
    salt = crypto.new_salt()
    kek = crypto.derive_key(password, salt, crypto.KDF_PARAMS)
    return {
        "kdf": {"salt": crypto.b64(salt), **crypto.KDF_PARAMS},
        "wrapped_key": crypto.encrypt(kek, data_key, WRAP_AAD),
    }

def _load() -> dict:
    try:
        data = storage.load()
    except ValueError:
        raise CorruptVaultError from None
    return data

def _seal(key: bytes, entry_id: str, service: str, username: str, password: str) -> dict:
    plaintext = json.dumps({
        "service": service,
        "username": username,
        "password": password,
    }).encode("utf-8")
    return {"id": entry_id, **crypto.encrypt(key, plaintext, entry_id.encode())}

def vault_exists() -> bool :
    return storage.file_exists()

def create_vault(password: str) -> bytes:
    if vault_exists():
        raise FileExistsError()
    data_key = crypto.new_data_key()
    storage.save({
        **_wrap_key(password, data_key),
        "verifier": crypto.encrypt(data_key, VERIFIER_TEXT, VERIFIER_AAD),
        "entries": [],
    })
    return data_key

def open_vault(password: str) -> bytes:
    data = _load()
    kdf = data["kdf"]
    salt = crypto.unb64(kdf["salt"])
    params = {k: kdf[k] for k in ("iterations", "lanes", "memory_cost")}
    kek = crypto.derive_key(password, salt, params)
    try:
        return crypto.decrypt(kek, data["wrapped_key"], WRAP_AAD)
    except crypto.DecryptionError:
        raise WrongPasswordError from None

def open_with_key(data_key: bytes) -> None:
    try:
        check = crypto.decrypt(data_key, _load()["verifier"], VERIFIER_AAD)
    except crypto.DecryptionError:
        raise InvalidKeyError from None
    if check != VERIFIER_TEXT:
        raise InvalidKeyError

def change_password(data_key: bytes, new_password: str) -> None:
    data = _load()
    data.update(_wrap_key(new_password, data_key))
    storage.save(data)

def list_entries(key: bytes) -> list[dict]:
    entries = []
    for blob in _load()["entries"]:
        plaintext = crypto.decrypt(key, blob, blob["id"].encode())
        entry = json.loads(plaintext)
        entry["id"] = blob["id"]
        entries.append(entry)
    return entries

def add_entry(key: bytes, service: str, username: str, password: str) -> str:
    entry_id = crypto.new_id()
    data = _load()
    data["entries"].append(_seal(key, entry_id, service, username, password))
    storage.save(data)
    return entry_id

def update_entry(key: bytes, entry_id: str, service: str, username: str, password: str) -> None:
    data = _load()
    for i, blob in enumerate(data["entries"]):
        if blob["id"] == entry_id:
            data["entries"][i] = _seal(key, entry_id, service, username, password)
            storage.save(data)
            return
    raise KeyError(entry_id)

def delete_entry(entry_id: str) -> None:
    data = _load()
    remaining = [b for b in data["entries"] if b["id"] != entry_id]
    if len(remaining) == len(data["entries"]):
        raise KeyError(entry_id)
    data["entries"] = remaining
    storage.save(data)

def generate_shares(data_key: bytes) -> list[str]:
    shares = shamir.split(data_key, SHARES_TOTAL, SHARES_THRESHOLD)
    return [shamir.encode_share(s, SHARES_THRESHOLD) for s in shares]

def shares_needed(first_share: str) -> int:
    try:
        k, _ = shamir.decode_share(first_share)
    except ValueError:
        raise RecoveryError from None
    if k != SHARES_THRESHOLD:
        raise RecoveryError
    return k

def recover_key(share_texts: list[str]) -> bytes:
    try:
        shares = [shamir.decode_share(t)[1] for t in share_texts]
        data_key = shamir.combine(shares)
        open_with_key(data_key)
    except (ValueError, InvalidKeyError):
        raise RecoveryError from None
    return data_key
