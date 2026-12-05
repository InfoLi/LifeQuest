#!/usr/bin/env bash
# Local dev helper: the project folder can't hold node_modules (no symlink support),
# so sources are synced into ~/.lq-build/frontend and built there.
set -euo pipefail
SRC="$(cd "$(dirname "$0")/../frontend" && pwd)"
WORK="$HOME/.lq-build/frontend"
mkdir -p "$WORK"
rsync -a --delete --exclude node_modules --exclude dist "$SRC/" "$WORK/"
cd "$WORK"
[ -d node_modules ] || npm ci
npm run build
echo "built: $WORK/dist"
