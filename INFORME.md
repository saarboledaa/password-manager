# Mini gestor de contraseñas con cifrado en sobre y recuperación por Shamir
 
**Proyecto 16, variante B** · Criptografía y Seguridad Informática

## 1. Objetivo y alcance
 
El enunciado pide un gestor de contraseñas por consola que derive una clave con Argon2 a partir de la contraseña del usuario y cifre cada entrada con AES-GCM o ChaCha20-Poly1305. Se implementó eso (crear, abrir, listar, ver, añadir, editar y eliminar entradas) y se añadieron dos extensiones:
 
1. **Cifrado en sobre:** las entradas se cifran con una clave de datos aleatoria, y la contraseña solo protege esa clave.
2. **Recuperación con Shamir:** la clave de datos se reparte en 5 partes, de las cuales bastan 3 para abrir la bóveda sin contraseña y fijar una nueva.

## 2. Diseño
 
**Arquitectura.** Cuatro capas con responsabilidades separadas: `cli` (interfaz) → `vault` (lógica de la bóveda) → `crypto`, `storage` y `shamir` (criptografía, archivo JSON y reparto de secretos). La interfaz nunca ve claves ni formatos; solo recibe errores con significado (`WrongPasswordError`, `RecoveryError`, `CorruptVaultError`).
 
**Cifrado de las entradas.** AES-256-GCM con la librería `cryptography`. Cada entrada completa (servicio, usuario y contraseña) se serializa y se cifra como una unidad, con un **nonce aleatorio de 96 bits nuevo en cada cifrado** (también al editar). Se usa el `id` de la entrada, aleatorio y en claro, como dato asociado autenticado (AAD).
 
**Derivación de la contraseña.** Argon2id (3 iteraciones, 4 carriles, 64 MiB), con sal aleatoria de 16 bytes. Sal y parámetros se guardan en el archivo, de modo que cambiar los valores por defecto no impide abrir bóvedas antiguas.
 
**Cifrado en sobre.** Dos claves con funciones distintas:
 
| Clave | Origen | Función | ¿Se guarda? |
|---|---|---|---|
| `data_key` | 32 bytes aleatorios, generados al crear la bóveda | Cifra las entradas y el verificador | Solo cifrada (`wrapped_key`) |
| `kek` | Argon2id(contraseña, sal) | Cifra la `data_key` | Nunca; se vuelve a derivar |
 
```
contraseña ──Argon2id──► kek ──AES-GCM──► data_key ──AES-GCM──► entradas
```
 
**Formato de `vault.json`:** `kdf` (sal y parámetros), `wrapped_key` (el sobre), `verifier` (texto fijo cifrado con la `data_key`) y `entries` (cada una con `id`, `nonce` y `ciphertext`). Con solo el archivo se ven sal, parámetros, nonces, bloques cifrados e `id`; ningún servicio, usuario ni contraseña. El guardado es atómico (archivo temporal y renombrado), y al leer se valida la estructura y los límites de los parámetros antes de usarlos.

## 3. Recuperación con Shamir
 
Shamir se aplica sobre la `data_key` y no sobre la contraseña ni la `kek`. El secreto de 256 bits es el término independiente de un polinomio de grado 2 sobre el campo primo `2^521 - 1`, con coeficientes aleatorios tomados de `secrets`. Las partes son los puntos del polinomio en `x = 1..5`, y la recomposición usa interpolación de Lagrange en `x = 0`. Cada parte se codifica como `k-x-y` (unos 134 caracteres) y **no se guarda en ningún archivo**.
 
La recuperación sigue este flujo: recomponer la `data_key` → validarla descifrando el verificador → pedir una contraseña nueva → volver a envolver la **misma** `data_key` con una `kek` nueva. Las entradas no se recifran.

## 4. Resultados
 
### 4.1 Verificación
 
El repositorio incluye dos scripts de demostración, uno por cada parte del trabajo, que comprueban cada propiedad y se reproducen con un comando (ver `README.md`). Todas las comprobaciones se superan.
 
