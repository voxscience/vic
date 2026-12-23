#!/bin/bash
OPS="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"   # this checkout's ops/ folder (code); outputs stay in the data folders
# Hourly: rescore tiers (live release's tools/evidence_standard.py, unchanged criteria), then the scoreboard. Logs grading changes;
# rebuilds the GOLD dossier (outbox, sends nothing) when the GOLD or provisional set changes. Keeps the last 48 evidence copies.
A=$OPS/actlog; S=/var/lib/vic/scoreboard; E=/var/lib/vic/state/evidence; B=~/evidence-hourly
export VIC_ROOT=/var/lib/vic
exec 9>/var/lib/vic/scoreboard/.hourly.lock; flock -n 9 || exit 0          # never two runs at once
sets() { python3 -c "import json; l=json.load(open('$S/latest.json'))['live']; print(l['tiers_unique']); print(sorted(t for t,*_ in l.get('provisional',[])))" 2>/dev/null; }
golds() { python3 -c "import json; print(json.load(open('$S/latest.json'))['live'].get('gold_list'))" 2>/dev/null; }
before="$(golds) $(sets | tail -1)"; tb=$(sets | head -1)
mkdir -p $B && cp -a $E $B/evidence-$(date -u +%Y%m%dT%H%MZ) && ls -dt $B/evidence-* | tail -n +49 | xargs -r rm -rf
# K1 needs every outbox package in the archive cross-match: refresh it when a package is missing from it
cd /opt/vic/current && python3 -c "
import json,glob; have={o['sid'] for o in json.load(open('/var/lib/vic/state/archive_check.json'))}
need=[json.load(open(p))['signal_id'] for p in glob.glob('/var/lib/vic/outbox/*/manifest.json')]
raise SystemExit(0 if set(need)<=have else 1)" || { timeout 1500 /opt/vic/venv/bin/python tools/archive_check.py > $S/last-archive.txt 2>&1 && \
  $A "hourly: archive cross-match (K1) refreshed for new outbox packages" "$(tail -1 $S/last-archive.txt | cut -c1-90)" || $A "Error: archive cross-match failed" "see $S/last-archive.txt"; }
# A2: full-frame difference image (0016 method) for packages without one; waiting planets first (skipped if already running)
pgrep -f "measure/a2_new.py" >/dev/null || { PYTHONPATH=/opt/vic/current timeout 2400 /opt/vic/venv/bin/python $OPS/measure/a2_new.py > $S/last-a2.txt 2>&1; \
  n=$(grep -cE "ON_TARGET|OFF_TARGET|INCONCLUSIVE|NO_DATA" $S/last-a2.txt); [ "$n" -gt 0 ] && $A "hourly: full-frame difference images for $n new packages" "$(grep -oE "TIC [0-9]+ [A-Z_]+" $S/last-a2.txt | head -6 | tr '\n' ';')"; }
# D3 for planets that could still reach SILVER/GOLD (max 3 per hour); never while the live hunt is paused (a gate's timed step)
if ! vicctl status 2>/dev/null | grep -qE "^ +hunt +paused"; then
  timeout 3000 /opt/vic/venv/bin/python $OPS/measure/d3_new.py 3 > $S/last-d3.txt 2>&1
  grep -q "^TIC" $S/last-d3.txt && $A "hourly: D3 false-alarm tests" "$(grep "^TIC" $S/last-d3.txt | tr '\n' ';' | cut -c1-200)"
fi
# S5 secondary-eclipse false-alarm test (decision 0053), GOLD and provisional first, max 10 per hour (~20 s each)
timeout 900 /opt/vic/venv/bin/python $OPS/measure/sec_new.py 10 > $S/last-s5.txt 2>&1
grep -q "^TIC" $S/last-s5.txt && $A "hourly: S5 secondary-eclipse tests" "$(grep "^TIC" $S/last-s5.txt | tr '\n' ';' | cut -c1-200)"
flock -w 600 $S/.rescore.lock timeout 1500 /opt/vic/venv/bin/python tools/evidence_standard.py > $S/last-rescore.txt 2>&1 || \
  $A "Error: hourly tier rescore failed" "see $S/last-rescore.txt"
cd $S && flock -w 600 $S/.rescore.lock timeout 1500 /opt/vic/venv/bin/python $OPS/scheduled/scoreboard.py > last-run.txt 2>&1 || \
  $A "Error: hourly scoreboard run failed" "see $S/last-run.txt"
after="$(golds) $(sets | tail -1)"; ta=$(sets | head -1)
[ "$tb" != "$ta" ] && $A "hourly rescore: distinct planet tiers changed" "was $tb, now $ta"
if [ "$before" != "$after" ]; then
  $A "hourly rescore: GOLD or provisional GOLD set changed" "now GOLD+provisional: $after"
  cd $OPS/report && [ ! -f /var/lib/vic/state/FREEZE ] && timeout 1500 /opt/vic/venv/bin/python -I gold_dossier.py > $S/last-dossier.txt 2>&1 && \
    $A "GOLD dossier rebuilt after rescore (outbox, nothing sent)" "see outbox GOLD_DOSSIER_<date>" || $A "Error: dossier rebuild failed" "see $S/last-dossier.txt"
  $OPS/publish/zenodo_sync.sh > $S/last-zenodo.txt 2>&1   # unpublished drafts only; no-op until the token exists
fi
