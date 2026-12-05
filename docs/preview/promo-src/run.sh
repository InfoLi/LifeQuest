#!/usr/bin/env bash
# usage: run.sh SEED  -> fresh demo save, server with that RNG seed, one recording into raw/
set -euo pipefail
P=/tmp/claude-1000/s/643342903430/scratchpad/promo
pid=$(ss -ltnp 2>/dev/null | grep ':8770' | grep -o 'pid=[0-9]*' | cut -d= -f2 || true)
[ -n "$pid" ] && kill $pid && sleep 1
rm -rf $P/data && cp -r $P/data-pristine $P/data
python3 -c "import sqlite3; c=sqlite3.connect('$P/data/lifequest.db'); c.execute('UPDATE event SET seen=1'); c.commit()"
cd $P && LQ_DATA_DIR=$P/data LQ_PASSWORD=dev LQ_COOKIE_SECURE=false LQ_STATIC_DIR=$HOME/.lq-build/frontend/dist \
  nohup ~/.venvs/lifequest/bin/python -I $P/serve.py "$1" > $P/server.log 2>&1 &
for i in $(seq 1 40); do curl -s 127.0.0.1:8770/api/health >/dev/null && break; sleep 0.25; done
mkdir -p $P/raw
~/.venvs/lq-tools/bin/python -u $P/rec.py $P/raw $P/data/lifequest.db
