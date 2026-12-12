import base64
import hashlib
import hmac
import json
import time


class InvalidToken(ValueError):
    pass


def _encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def create_token(user_id, role, secret, ttl_seconds):
    header = _encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = _encode(json.dumps({"sub": user_id, "role": role, "exp": int(time.time()) + ttl_seconds}, separators=(",", ":")).encode())
    signing_input = f"{header}.{payload}"
    signature = hmac.new(secret.encode(), signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{_encode(signature)}"


def read_token(token, secret):
    try:
        header, payload, signature = token.split(".")
        header_data = json.loads(base64.urlsafe_b64decode(header + "=" * (-len(header) % 4)))
        if not isinstance(header_data, dict) or header_data.get("alg") != "HS256":
            raise InvalidToken("Unsupported token algorithm")
        signing_input = f"{header}.{payload}"
        expected = _encode(hmac.new(secret.encode(), signing_input.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            raise InvalidToken("Invalid token signature")
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if not isinstance(claims, dict) or not isinstance(claims.get("sub"), int) or claims.get("exp", 0) <= time.time():
            raise InvalidToken("Expired or invalid token")
        return claims
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
        if isinstance(error, InvalidToken):
            raise
        raise InvalidToken("Malformed token") from error
