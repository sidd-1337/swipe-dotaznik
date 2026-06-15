"""Vygeneruje RSA klíčový pár pro podpis JWT (RS256).

Použití (z adresáře backend/):
    python scripts/generate_jwt_keys.py            # vytvoří keys/jwt_private.pem + keys/jwt_public.pem
    python scripts/generate_jwt_keys.py --force    # přepíše existující klíče

Privátní klíč se NIKDY necommituje (viz .gitignore). V produkci (Railway) lze
klíče předat přes env proměnné JWT_PRIVATE_KEY / JWT_PUBLIC_KEY (celé PEM).
"""

import argparse
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

BACKEND_DIR = Path(__file__).resolve().parent.parent
KEYS_DIR = BACKEND_DIR / "keys"
PRIVATE_PATH = KEYS_DIR / "jwt_private.pem"
PUBLIC_PATH = KEYS_DIR / "jwt_public.pem"


def generate(force: bool = False) -> None:
    if PRIVATE_PATH.exists() and not force:
        print(f"Klíče už existují ({PRIVATE_PATH}). Pro přepsání spusť s --force.")
        return

    KEYS_DIR.mkdir(parents=True, exist_ok=True)

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    PRIVATE_PATH.write_bytes(private_pem)
    PUBLIC_PATH.write_bytes(public_pem)

    print("Vygenerováno:")
    print(f"  {PRIVATE_PATH}")
    print(f"  {PUBLIC_PATH}")
    print("Privátní klíč necommitovat (je v .gitignore).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generátor RSA klíčů pro JWT RS256.")
    parser.add_argument("--force", action="store_true", help="přepsat existující klíče")
    generate(force=parser.parse_args().force)
