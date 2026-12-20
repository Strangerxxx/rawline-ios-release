#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 3 ]]; then
  echo "Usage: $0 <owner/repo> <tag> <run id>" >&2
  exit 1
fi
repo=$1
tag=$2
run_id=$3

if ! fields=$(gh api "repos/$repo/actions/runs/$run_id" \
  --jq '[.repository.full_name, .path, .event, .head_branch, .head_sha] | @tsv'); then
  echo "Run $run_id not found in $repo" >&2
  exit 1
fi
IFS=$'\t' read -r run_repo workflow event head_branch head_sha <<<"$fields"

if ! tag_commit=$(gh api "repos/$repo/commits/refs/tags/$tag" --jq .sha); then
  echo "Tag $tag not found in $repo" >&2
  exit 1
fi
echo "Tag $tag of $repo points to $tag_commit"

mismatch=0
expect() {
  if [[ "$2" != "$3" ]]; then
    echo "Run $run_id: $1 is '$2', expected '$3'" >&2
    mismatch=1
  fi
}
expect repository "$run_repo" "$repo"
expect "workflow file" "$workflow" .github/workflows/ios.yml
expect event "$event" push
expect "triggering ref" "$head_branch" "$tag"
expect "head commit" "$head_sha" "$tag_commit"
if [[ $mismatch -ne 0 ]]; then
  exit 1
fi

echo "Run $run_id built tag $tag with .github/workflows/ios.yml"
