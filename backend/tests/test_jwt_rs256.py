"""Test: JWT podpis RS256 (asymetrický).

Ověřuje:
- round-trip access/refresh tokenu (sub, type)
- hlavička algoritmu je RS256
- expirovaný token vrací None
- alg:none token vrací None (odmítnutí "none" útoku)
- HS256 token podepsaný VEŘEJNÝM klíčem vrací None (odmítnutí záměny algoritmu, NF-08)
- token podepsaný cizím privátním klíčem vrací None
"""

import base64
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jose import jwt

from test_helpers import TestRunner  # nastaví sys.path na backend/

from app.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    _private_key,
    _public_key,
)

T = TestRunner("jwt_rs256")

T.section("TEST: JWT RS256 PODPIS A OVĚŘENÍ")

T.subsection("Konfigurace")
T.check(
    settings.ALGORITHM == "RS256",
    f"ALGORITHM = RS256: got {settings.ALGORITHM}",
    f"Očekáváno RS256, je {settings.ALGORITHM}",
)

T.subsection("Round-trip access/refresh")
access = create_access_token("user-123")
payload = decode_token(access)
T.check(
    payload is not None and payload.get("sub") == "user-123" and payload.get("type") == "access",
    "access token round-trip: sub a type=access sedí",
    f"access round-trip selhal: {payload}",
)

refresh = create_refresh_token("user-123")
payload_r = decode_token(refresh)
T.check(
    payload_r is not None and payload_r.get("type") == "refresh",
    "refresh token round-trip: type=refresh",
    f"refresh round-trip selhal: {payload_r}",
)

hdr = jwt.get_unverified_header(access)
T.check(
    hdr.get("alg") == "RS256",
    f"hlavička alg = RS256: got {hdr.get('alg')}",
    f"Očekávána RS256 hlavička, je {hdr}",
)

T.subsection("Bezpečnost: odmítnutí neplatných/zfalšovaných tokenů")

# Manipulovaný podpis
tampered = access[:-3] + ("abc" if access[-3:] != "abc" else "xyz")
T.check(decode_token(tampered) is None, "manipulovaný podpis → None", "manipulovaný token NEodmítnut!")

# Expirovaný token (podepsaný správným privátním klíčem, exp v minulosti)
expired = jwt.encode(
    {"sub": "user-123", "type": "access", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
    _private_key(),
    algorithm="RS256",
)
T.check(decode_token(expired) is None, "expirovaný token → None", "expirovaný token NEodmítnut!")


def _b64(d):
    return base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()


# alg:none
none_token = _b64({"alg": "none", "typ": "JWT"}) + "." + _b64({"sub": "attacker", "type": "access"}) + "."
T.check(decode_token(none_token) is None, "alg:none token → None (odmítnutí 'none')", "alg:none NEodmítnut!")

# HS256-token zfalšovaný HMAC z veřejného klíče (klasická záměna algoritmu, NF-08).
# Pozn.: jose odmítne PODEPSAT asymetrickým klíčem jako HMAC (sama o sobě ochrana),
# takže útočníkův token sestavíme ručně přes hmac a ověříme, že ho decode_token zamítne.
_pub = _public_key()
_hdr = _b64({"alg": "HS256", "typ": "JWT"})
_pld = _b64({"sub": "attacker", "type": "access"})
_signing_input = f"{_hdr}.{_pld}".encode()
_sig = base64.urlsafe_b64encode(
    hmac.new(_pub.encode(), _signing_input, hashlib.sha256).digest()
).rstrip(b"=").decode()
forged_hs = f"{_hdr}.{_pld}.{_sig}"
T.check(
    decode_token(forged_hs) is None,
    "HS256-token (HMAC z veřejného klíče) → None (NF-08)",
    "HS256 záměna algoritmu NEodmítnuta: KRITICKÉ!",
)

# Token podepsaný cizím privátním klíčem
other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
other_pem = other.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption(),
).decode()
forged_rs = jwt.encode({"sub": "attacker", "type": "access"}, other_pem, algorithm="RS256")
T.check(decode_token(forged_rs) is None, "token cizím privátním klíčem → None", "cizí klíč NEodmítnut!")

T.summary()
