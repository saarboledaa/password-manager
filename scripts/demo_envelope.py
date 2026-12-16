# Ejecutar desde la raíz del proyecto:  uv run python scripts/demo_envelope.py

import copy
import pathlib
import statistics
import tempfile
import time

from password_manager import crypto, storage, vault

storage.VAULT_PATH = pathlib.Path(tempfile.mkdtemp()) / "vault.json"


def ok(texto: str, condicion: bool) -> None:
    print(f"  [{'OK' if condicion else 'FALLO'}] {texto}")


def lanza(excepcion, funcion) -> bool:
    try:
        funcion()
    except excepcion:
        return True
    return False


key = vault.create_vault("contraseña-vieja-1")
vault.add_entry(key, "servicio-secreto", "usuario-secreto", "clave-secreta")
vault.add_entry(key, "otro-servicio", "ana", "otra-clave")
original = storage.load()

print("1) Confidencialidad")
crudo = storage.VAULT_PATH.read_text()
ok("servicio, usuario, contraseña y data_key no aparecen en vault.json",
   not any(t in crudo for t in ("servicio-secreto", "usuario-secreto", "clave-secreta"))
   and key.hex() not in crudo and crypto.b64(key) not in crudo)

print("\n2) Integridad: AES-GCM con el id como AAD")
def alterar_bit(d):
    ct = bytearray(crypto.unb64(d["entries"][0]["ciphertext"])); ct[0] ^= 1
    d["entries"][0]["ciphertext"] = crypto.b64(bytes(ct))
def cambiar_id(d):
    d["entries"][0]["id"] = "0000000000000000"
def intercambiar(d):
    a, b = d["entries"]
    for campo in ("nonce", "ciphertext"):
        a[campo], b[campo] = b[campo], a[campo]
for nombre, mutar in (("alterar un bit del texto cifrado", alterar_bit),
                      ("cambiar el id de una entrada", cambiar_id),
                      ("intercambiar los bloques de dos entradas", intercambiar)):
    d = copy.deepcopy(original); mutar(d); storage.save(d)
    ok(f"se detecta: {nombre}", lanza(crypto.DecryptionError, lambda: vault.list_entries(key)))
storage.save(copy.deepcopy(original))

print("\n3) Nonce nuevo en cada cifrado")
eid = vault.list_entries(key)[0]["id"]
nonces = set()
for _ in range(20):
    vault.update_entry(key, eid, "servicio-secreto", "usuario-secreto", "clave-secreta")
    nonces.add(next(e["nonce"] for e in storage.load()["entries"] if e["id"] == eid))
ok("20 ediciones con el mismo contenido producen 20 nonces distintos", len(nonces) == 20)
storage.save(copy.deepcopy(original))

print("\n4) Cambio de contraseña con el sobre: las entradas no se tocan")
antes = storage.load()
vault.change_password(key, "contraseña-nueva-2")
despues = storage.load()
ok("entradas y verificador idénticos byte a byte",
   antes["entries"] == despues["entries"] and antes["verifier"] == despues["verifier"])
ok("cambian solo la sal y wrapped_key",
   antes["kdf"]["salt"] != despues["kdf"]["salt"] and antes["wrapped_key"] != despues["wrapped_key"])
ok("la contraseña nueva abre (misma data_key) y la vieja no",
   vault.open_vault("contraseña-nueva-2") == key
   and lanza(vault.WrongPasswordError, lambda: vault.open_vault("contraseña-vieja-1")))

print("\n5) Costo: cambiar la contraseña frente a recifrar todas las entradas")
def mediana_ms(funcion, veces=3):
    tiempos = []
    for _ in range(veces):
        t0 = time.perf_counter(); funcion(); tiempos.append(time.perf_counter() - t0)
    return statistics.median(tiempos) * 1000

def recifrar_todo():
    nueva = crypto.new_data_key()
    for e in storage.load()["entries"]:
        claro = crypto.decrypt(key, e, e["id"].encode())
        crypto.encrypt(nueva, claro, e["id"].encode())

tam_base = storage.VAULT_PATH.stat().st_size
print("  entradas | tamaño JSON | cambiar contraseña | recifrar todas las entradas")
for n in (2, 100, 1000):
    while len(storage.load()["entries"]) < n:
        vault.add_entry(key, "servicio", "usuario", "contraseña-de-ejemplo")
    kib = storage.VAULT_PATH.stat().st_size / 1024
    cambio = mediana_ms(lambda: vault.change_password(key, "contraseña-nueva-2"))
    print(f"  {n:8d} | {kib:8.1f} KiB | {cambio:14.1f} ms | {mediana_ms(recifrar_todo):20.1f} ms")
n_final = len(storage.load()["entries"])
print(f"  bytes de JSON por entrada: {(storage.VAULT_PATH.stat().st_size - tam_base) / (n_final - 2):.0f}")