| Script | Propiedad verificada | Resultado |
|---|---|---|
| `demo_envelope.py` | Confidencialidad: servicio, usuario, contraseña y `data_key` no aparecen en `vault.json` | Correcto |
| `demo_envelope.py` | Integridad: alterar un bit, cambiar un `id` o intercambiar los bloques de dos entradas | Error de descifrado en los 3 casos, nunca datos incorrectos |
| `demo_envelope.py` | Nonce: 20 ediciones con el mismo contenido | 20 nonces distintos |
| `demo_envelope.py` | Cambio de contraseña | Entradas y verificador idénticos byte a byte; solo cambian la sal y `wrapped_key` |
| `demo_shamir.py` | Recuperación con Shamir | **10 de 10** combinaciones de 3 partes recuperan la clave y **10 de 10** combinaciones de 2 fallan |
| `demo_shamir.py` | Parte alterada; partes tras cambiar la contraseña | La parte alterada se detecta; las partes antiguas siguen valiendo |

### 4.2 Mediciones
 
Medidas por `demo_envelope.py` y `demo_shamir.py` con los parámetros reales de Argon2, en un entorno Linux (los valores absolutos varían con el equipo; mediana de 3 ejecuciones):
 
| Entradas | Tamaño del JSON | Cambiar la contraseña | Recifrar todas las entradas |
|---|---|---|---|
| 2 | 0,8 KiB | 119 ms | 0,0 ms |
| 100 | 24 KiB | 125 ms | 0,4 ms |
| 1 000 | 238 KiB | 153 ms | 4,1 ms |
 
Cada entrada ocupa unos **243 bytes** en el JSON. En Shamir, dividir en 5 partes o recomponer con 3 tarda **microsegundos** (unos 4 y 6 µs), y cada parte mide 134 o 135 caracteres.

## 5. Análisis
 
**El sobre no acelera el cambio de contraseña; lo hace posible sin tocar los datos.** El coste de `change_password` es casi constante (entre 120 y 150 ms, dominado por la derivación de la clave) e independiente del número de entradas. Pero recifrar 1 000 entradas con una clave nueva solo costaría unos 4 ms, así que **a esta escala el ahorro de tiempo es nulo**. Las ventajas del sobre son estructurales:
 
1. La `data_key` es **estable**, y eso es lo que permite que las partes de Shamir sigan valiendo tras un cambio de contraseña. Sin sobre, la clave dependería de la contraseña y las partes quedarían inservibles.
2. Cambiar la contraseña modifica solo `kdf` y `wrapped_key`: una escritura pequeña, sin riesgo de dejar la bóveda a medias con entradas cifradas bajo claves distintas.
3. Hay **dos caminos independientes** hacia la misma clave (la contraseña o 3 partes).
 
**Reutilización de nonces.** Con nonces aleatorios de 96 bits y una misma clave, la probabilidad de colisión tras `q` cifrados es menor que `q² / 2^97`: unos `6·10⁻²²` para 10 000 cifrados y `1,2·10⁻¹⁰` en el límite de `2^32` que fija NIST. Para un gestor personal es despreciable. Si un nonce se repitiera, AES-GCM perdería confidencialidad e integridad, y por eso cada edición genera uno nuevo.
 
**Integridad.** El `id` como AAD liga cada bloque cifrado a su posición lógica. Sin él, alguien con acceso al archivo podría intercambiar bloques entre entradas y el descifrado seguiría funcionando.
 
**Shamir.** Con `k-1` partes hay exactamente un polinomio consistente para cada posible secreto, así que todos son igual de probables: la seguridad es incondicional. Shamir **no detecta por sí mismo partes erróneas**: un error pequeño devuelve 32 bytes basura sin avisar. Por eso se mantiene el verificador (`vault-ok` cifrado con la `data_key`), que descarta cualquier clave recompuesta incorrecta, incluidas las partes alteradas o de otro reparto.

## 6. Conclusiones
 
Se construyó un gestor funcional que cumple el enunciado (Argon2id, AES-GCM, cifrado por entrada, crear y editar) y se verificó mediante dos scripts reproducibles que comprueban integridad, recuperación y coste. El cifrado en sobre separa la clave que protege los datos de la clave derivada de la contraseña, y ese desacople es lo que hace viable la recuperación con Shamir sin recifrar nada. Las mediciones muestran que el beneficio del sobre es de diseño y no de rendimiento. Como trabajo futuro quedan la rotación de la `data_key`, el bloqueo por inactividad y sustituir la implementación de Shamir por una auditada.