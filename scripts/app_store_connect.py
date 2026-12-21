import base64
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.appstoreconnect.apple.com/v1"


def require_env(name):
    value = os.environ.get(name, "")
    if not value:
        sys.exit(f"{name} is not set")
    return value


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def read_der_integer(der, offset):
    if der[offset] != 0x02:
        raise ValueError("ECDSA signature: expected an INTEGER")
    length = der[offset + 1]
    end = offset + 2 + length
    return int.from_bytes(der[offset + 2 : end], "big"), end


def der_to_raw(der):
    # openssl writes ECDSA-Sig-Value (DER SEQUENCE of r and s); JWS ES256 wants r || s, 32 bytes each.
    if der[0] != 0x30 or der[1] != len(der) - 2:
        raise ValueError("ECDSA signature: expected a short DER SEQUENCE")
    r, offset = read_der_integer(der, 2)
    s, _ = read_der_integer(der, offset)
    return r.to_bytes(32, "big") + s.to_bytes(32, "big")


def make_token():
    key_path = require_env("API_KEY_PATH")
    now = int(time.time())
    header = {"alg": "ES256", "kid": require_env("APP_STORE_CONNECT_KEY_ID"), "typ": "JWT"}
    payload = {"iss": require_env("APP_STORE_CONNECT_ISSUER_ID"), "iat": now, "exp": now + 600, "aud": "appstoreconnect-v1"}
    signing_input = ".".join(b64url(json.dumps(part).encode()) for part in (header, payload))
    signature = subprocess.run(
        ["/usr/bin/openssl", "dgst", "-sha256", "-sign", key_path],
        input=signing_input.encode(),
        stdout=subprocess.PIPE,
    )
    if signature.returncode != 0:
        sys.exit(f"openssl could not sign the API token with {key_path}")
    return f"{signing_input}.{b64url(der_to_raw(signature.stdout))}"


def api(method, path, params=None, body=None):
    url = f"{API}{path}"
    if params:
        url += f"?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(
        url,
        data=None if body is None else json.dumps(body).encode(),
        method=method,
        headers={"Authorization": f"Bearer {make_token()}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request) as response:
            content = response.read()
    except urllib.error.HTTPError as error:
        sys.exit(f"App Store Connect API {method} {path}: HTTP {error.code} {error.read().decode()}")
    return json.loads(content) if content else None
