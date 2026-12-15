import platform
import subprocess
from getpass import getpass

from password_manager import vault

MIN_PASSWORD_LENGTH = 8


def clear_console():
    command = "cls" if platform.system() == "Windows" else "clear"
    subprocess.run(command, shell=True, check=False)

def new_password() -> str:
    while True:
        password = getpass("Ingrese la nueva contraseña: ")
        if len(password) < MIN_PASSWORD_LENGTH:
            print(f"[ERROR] Usa al menos {MIN_PASSWORD_LENGTH} caracteres")
        elif password != getpass("Confirme la contraseña: "):
            print("[ERROR] Las contraseñas no coinciden")
        else:
            return password

def create_vault_flow() -> bytes:
    password = new_password()
    return vault.create_vault(password)

def open_vault_flow() -> bytes | None:
    for _ in range(3):
        password = getpass("Contraseña maestra: ")
        try:
            return vault.open_vault(password)
        except vault.WrongPasswordError:
            print("Contraseña incorrecta")
    print("Demasiados intentos")
    return None

def list_entries_flow(key: bytes) -> list | None:
    entries = vault.list_entries(key)
    if not entries:
        print("\nLa bóveda está vacía")
        return
    for i, e in enumerate(entries, start=1):
        print(f"{i}. {e['service']} ({e['username']})")
    print()
    return entries

def pick_entry(key: bytes) -> dict | None:
    entries = list_entries_flow(key)
    if entries is None:
        return None
    choice = input("Entrada: ").strip()
    if not choice.isdigit() or not 1 <= int(choice) <= len(entries):
        print("\nNúmero no válido.\n")
        return None
    return entries[int(choice) - 1]

def view_entry_flow(key: bytes) -> None:
    entry = pick_entry(key)
    if entry is None:
        return
    print(f"\nServicio:   {entry['service']}")
    print(f"Usuario:    {entry['username']}")
    print(f"Contraseña: {entry['password']}\n")

def add_entry_flow(key: bytes) -> None:
    service = input("Servicio: ").strip()
    username = input("Usuario: ").strip()
    password = getpass("Contraseña: ")
    if not service or not password:
        print("[ERROR] El servicio y la contraseña son obligatorios")
        return
    vault.add_entry(key, service, username, password)
    clear_console()
    print("Entrada guardada\n")

def edit_flow(key: bytes) -> None:
    entry = pick_entry(key)
    if entry is None:
        return
    print("\nEnter para conservar el valor actual")
    service = input(f"Servicio [{entry['service']}]: ").strip() or entry["service"]
    username = input(f"Usuario [{entry['username']}]: ").strip() or entry["username"]
    password = getpass("Contraseña nueva: ") or entry["password"]
    vault.update_entry(key, entry["id"], service, username, password)
    print("\nEntrada actualizada\n")

def delete_flow(key: bytes) -> None:
    entry = pick_entry(key)
    if entry is None:
        return
    confirm = input(f"\n¿Eliminar '{entry['service']}' ({entry['username']})? [s/N]: ")
    if confirm.strip().lower() != "s":
        print("\nCancelado\n")
        return
    vault.delete_entry(entry["id"])
    print("\nEntrada eliminada\n")

def shares_flow(key: bytes) -> None:
    shares = vault.generate_shares(key)
    print(f"\nSe generaron {len(shares)} partes. Guarda cada una por separado, "
          "en sitios o personas distintos:\n")
    for i, share in enumerate(shares, start=1):
        print(f"Parte {i}: {share}")
    print(f"\nCon {vault.SHARES_THRESHOLD} partes cualquiera podrá abrir la bóveda sin contraseña\n")

def recover_flow() -> bytes | None:
    try:
        first = input("Parte 1: ")
        k = vault.shares_needed(first)
        texts = [first] + [input(f"Parte {i}: ") for i in range(2, k + 1)]
        data_key = vault.recover_key(texts)
    except vault.RecoveryError:
        print("\nLas partes no permiten recuperar la bóveda.")
        return None

    print("\nClave recuperada. Define una contraseña maestra nueva")
    vault.change_password(data_key, new_password())
    return data_key

def run():
    if vault.vault_exists():
        key = open_vault_flow()
        if key is None and input("¿Recuperar con partes? [s/N]: ").strip().lower() == "s":
            key = recover_flow()
    else:
        key = create_vault_flow()

    if key is None:
        return

    clear_console()

    while True:
        print("=== MENÚ PRINCIPAL ===" \
        "\n1) Lista de entradas" \
        "\n2) Ver entrada" \
        "\n3) Añadir entrada" \
        "\n4) Editar entrada" \
        "\n5) Eliminar entrada" \
        "\n6) Generar partes para recuperación de contraseña" \
        "\n7) Salir")

        opcion = input("\nSelecciona una opción: ").strip()

        clear_console()

        match opcion:
            case "1":
                list_entries_flow(key)
            case "2":
                view_entry_flow(key)
            case "3":
                add_entry_flow(key)
            case "4":
                edit_flow(key)
            case "5":
                delete_flow(key)
            case "6":
                shares_flow(key)
            case "7":
                return
            case _:
                print("Opción no válida")
