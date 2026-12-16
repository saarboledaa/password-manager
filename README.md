# Gestor de contraseñas por consola
 
Mini gestor de contraseñas para terminal, escrito en Python. Proyecto 16 (variante B) de *Criptografía y Seguridad Informática*.
 
- **Derivación de clave:** Argon2id.
- **Cifrado de cada entrada:** AES-256-GCM, con nonce aleatorio propio y el `id` de la entrada como dato asociado (AAD).
- **Cifrado en sobre:** las entradas se cifran con una clave de datos aleatoria (`data_key`); la contraseña maestra solo protege esa clave.
- **Recuperación con Shamir (5 partes, bastan 3):** permite abrir la bóveda sin contraseña y fijar una nueva.

## Requisitos

- Python **3.14 o superior**
- [`uv`](https://docs.astral.sh/uv/)
 
Funciona igual en Windows, macOS y Linux. No necesita permisos de administrador ni servicios externos.

## Instalación y ejecución
 
Primero obtén el código y entra en la carpeta del proyecto (la que contiene `pyproject.toml`):
 
```bash
git clone <URL-DEL-REPOSITORIO>
cd <carpeta-del-proyecto>
```
1. **Instala uv** (si ya lo tienes, salta este paso):

   https://docs.astral.sh/uv/getting-started/installation/

2. **Instala las dependencias y ejecuta:**
 
   ```bash
   uv sync
   uv run password-manager
   ```
   `uv sync` crea el entorno virtual `.venv`, instala `cryptography` y deja el proyecto instalado en modo editable. Si el `.python-version` del proyecto no está disponible en tu máquina, uv descarga esa versión de Python por su cuenta.

## Uso
 
### Primera ejecución
 
Si no existe `vault/vault.json`, el programa pide una **contraseña maestra** (mínimo 8 caracteres, con confirmación) y crea la bóveda.
 
### Siguientes ejecuciones
 
Pide la contraseña maestra, con **3 intentos**. Si fallan los tres, ofrece **recuperar con partes** (ver más abajo).
 
### Menú principal
 
| Opción | Acción |
|---|---|
| 1 | Lista de entradas (servicio y usuario; no muestra contraseñas) |
| 2 | Ver una entrada, con su contraseña |
| 3 | Añadir entrada (servicio y contraseña obligatorios) |
| 4 | Editar entrada (Enter conserva el valor actual) |
| 5 | Eliminar entrada (pide confirmación) |
| 6 | Generar las partes de recuperación |
| 7 | Salir |
 
La contraseña y la contraseña maestra se escriben sin eco. La pantalla se limpia entre acciones.
 
### Recuperación con Shamir
 
1. **Genera las partes** desde la opción 6 con la bóveda abierta. Se muestran **5 partes**; con **cualquier 3** se puede recuperar.
2. **Guarda cada parte por separado**, en lugares o personas distintos. El programa **no las guarda en ningún archivo**.
3. **Si olvidas la contraseña**, falla tres veces, responde `s` a "¿Recuperar con partes?", pega 3 partes y define una contraseña nueva. Las entradas no se tocan.

## Estructura del proyecto
 
```
.
├── src/password_manager/
│   ├── __init__.py    # arranca el CLI y traduce errores a mensajes
│   ├── cli.py         # interfaz
│   ├── crypto.py      # Argon2id y AES-GCM
│   ├── shamir.py      # reparto de secretos de Shamir (campo primo 2^521 - 1)
│   ├── storage.py     # lectura y guardado atómico del JSON
│   └── vault.py       # lógica de la bóveda: sobre, entradas, recuperación
│ 
├── scripts/           # verificación y mediciones para el informe  
│ 
├── .gitignore
├── .python-version
├── INFORME.md
├── pyproject.toml
├── README.md
└── uv.lock
```
 
Capas: `cli → vault → crypto / storage / shamir`. La interfaz solo habla con `vault`; este coordina los módulos de bajo nivel.
 
## Formato de `vault/vault.json`
 
```json
{
  "kdf": {"salt": "...", "iterations": 3, "lanes": 4, "memory_cost": 65536},
  "wrapped_key": {"nonce": "...", "ciphertext": "..."},
  "verifier": {"nonce": "...", "ciphertext": "..."},
  "entries": [{"id": "a1b2c3d4e5f60718", "nonce": "...", "ciphertext": "..."}]
}
```
 
| Campo | Contenido |
|---|---|
| `kdf` | Sal y parámetros de Argon2id para derivar la clave envolvente (`kek`) desde la contraseña |
| `wrapped_key` | La `data_key` cifrada con la `kek` |
| `verifier` | Texto fijo cifrado con la `data_key`; valida una clave recuperada con Shamir |
| `entries` | Cada entrada completa (servicio, usuario y contraseña) cifrada con la `data_key`. Solo el `id`, aleatorio, va en claro |
 
Argon2id se guarda con sus parámetros, por lo que cambiar los valores por defecto no impide abrir bóvedas antiguas.