#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 3 ]]; then
  echo "Usage: $0 <Rawline.app> <keychain> <profiles dir>" >&2
  exit 1
fi
app=$1
keychain=$2
profiles=$3
scripts=$(dirname "$0")

identity=$(security find-identity -v -p codesigning "$keychain" | awk '/"Apple Distribution: / { print $2 }')
if [[ -z "$identity" || "$identity" == *$'\n'* ]]; then
  echo "Expected exactly one Apple Distribution identity in $keychain" >&2
  exit 1
fi

sign() {
  codesign --force --sign "$identity" --keychain "$keychain" "$@"
}

sign_with_profile() {
  local bundle=$1 bundle_id=$2
  local profile="$profiles/$bundle_id.mobileprovision"
  local entitlements="$profiles/$bundle_id.entitlements"
  "$scripts/entitlements.py" "$profile" "$bundle_id" "$entitlements"
  cp "$profile" "$bundle/embedded.mobileprovision"
  sign --entitlements "$entitlements" "$bundle"
}

# dotglob: hidden entries must fail the check too; nullglob: no Frameworks folder means nothing to sign.
shopt -s dotglob nullglob
for framework in "$app/Frameworks"/*; do
  if [[ "$framework" != *.framework || ! -d "$framework" ]]; then
    echo "$framework is not a .framework bundle" >&2
    exit 1
  fi
  sign "$framework"
done
sign_with_profile "$app/PlugIns/RawlineTunnel.appex" app.rawline.ios.tunnel
sign_with_profile "$app/PlugIns/RawlineWidget.appex" app.rawline.ios.widget
sign_with_profile "$app" app.rawline.ios
