#!/bin/bash
OPS="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"   # this checkout's ops/ folder (code); outputs stay in the data folders
# TRICERATOPS with 20 runs (was 5) for each GOLD planet: tighter FPP/NFPP means and spreads for the public records.
# Runs on copies of the packages (the live package's 5-run result is untouched); 2 at a time (peak ~10 GB each); after the gate.
A=$OPS/actlog; O=/var/lib/vic/state/fpp20; mkdir -p $O
while pgrep -f "tools/gate.py" >/dev/null; do sleep 120; done
run() {   # tic sid
  t=$1; s=$2; d=$O/TIC${t}_$s; rm -rf $d; cp -a /var/lib/vic/candidates/packages/TIC${t}_$s $d; rm -f $d/triceratops_fpp.json
  cc=none; [ "$t" = 306990399 ] && cc=/var/lib/vic/state/imaging/cc_TIC306990399_TOI5034I-cc20230527-832_sensitivity.csv
  ( cd /var/lib/vic/state/triceratops && env VIC_ROOT=/var/lib/vic MALLOC_ARENA_MAX=2 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
      MKL_NUM_THREADS=1 nice -n 5 /opt/vic/venv-tri/bin/python -u /opt/vic/current/tools/fpp.py $d $t $cc TESS 20 ) > $d.log 2>&1
  if [ -f $d/triceratops_fpp.json ]; then
    r=$(python3 -c "import json;d=json.load(open('$d/triceratops_fpp.json'));print(f\"FPP {d['FPP_mean']:.4f} +/- {d.get('FPP_std') or 0:.4f}, NFPP {d['NFPP_mean']:.1e}, {len(d.get('runs',[]))} runs\")")
    $A "TRICERATOPS 20-run result for TIC $t (GOLD)" "$r"
  else $A "Error: TRICERATOPS 20-run failed for TIC $t" "see state/fpp20/TIC${t}_$s.log"; fi
}
$A "Started TRICERATOPS 20-run refinement for the 7 GOLD planets (was 5 runs)" "2 at a time, about 8 h; results in state/fpp20"
while read t p s; do
  while [ $(jobs -r | wc -l) -ge 2 ]; do sleep 30; done
  run $t $s &
done < ~/m3/gold7.txt
wait; touch $O/done
