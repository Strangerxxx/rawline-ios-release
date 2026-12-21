#!/usr/bin/env python3
import sys

from app_store_connect import api

BUNDLE_ID = "app.rawline.ios"
GROUP_NAME = "Public"
WHAT_TO_TEST_LIMIT = 4000


def find_app_id():
    apps = api("GET", "/apps", {"filter[bundleId]": BUNDLE_ID})["data"]
    apps = [app for app in apps if app["attributes"]["bundleId"] == BUNDLE_ID]
    if len(apps) != 1:
        sys.exit(f"Expected one app with bundle ID {BUNDLE_ID}, found {len(apps)}")
    return apps[0]["id"]


def find_valid_build_id(app_id, label, version, build_number):
    params = {
        "filter[app]": app_id,
        "filter[version]": build_number,
        "filter[preReleaseVersion.version]": version,
        "filter[preReleaseVersion.platform]": "IOS",
    }
    builds = api("GET", "/builds", params)["data"]
    if len(builds) != 1:
        sys.exit(f"Expected one build {label} in App Store Connect, found {len(builds)}")
    state = builds[0]["attributes"]["processingState"]
    if state == "PROCESSING":
        sys.exit(f"Build {label} is not processed yet (PROCESSING)")
    if state != "VALID":
        sys.exit(f"Build {label} processing state is {state}, expected VALID")
    return builds[0]["id"]


def set_what_to_test(app_id, build_id, text):
    locales = [item["attributes"]["locale"] for item in api("GET", f"/apps/{app_id}/betaAppLocalizations")["data"]]
    if not locales:
        sys.exit("The app's test information has no locales to write What to Test for")
    existing = {
        item["attributes"]["locale"]: item["id"]
        for item in api("GET", f"/builds/{build_id}/betaBuildLocalizations")["data"]
    }
    for locale in locales:
        if locale in existing:
            body = {
                "data": {"type": "betaBuildLocalizations", "id": existing[locale], "attributes": {"whatsNew": text}}
            }
            api("PATCH", f"/betaBuildLocalizations/{existing[locale]}", body=body)
            print(f"What to Test ({locale}): updated")
        else:
            body = {
                "data": {
                    "type": "betaBuildLocalizations",
                    "attributes": {"locale": locale, "whatsNew": text},
                    "relationships": {"build": {"data": {"type": "builds", "id": build_id}}},
                }
            }
            api("POST", "/betaBuildLocalizations", body=body)
            print(f"What to Test ({locale}): created")


def add_to_group(app_id, build_id):
    params = {"filter[app]": app_id, "filter[name]": GROUP_NAME, "filter[isInternalGroup]": "false"}
    groups = [group for group in api("GET", "/betaGroups", params)["data"] if group["attributes"]["name"] == GROUP_NAME]
    if len(groups) != 1:
        sys.exit(f"Expected one external TestFlight group named {GROUP_NAME}, found {len(groups)}")
    group_id = groups[0]["id"]
    if api("GET", "/builds", {"filter[id]": build_id, "filter[betaGroups]": group_id})["data"]:
        print(f"Group {GROUP_NAME}: build already in the group")
        return
    api("POST", f"/betaGroups/{group_id}/relationships/builds", body={"data": [{"type": "builds", "id": build_id}]})
    print(f"Group {GROUP_NAME}: build added")


def submit_for_review(build_id):
    submissions = api("GET", "/betaAppReviewSubmissions", {"filter[build]": build_id})["data"]
    if submissions:
        print(f"Beta App Review: already submitted, state {submissions[0]['attributes']['betaReviewState']}")
        return
    body = {
        "data": {
            "type": "betaAppReviewSubmissions",
            "relationships": {"build": {"data": {"type": "builds", "id": build_id}}},
        }
    }
    submission = api("POST", "/betaAppReviewSubmissions", body=body)["data"]
    print(f"Beta App Review: submitted, state {submission['attributes']['betaReviewState']}")


def main():
    if len(sys.argv) != 4:
        sys.exit(f"Usage: {sys.argv[0]} <version> <build number> <what to test file>")
    version, build_number, text_path = sys.argv[1:]
    label = f"{version} ({build_number})"
    with open(text_path, encoding="utf-8") as file:
        text = file.read().strip()[:WHAT_TO_TEST_LIMIT]

    app_id = find_app_id()
    build_id = find_valid_build_id(app_id, label, version, build_number)
    print(f"Build {label}: {build_id}, VALID")
    set_what_to_test(app_id, build_id, text)
    add_to_group(app_id, build_id)
    submit_for_review(build_id)


if __name__ == "__main__":
    main()
