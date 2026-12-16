# Demostración de Shamir sobre la bóveda. Ejecutar desde la raíz del proyecto:
#   uv run python scripts/demo_shamir.py
# Usa una carpeta temporal: NO toca tu vault.json real.
import itertools
import pathlib
import statistics
import tempfile
import time

from password_manager import shamir, storage, vault

storage.VAULT_PATH = pathlib.Path(tempfile.mkdtemp()) / "vault.json"

key = vault.create_vault("contraseña-original-1")
vault.add_entry(key, "gmail", "ana", "p1")

partes = vault.generate_shares(key)
print(f"Se generaron {len(partes)} partes; la primera empieza así:")
print("  ", partes[0][:40], "...")
print("   longitud de cada parte:", sorted({len(p) for p in partes}), "caracteres")

def micros(funcion, veces=200):
    tiempos = []
    for _ in range(veces):
        t0 = time.perf_counter(); funcion(); tiempos.append(time.perf_counter() - t0)
    return statistics.median(tiempos) * 1e6

pares = shamir.split(key, 5, 3)
print(f"   dividir en 5 partes: {micros(lambda: shamir.split(key, 5, 3)):.0f} µs | "
      f"recomponer con 3: {micros(lambda: shamir.combine(pares[:3])):.0f} µs\n")

# 1) Todas las combinaciones de k=3 partes recuperan; todas las de k-1=2 fallan
buenas = sum(vault.recover_key(list(c)) == key for c in itertools.combinations(partes, 3))
print(f"combinaciones de 3 partes que recuperan la clave: {buenas}/10")

def falla(c):
    try:
        vault.recover_key(list(c))
    except vault.RecoveryError:
        return True
    return False

malas = sum(falla(c) for c in itertools.combinations(partes, 2))
print(f"combinaciones de 2 partes que NO recuperan nada:  {malas}/10\n")

# 2) Una parte alterada se detecta con el verificador
k_, x, y = partes[1].split("-")
alterada = f"{k_}-{x}-{int(y, 16) ^ 1:x}"
try:
    vault.recover_key([partes[0], alterada, partes[2]])
except vault.RecoveryError:
    print("una parte alterada     -> RecoveryError")

# 3) Recuperar, poner contraseña nueva y comprobar que las partes siguen valiendo
rec = vault.recover_key(partes[:3])
vault.change_password(rec, "contraseña-nueva-2")
print("\nTras cambiar la contraseña:")
print("  abre con la nueva:              ", vault.open_vault("contraseña-nueva-2") == key)
print("  las partes antiguas siguen sirviendo:",
      vault.recover_key(partes[2:5]) == key)