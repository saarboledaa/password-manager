---
marp: true
theme: default
paginate: true
size: 16:9
style: |
  section { font-size: 33px; padding: 45px 70px; }
  h1 { color: #1f3d5c; font-size: 1.55em; }
  h2 { color: #2f5f8f; }
  table { font-size: 0.8em; }
  th { background: #2f5f8f; color: #fff; }
  code { font-size: 0.85em; }
  pre { font-size: 0.82em; }
  section.portada { text-align: center; justify-content: center; }
  section.portada h1 { font-size: 2em; }
  section.final { text-align: center; justify-content: center; background: #1f3d5c; color: #fff; }
  section.final h1, section.final h2 { color: #fff; }
---

<!-- _class: portada -->
<!-- _paginate: false -->

# Gestor de contraseñas por consola

Argon2id · AES-GCM · Cifrado en sobre · Shamir

**Proyecto 16, variante B**
Criptografía y Seguridad Informática

Santiago Arboleda Acevedo · Elian David Velandia Riveros

---

# Qué construimos

**Lo que pide el enunciado**
- Derivar una clave con **Argon2** desde la contraseña del usuario
- Cifrar **cada entrada** con **AES-GCM**
- Crear y editar entradas

**Lo que añadimos**
- **Cifrado en sobre:** la contraseña protege una clave de datos aleatoria
- **Recuperación con Shamir:** 5 partes, bastan 3

---

# Qué hace la aplicación

| Opción | Acción |
|---|---|
| 1 · 2 | Listar y ver entradas |
| 3 · 4 · 5 | Añadir, editar y eliminar |
| 6 | Generar las partes de recuperación |
| 7 | Salir |

Primera ejecución: crea la bóveda. Siguientes: pide la contraseña (3 intentos) y, si falla, ofrece **recuperar con partes**.

---

# Arquitectura por capas

```
cli.py ──► vault.py ──┬──► crypto.py    Argon2id, AES-GCM
 (interfaz)  (lógica) ├──► storage.py   archivo vault.json
                      └──► shamir.py    reparto de secretos
```

- La interfaz **solo habla con `vault`**: nunca ve claves ni formatos
- `vault` coordina y traduce fallos a errores con sentido
  (`WrongPasswordError`, `RecoveryError`)
- Cambiar el formato o el algoritmo no toca la interfaz

---

# El código en números

| Archivo | Responsabilidad | Líneas |
|---|---|---|
| `cli.py` | Menú y flujos del usuario | 162 |
| `vault.py` | Bóveda: sobre, entradas, recuperación | 139 |
| `shamir.py` | Reparto de secretos | 47 |
| `crypto.py` | Argon2id y AES-GCM | 44 |
| `storage.py` | Lectura y guardado atómico del JSON | 19 |

Una sola dependencia: `cryptography` (≥ 44). Python ≥ 3.10.
`uv sync` → `uv run password-manager`

---

# Criptografía base

**Contraseña → clave:** Argon2id con sal aleatoria de 16 bytes
(3 iteraciones, 4 carriles, 64 MiB)

**Cada entrada:** AES-256-GCM
- Entrada completa cifrada: servicio, usuario y contraseña
- **Nonce aleatorio nuevo** en cada cifrado (también al editar)
- El **`id`** de la entrada va como dato autenticado (AAD): cambiarlo o intercambiar bloques **rompe el descifrado**

---

# Qué se guarda en disco

```json
{
  "kdf":         { "salt": "...", "iterations": 3, "lanes": 4, ... },
  "wrapped_key": { "nonce": "...", "ciphertext": "..." },
  "verifier":    { "nonce": "...", "ciphertext": "..." },
  "entries": [ { "id": "a1b2...", "nonce": "...", "ciphertext": "..." } ]
}
```

Con solo el archivo se ve sal, nonces y bloques cifrados.
**Ningún servicio, usuario ni contraseña.** Solo el `id` (aleatorio) va en claro.

---

# Valor agregado 1 · Cifrado en sobre

Dos claves con trabajos distintos:

- **`data_key`**: 32 bytes aleatorios, **cifra las entradas**
- **`kek`**: sale de la contraseña con Argon2id, **solo cifra la `data_key`**

Cambiar la contraseña **no obliga a recifrar** las entradas.

*Lo explica a fondo Elian*

---

# Valor agregado 2 · Recuperación con Shamir

- La `data_key` se reparte en **5 partes**
- **Cualquier 3** la reconstruyen; con 2 no se sabe nada
- Si se olvida la contraseña: 3 partes → clave nueva, **sin tocar las entradas**
- Las partes **no se guardan** en ningún archivo

*Lo explica a fondo Santiago*

---

<!-- _class: final -->
<!-- _paginate: false -->

# Implementación
