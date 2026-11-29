#!/usr/bin/env bash
set -euo pipefail

remote="${1:-origin}"
branch="${2:-gh-pages}"
max_attempts="${3:-3}"

for attempt in $(seq 1 "$max_attempts"); do
  if git push "$remote" "HEAD:$branch"; then
    exit 0
  fi

  if [ "$attempt" -eq "$max_attempts" ]; then
    break
  fi
  echo "::warning::Catalog refresh push raced with a newer $branch update; rebasing the refresh commit on the latest branch (attempt $attempt/$max_attempts)."
  git fetch "$remote" "$branch"

  # A prior push may have succeeded despite a lost response. If the remote already
  # contains this commit, treat it as published rather than creating another commit.
  if git merge-base --is-ancestor HEAD FETCH_HEAD; then
    echo "Catalog refresh commit is already present on $remote/$branch."
    exit 0
  fi

  # Rebase only the generated refresh commit; never reset or force-push the branch.
  git rebase FETCH_HEAD
done

echo "::error::Could not publish the catalog refresh after $max_attempts safe attempts." >&2
exit 1
