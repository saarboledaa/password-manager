import secrets

PRIME = 2**521 - 1

def split(secret: bytes, n: int, k: int) -> list[tuple[int, int]]:
    if not 2 <= k <= n <= 255:
        raise ValueError("Se requiere 2 <= k <= n <= 255")
    s = int.from_bytes(secret, "big")
    if s >= PRIME:
        raise ValueError("Secreto demasiado grande")

    coeffs = [s] + [secrets.randbelow(PRIME) for _ in range(k - 1)]
    shares = []
    for x in range(1, n + 1):
        y = 0
        for c in reversed(coeffs):  # método de Horner
            y = (y * x + c) % PRIME
        shares.append((x, y))
    return shares

def encode_share(share: tuple[int, int], k: int) -> str:
    x, y = share
    return f"{k}-{x}-{y:x}"

def decode_share(text: str) -> tuple[int, tuple[int, int]]:
    try:
        k, x, y = text.strip().split("-")
        return int(k), (int(x), int(y, 16))
    except ValueError:
        raise ValueError("Formato de parte no válido") from None

def combine(shares: list[tuple[int, int]], length: int = 32) -> bytes:
    xs = [x for x, _ in shares]
    if len(set(xs)) != len(xs):
        raise ValueError("Hay partes repetidas")

    secret = 0
    for i, (xi, yi) in enumerate(shares):
        num, den = 1, 1
        for j, (xj, _) in enumerate(shares):
            if i != j:
                num = num * (-xj) % PRIME
                den = den * (xi - xj) % PRIME
        secret = (secret + yi * num * pow(den, -1, PRIME)) % PRIME

    if secret.bit_length() > length * 8:
        raise ValueError("Las partes no son consistentes")
    return secret.to_bytes(length, "big")
