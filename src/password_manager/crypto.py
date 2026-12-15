import base64
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

KDF_PARAMS = {"iterations": 3, "lanes": 4, "memory_cost": 64 * 1024}


class DecryptionError(Exception):
    pass

def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")

def unb64(text: str) -> bytes:
    return base64.b64decode(text)

def new_data_key() -> bytes:
    return AESGCM.generate_key(bit_length=256)

def new_salt() -> bytes:
    return os.urandom(16)

def new_id() -> str:
    return os.urandom(8).hex()

def derive_key(password: str, salt: bytes, params: dict) -> bytes:
    kdf = Argon2id(salt=salt, length=32, **params)
    return kdf.derive(password.encode("utf-8"))

def encrypt(key: bytes, plaintext: bytes, aad: bytes) -> dict:
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, aad)
    return {"nonce": b64(nonce), "ciphertext": b64(ciphertext)}

def decrypt(key: bytes, blob: dict, aad: bytes) -> bytes:
    try:
        return AESGCM(key).decrypt(
            unb64(blob["nonce"]), unb64(blob["ciphertext"]), aad
        )
    except (InvalidTag, ValueError):
        raise DecryptionError("Clave incorrecta o datos alterados") from None
