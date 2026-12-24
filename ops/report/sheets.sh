#!/bin/bash
OPS="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"   # this checkout's ops/ folder (code); outputs stay in the data folders
# Vetting sheets (TFOP-style, reporting only) for the GOLD planets and the two published records.
O=/var/lib/vic/outbox/vetting_sheets; mkdir -p $O
(cat ~/m3/gold7.txt; echo "275509464 7.010912 x") | while read t p s; do
  VIC_ROOT=/var/lib/vic timeout 1500 nice -n 5 /opt/vic/venv/bin/python -W ignore $OPS/report/vetting_sheet.py $t $p $O > $O/TIC$t.log 2>&1 \
    && echo "TIC $t ok $(tail -1 $O/TIC$t.log)" || echo "TIC $t FAILED"
done
touch $O/done
