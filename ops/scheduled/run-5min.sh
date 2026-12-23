#!/bin/bash
OPS="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"   # this checkout's ops/ folder (code); outputs stay in the data folders
# Every 5 minutes: rescore tiers (live release's tools/evidence_standard.py) and refresh latest.json so the dashboard shows the
# program's current state. Writes to a temp folder and swaps the files in atomically; history rows stay hourly (run-hourly.sh).
A=$OPS/actlog; S=/var/lib/vic/scoreboard; E=/var/lib/vic/state/evidence; T=/var/lib/vic/state/evidence-5min
export VIC_ROOT=/var/lib/vic
exec 8>$S/.rescore.lock; flock -n 8 || exit 0            # never alongside another rescore (hourly or 5-minute)
sets() { python3 -c "import json; l=json.load(open('$S/latest.json'))['live']; print(l['tiers_unique'], l.get('gold_list'))" 2>/dev/null; }
golds() { python3 -c "import json; l=json.load(open('$S/latest.json'))['live']; print(l.get('gold_list'), sorted(t for t,*_ in l.get('provisional',[])))" 2>/dev/null; }
before="$(sets)"; gb="$(golds)"
rm -rf $T; mkdir -p $T
cd /opt/vic/current && VIC_EVIDENCE_OUT=$T timeout 240 /opt/vic/venv/bin/python $OPS/scheduled/rescore_cached.py > $S/last-5min.txt 2>&1 \
  && [ -s $T/scorecards.json ] && for f in $T/*; do mv -f "$f" $E/; done \
  || { $A "Error: 5-minute tier rescore failed" "see $S/last-5min.txt"; exit 1; }
cd $S && timeout 120 /opt/vic/venv/bin/python $OPS/scheduled/scoreboard.py --latest-only > /dev/null 2>>$S/last-5min.txt || $A "Error: 5-minute scoreboard refresh failed" "see $S/last-5min.txt"
after="$(sets)"
[ "$before" != "$after" ] && $A "5-minute rescore: tiers changed" "now $after"
# the GOLD dossier and Zenodo drafts follow the GOLD/provisional set (this job usually sees a change first, so the hourly one would not)
if [ "$gb" != "$(golds)" ]; then
  cd $OPS/report && [ ! -f /var/lib/vic/state/FREEZE ] && timeout 900 /opt/vic/venv/bin/python -I gold_dossier.py > $S/last-dossier.txt 2>&1 && \
    $A "GOLD dossier rebuilt after the GOLD set changed (outbox, nothing sent)" "now $(golds)" || $A "Error: dossier rebuild failed" "see $S/last-dossier.txt"
  $OPS/publish/zenodo_sync.sh > $S/last-zenodo.txt 2>&1     # unpublished drafts only; no-op until the token exists
fi
exit 0
