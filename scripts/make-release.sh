#!/usr/bin/env bash
# Build the server package: release/lifequest-<version>.tar.gz (+ .sha256 and the agent README).
# The web app is built here, so the server only needs Docker (no Node.js).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VER="$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['version'])" "$ROOT/frontend/package.json")"
NAME="lifequest-$VER"

bash "$ROOT/scripts/build-web.sh"
DIST="$HOME/.lq-build/frontend/dist"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
STAGE="$TMP/$NAME"
mkdir -p "$STAGE/deploy"
rsync -a --exclude __pycache__ --exclude '*.pyc' "$ROOT/backend/app/" "$STAGE/app/"
rsync -a "$DIST/" "$STAGE/static/"
cp "$ROOT/backend/requirements.txt" "$STAGE/requirements.txt"
cp "$ROOT/deploy/Dockerfile.release" "$STAGE/Dockerfile"
cp "$ROOT/docker-compose.yml" "$ROOT/.env.example" "$STAGE/"
cp "$ROOT/deploy/nginx-lifequest.conf" "$STAGE/deploy/"
sed "s/{{VERSION}}/$VER/g" "$ROOT/deploy/README-server.md" > "$STAGE/README.md"
printf '.env\n*.md\ndeploy\n' > "$STAGE/.dockerignore"
echo "$VER" > "$STAGE/VERSION"

OUT="$ROOT/release"
mkdir -p "$OUT"
tar -C "$TMP" --owner=0 --group=0 --numeric-owner --mode='u+rwX,go+rX,go-w' --sort=name -czf "$OUT/$NAME.tar.gz" "$NAME"
(cd "$OUT" && sha256sum "$NAME.tar.gz" > "$NAME.tar.gz.sha256")
cp "$STAGE/README.md" "$OUT/给服务器agent的部署说明-$VER.md"
ls -la "$OUT"
