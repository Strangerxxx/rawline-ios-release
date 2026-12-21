#!/usr/bin/env python3
import base64
import sys

from app_store_connect import api


def main():
    if len(sys.argv) != 4:
        sys.exit(f"Usage: {sys.argv[0]} <profile name> <bundle id> <output path>")
    name, bundle_id, output = sys.argv[1:]

    response = api("GET", "/profiles", {"filter[name]": name, "include": "bundleId", "limit": "200"})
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
