#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 3 ]]; then
  echo "Usage: $0 <owner/repo> <tag> <output file>" >&2
  exit 1
fi
repo=$1
tag=$2
output=$3

if ! draft=$(gh api "repos/$repo/releases/tags/$tag" --jq .draft); then
  echo "No published release for tag $tag in $repo" >&2
  exit 1
fi
if [[ "$draft" != false ]]; then
  echo "Release $tag in $repo is a draft" >&2
  exit 1
fi

gh api "repos/$repo/releases/tags/$tag" --jq '.body // ""' > "$output"
if [[ -z "$(tr -d '[:space:]' < "$output")" ]]; then
  echo "Release $tag in $repo has an empty description; it is needed as What to Test" >&2
  exit 1
fi

echo "Release $tag in $repo is published; its description becomes What to Test"
