#!/usr/bin/env python3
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


def make_token(key_path, key_id, issuer_id):
    now = int(time.time())
    header = {"alg": "ES256", "kid": key_id, "typ": "JWT"}
    payload = {"iss": issuer_id, "iat": now, "exp": now + 600, "aud": "appstoreconnect-v1"}
    signing_input = ".".join(b64url(json.dumps(part).encode()) for part in (header, payload))
    signature = subprocess.run(
        ["/usr/bin/openssl", "dgst", "-sha256", "-sign", key_path],
        input=signing_input.encode(),
        stdout=subprocess.PIPE,
    )
    if signature.returncode != 0:
        sys.exit(f"openssl could not sign the API token with {key_path}")
    return f"{signing_input}.{b64url(der_to_raw(signature.stdout))}"


def api_get(path, params, token):
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"App Store Connect API GET {path}: HTTP {error.code} {error.read().decode()}")


def main():
    if len(sys.argv) != 4:
        sys.exit(f"Usage: {sys.argv[0]} <profile name> <bundle id> <output path>")
    name, bundle_id, output = sys.argv[1:]
    token = make_token(
        require_env("API_KEY_PATH"),
        require_env("APP_STORE_CONNECT_KEY_ID"),
        require_env("APP_STORE_CONNECT_ISSUER_ID"),
    )

    response = api_get("/profiles", {"filter[name]": name, "include": "bundleId", "limit": "200"}, token)
    profiles = [profile for profile in response["data"] if profile["attributes"]["name"] == name]
    if len(profiles) != 1:
        sys.exit(f"Expected one provisioning profile named '{name}', found {len(profiles)}")
    profile = profiles[0]
    attributes = profile["attributes"]

    if attributes["profileState"] != "ACTIVE":
        sys.exit(f"Profile '{name}' is {attributes['profileState']}, expected ACTIVE")

    bundle_ids = {
        item["id"]: item["attributes"]["identifier"]
        for item in response.get("included", [])
        if item["type"] == "bundleIds"
    }
    profile_bundle_id = bundle_ids[profile["relationships"]["bundleId"]["data"]["id"]]
    if profile_bundle_id != bundle_id:
        sys.exit(f"Profile '{name}' is for bundle ID {profile_bundle_id}, expected {bundle_id}")

    with open(output, "wb") as file:
        file.write(base64.b64decode(attributes["profileContent"]))
    print(f"Profile '{name}' ({attributes['uuid']}, expires {attributes['expirationDate']}) for {bundle_id}")


if __name__ == "__main__":
    main()
