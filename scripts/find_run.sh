#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 <owner/repo> <tag>" >&2
  exit 1
fi
repo=$1
tag=$2
scripts=$(dirname "$0")

if ! tag_commit=$(gh api "repos/$repo/commits/refs/tags/$tag" --jq .sha); then
  echo "Tag $tag not found in $repo" >&2
  exit 1
fi

matches=$(gh api "repos/$repo/actions/workflows/ios.yml/runs?event=push&status=success&branch=$tag" \
  --jq ".workflow_runs[] | select(.head_sha == \"$tag_commit\") | \"\(.id) \(.run_number)\"")
if [[ -z "$matches" ]]; then
  echo "No successful ios.yml run in $repo for the push of tag $tag at $tag_commit" >&2
  exit 1
fi
if [[ "$matches" == *$'\n'* ]]; then
  echo "More than one successful ios.yml run in $repo for tag $tag at $tag_commit (id, run number):" >&2
  echo "$matches" >&2
  exit 1
fi
read -r run_id run_number <<<"$matches"

"$scripts/verify_run.sh" "$repo" "$tag" "$run_id" >&2
echo "$run_number"
