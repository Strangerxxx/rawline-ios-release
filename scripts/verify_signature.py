#!/usr/bin/env python3
import plistlib
import subprocess
import sys

REQUIRED = {
    "com.apple.developer.networking.networkextension": "packet-tunnel-provider",
    "com.apple.security.application-groups": "group.app.rawline.ios",
}


def signed_entitlements(bundle):
    output = subprocess.run(
        ["codesign", "-d", "--entitlements", "-", "--xml", bundle], stdout=subprocess.PIPE, check=True
    ).stdout
    return plistlib.loads(output) if output else {}


def main():
    if len(sys.argv) != 2:
        sys.exit(f"Usage: {sys.argv[0]} <Rawline.app>")
    app = sys.argv[1]

    if subprocess.run(["codesign", "--verify", "--deep", "--strict", "--verbose=2", app]).returncode != 0:
        sys.exit(f"codesign --verify --deep --strict failed for {app}")

    missing = False
    for bundle in (app, f"{app}/PlugIns/RawlineTunnel.appex", f"{app}/PlugIns/RawlineWidget.appex"):
        entitlements = signed_entitlements(bundle)
        for key, value in REQUIRED.items():
            if value not in entitlements.get(key, []):
                print(f"{bundle}: signed {key} does not contain {value}", file=sys.stderr)
                missing = True
    if missing:
        sys.exit(1)
    print("Signed entitlements of the app, tunnel and widget include the network extension and the app group")


if __name__ == "__main__":
    main()
