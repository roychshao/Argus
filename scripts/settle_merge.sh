#!/usr/bin/env bash
# settle_merge.sh — house knife-settlement merge, trailer-carrying (P-094 close, 12/07).
#
# Usage: scripts/settle_merge.sh <branch> "<message-subject>"
#
# Law: every settlement merge of this repo runs through this script (or the
# identical inline command below) so the merge commit carries the house
# trailer verbatim:
#   Co-authored-by: Hermes Agent <noreply@nousresearch.com>
# Direct commits already comply via per-command `git -c` author flags; plain
# `git merge --no-ff <branch>` without -m did NOT — 30 such merges landed up
# to 0221206 (inventory: docs/evidence/v010-p094/inventory.txt). All are
# pinned by tags or cascading descendants: recorded, never rewritten.
set -euo pipefail

TRAILER="Co-authored-by: Hermes Agent <noreply@nousresearch.com>"
AUTHOR_FLAGS=(-c "user.name=Roy" -c "user.email=roych.shao@gmail.com")

if [ $# -ne 2 ]; then
  echo "usage: $(basename "$0") <branch> <message>" >&2
  exit 2
fi

branch=$1
message=$2

if [ -n "$(git status --porcelain)" ]; then
  echo "settle_merge: refusing — working tree is dirty (commit/settle first)" >&2
  exit 1
fi

# The exact inline equivalent of this script is:
#   git -c user.name=Roy -c user.email=roych.shao@gmail.com merge --no-ff <branch> \
#     -m "merge(vX): <subject>

# Co-authored-by: Hermes Agent <noreply@nousresearch.com>"
git "${AUTHOR_FLAGS[@]}" merge --no-ff "$branch" -m "${message}

${TRAILER}"
