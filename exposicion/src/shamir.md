---
marp: true
theme: default
math: katex
paginate: true
title: Recuperación de llave con Shamir Secret Sharing
style: |
  section {
    font-family: Arial, sans-serif;
    font-size: 25px;
    padding: 42px 58px;
    color: #202b36;
  }
  h1 { color: #17365D; font-size: 1.32em; margin-bottom: 0.45em; }
  h2 { color: #24527A; font-size: 1.04em; }
  strong { color: #17365D; }
  table { font-size: 0.82em; }
  pre { font-size: 0.62em; }
  code { font-size: 0.9em; }
  blockquote { border-left: 5px solid #24527A; background: #f3f6fa; padding: 0.5em 0.9em; }
  .math-small { font-size: 0.88em; }
---

<!-- _class: portada -->
<!-- _paginate: false -->

# Recuperacion por medio de Shamir Secret Sharing

---

# 1. Construcción del polinomio general

Para repartir un secreto $s$ con un umbral de recuperación $k$, construimos un polinomio aleatorio de grado $k-1$:

$$
f(x)=s+a_1x+a_2x^2+\cdots+a_{k-1}x^{k-1}\pmod p
$$

| Símbolo | Significado |
|---|---|
| $s$ | Secreto que queremos repartir. |
| $k$ | Número mínimo de partes necesarias para recuperarlo. |
| $a_1,\ldots,a_{k-1}$ | Coeficientes aleatorios del polinomio. |
| $p$ | Número primo que define el campo finito. |
| $k-1$ | Grado del polinomio. |

---

# 2. El secreto está en $f(0)$

Evaluamos el polinomio general en $x=0$. Todos los términos que contienen $x$ desaparecen:

$$
\begin{aligned}
f(0)&=s+a_1(0)+a_2(0)^2+\cdots\\
&=s
\end{aligned}
$$

$$\boxed{f(0)=s}$$

**Objetivo de la reconstrucción:** recuperar el valor del polinomio en $x=0$. Ese valor es el secreto.

---

# 3. Ejemplo: construimos un polinomio

Queremos repartir el secreto $s=5$ entre $n=5$ partes y permitir que cualquier $k=3$ lo recupere. Para facilitar las cuentas, usamos $p=17$.

Como $k=3$, el grado del polinomio es $k-1=2$:

$$
f(x)=5+a_1x+a_2x^2\pmod{17}
$$

Para el ejemplo elegimos estos coeficientes:

$$a_1=3\qquad a_2=2$$

Por tanto:

$$\boxed{f(x)=5+3x+2x^2\pmod{17}}$$

---

# 4. Generación de partes: fórmula general

Una vez definido $f(x)$, lo evaluamos en $n$ valores distintos de $x$.

$$\boxed{P_i=(x_i,y_i)=(i,f(i)),\quad i=1,\ldots,n}$$

- $x_i$: posición asignada a la parte $i$.
- $y_i=f(x_i)$: resultado del polinomio en esa posición.
- Cada participante recibe un punto $(x_i,y_i)$, no el secreto directamente.

**En general:** $n$ determina cuántas partes se generan; $k$ determina cuántas se necesitan para reconstruir.

---

# 5. Ejemplo: calculamos las partes

Usamos el polinomio:

$$f(x)=5+3x+2x^2\pmod{17}$$

**Primera parte: sustituimos $x=1$**

$$
\begin{aligned}
f(1)&=5+3(1)+2(1)^2\\
&=5+3+2\\
&=10\pmod{17}
\end{aligned}
$$

Así, la primera parte es $P_1=(1,10)$.

---
Calculamos las otras partes
$$
f(2)=19\equiv 2\pmod{17}
$$
$$
\boxed{P_2=(2,2)}
$$
$$
f(3)=32\equiv 15\pmod{17}
$$
$$
\boxed{P_3=(3,15)}
$$
$$
f(4)=49\equiv 15\pmod{17}
$$
$$
\boxed{P_4=(4,15)}
$$
$$
f(5)=70\equiv 2\pmod{17}
$$
$$
\boxed{P_5=(5,2)}
$$

---

# 6. Reconstrucción: fórmula general de Lagrange

Con $k$ puntos distintos $(x_i,y_i)$, la interpolación de Lagrange reconstruye el polinomio:

$$
\boxed{f(x)=\sum_{i=1}^{k}y_iL_i(x)\pmod p}
$$

Cada polinomio auxiliar se define como:

$$
\boxed{
L_i(x)=\prod_{\substack{j=1\\j\ne i}}^{k}
\frac{x-x_j}{x_i-x_j}
}
$$

- $i$ identifica el punto cuyo auxiliar estamos construyendo.
- $j$ recorre los demás puntos, excluyendo el punto $i$.
- $x_i$ y $x_j$ son coordenadas $x$ de los puntos seleccionados.
- $y_i$ es la coordenada $y$ del punto $i$.

---

# 7. Polinomios auxiliares: evaluamos en cero

Como el secreto es $f(0)$, evaluamos la fórmula de Lagrange directamente en cero:

$$
\boxed{s=f(0)=\sum_{i=1}^{k}y_iL_i(0)\pmod p}
$$

Cada auxiliar queda:

$$
\boxed{
L_i(0)=\prod_{\substack{j=1\\j\ne i}}^{k}
\frac{-x_j}{x_i-x_j}\pmod p
}
$$

**¿Qué significan los índices?**

- $x_i$: coordenada del punto cuyo auxiliar estamos calculando.
- $x_j$: coordenadas de los otros puntos seleccionados.

Usaremos las tres primeras partes: $(1,10)$, $(2,2)$ y $(3,15)$. Por tanto, $x_1=1$, $x_2=2$ y $x_3=3$.

---

# 8. Auxiliar del primer punto: $L_1(0)$

El punto principal es el primero: $x_1=1$. Los otros puntos tienen $x_2=2$ y $x_3=3$.

$$
\begin{aligned}
L_1(0)&=\frac{0-x_2}{x_1-x_2}\cdot\frac{0-x_3}{x_1-x_3}\\[4pt]
&=\frac{0-2}{1-2}\cdot\frac{0-3}{1-3}\\[4pt]
&=\frac{(-2)(-3)}{(-1)(-2)}\\[4pt]
&=\frac{6}{2}\pmod{17}
\end{aligned}
$$

En módulo 17, $2^{-1}=9$, porque $2\cdot9\equiv1\pmod{17}$.

$$
L_1(0)=6\cdot9=54\equiv\boxed{3}\pmod{17}
$$

---

# 9. Auxiliar del segundo punto: $L_2(0)$

El punto principal es el segundo: $x_2=2$. Los otros puntos tienen $x_1=1$ y $x_3=3$.

$$
\begin{aligned}
L_2(0)&=\frac{0-x_1}{x_2-x_1}\cdot\frac{0-x_3}{x_2-x_3}\\[4pt]
&=\frac{0-1}{2-1}\cdot\frac{0-3}{2-3}\\[4pt]
&=\frac{(-1)(-3)}{(1)(-1)}\\[4pt]
&=\frac{3}{-1}\pmod{17}
\end{aligned}
$$

El inverso modular de -1 es 16:

$$
L_2(0)=3\cdot16=48\equiv\boxed{14}\pmod{17}
$$

---

# 10. Auxiliar del tercer punto: $L_3(0)$

El punto principal es el tercero: $x_3=3$. Los otros puntos tienen $x_1=1$ y $x_2=2$.

$$
\begin{aligned}
L_3(0)&=\frac{0-x_1}{x_3-x_1}\cdot\frac{0-x_2}{x_3-x_2}\\[4pt]
&=\frac{0-1}{3-1}\cdot\frac{0-2}{3-2}\\[4pt]
&=\frac{(-1)(-2)}{(2)(1)}\\[4pt]
&=\frac{2}{2}\pmod{17}
\end{aligned}
$$

El inverso modular de 2 es 9:

$$
L_3(0)=2\cdot9=18\equiv\boxed{1}\pmod{17}
$$

---

# 11. Recuperamos el secreto con los auxiliares

Ya calculamos los tres auxiliares:

$$
\boxed{L_1(0)=3,\quad L_2(0)=14,\quad L_3(0)=1}
$$

Las partes seleccionadas aportan estos valores: $y_1=10$, $y_2=2$ y $y_3=15$.

$$
\begin{aligned}
s&=y_1L_1(0)+y_2L_2(0)+y_3L_3(0)\\
&=10(3)+2(14)+15(1)\\
&=30+28+15\\
&=73\equiv\boxed{5}\pmod{17}
\end{aligned}
$$

**Recuperamos el secreto original: $s=5$.**

---

# 12. Implementación: parámetros utilizados

La configuración está distribuida entre `shamir.py` y `vault.py`:

```python
# shamir.py
PRIME = 2**521 - 1

# vault.py
SHARES_TOTAL = 5
SHARES_THRESHOLD = 3
```

| Parámetro | Valor | Función |
|---|---:|---|
| Campo primo $p$ | $2^{521}-1$ | Módulo de las operaciones. |
| Total $n$ | 5 | Partes generadas. |
| Umbral $k$ | 3 | Partes necesarias. |
| Secreto | 256 bits | `data_key` del gestor. |

La `data_key` tiene 256 bits. El primo de 521 bits permite representarla como un entero dentro del campo.

---

# 13. Evaluación eficiente: método de Horner

Para evaluar el polinomio, el código utiliza el **método de Horner**.

Para el polinomio cuadrático del ejemplo:

$$f(x)=s+a_1x+a_2x^2$$

Horner lo reescribe así:

$$\boxed{f(x)=((a_2x+a_1)x+s)\pmod p}$$

Implementación:

```python
y = 0
for c in reversed(coeffs):
    y = (y * x + c) % PRIME
```

Los coeficientes están guardados como `[s, a1, a2]` y se recorren en orden inverso. Así se evalúa el polinomio aplicando el módulo en cada paso.

---

# 14. Implementación: `split()`

`split()` convierte el secreto a entero, genera los coeficientes aleatorios y calcula los puntos del polinomio.

```python
def split(secret: bytes, n: int, k: int) -> list[tuple[int, int]]:
    ...
    coeffs = [s] + [secrets.randbelow(PRIME) for _ in range(k - 1)]
    shares = []
    for x in range(1, n + 1):
        y = 0
        for c in reversed(coeffs):  # método de Horner
            y = (y * x + c) % PRIME
        shares.append((x, y))
    return shares
```

**Correspondencia:** `s` es el término independiente; se generan $k-1$ coeficientes aleatorios y se evalúa el polinomio para $x=1,\ldots,n$.

---

# 15. Implementación: `combine()`

`combine()` aplica Lagrange directamente en $x=0$. Para cada punto calcula el numerador y el denominador del auxiliar; `pow(den, -1, PRIME)` obtiene el inverso modular.

```python
def combine(shares: list[tuple[int, int]], length: int = 32) -> bytes:
    ...
    secret = 0
    for i, (xi, yi) in enumerate(shares):
        num, den = 1, 1
        for j, (xj, _) in enumerate(shares):
            if i != j:
                num = num * (-xj) % PRIME
                den = den * (xi - xj) % PRIME
        secret = (secret + yi * num * pow(den, -1, PRIME)) % PRIME
    ...
```