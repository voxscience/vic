#!/bin/bash
OPS="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"   # this checkout's ops/ folder (code); outputs stay in the data folders
[ -f /var/lib/vic/state/FREEZE ] && { echo "frozen: no Zenodo drafts"; exit 0; }
# Build fresh Zenodo upload folders for every GOLD planet and create/refresh their UNPUBLISHED drafts (zenodo_api.py never publishes).
# Skipped quietly until the token exists. Called from run-hourly.sh when the GOLD set changes, and by hand.
TOKEN=~/.config/vic/zenodo_token; [ -f $TOKEN ] || exit 0
A=$OPS/actlog; D=/var/lib/vic/outbox/zenodo/$(date -u +%Y-%m-%d); PY=/opt/vic/venv/bin/python
G=$(python3 -c "import json; print(' '.join(map(str, json.load(open('/var/lib/vic/scoreboard/latest.json'))['live']['gold_list'])))")
[ -n "$G" ] || exit 0
rm -rf $D; mkdir -p $D
cd $OPS/publish && $PY -W ignore zenodo_drafts.py $D $G > $D/build.log 2>&1 || { $A "Error: Zenodo folder build failed" "see $D/build.log"; exit 1; }
$PY -W ignore zenodo_api.py draft $D/TIC* > $D/drafts.log 2>&1 || $A "Error: Zenodo draft update failed" "see $D/drafts.log"
cat $D/drafts.log
