from password_manager import cli, crypto, vault


def main() -> None:
    try:
        cli.run()
    except KeyboardInterrupt:
        print("\nPrograma interrumpido por el usuario.")
    except vault.CorruptVaultError:
        print("[ERROR] vault.json está dañado o tiene un formato no válido.")
    except crypto.DecryptionError:
        print("[ERROR] Hay datos alterados en la bóveda; no se pudieron descifrar.")
