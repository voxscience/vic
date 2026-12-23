# Recheck of six outbox leads with low ExoMiner++ scores

Date: 2026-12-15 (UTC).
full second review) and `tools/fpp.py`.

| TIC | Signal | Period (d) | Tier | ExoMiner++ | What the recheck found | Verdict |
|---|---|---|---|---|---|---|
| 308096030 | 27660 | 2.4381 | BRONZE | 0.001 | LEO: secondary eclipse and too large; Gaia velocity swings by 160 km/s; 18 Earth radii | eclipsing binary |
| 422771673 | 20717 | 6.9075 | BRONZE | 0.060 | star is 3.03 Suns, so 16 Earth radii; FPP 0.69-0.75, NFPP 0.15 (2 runs); on target | false positive likely |
| 20627022 | 26799 | 0.7196 | BRONZE | 0.000 | dimming 36-44" from the star in all 5 sectors; NFPP 0.81 (1 run) | nearby star |
| 259791932 | 22768 | 0.7762 | BRONZE | 0.009 | LEO: unphysical duration; NFPP 0.91 (1 run); image test inconclusive | nearby star likely |
| 96025853 | 10783 | 3.6028 | BRONZE | 0.010 | dimming 21-39" from the star in all 5 sectors; FPP 0.029, NFPP 0.0008 | nearby star |
| 470984719 | 9613 | 4.9515 | SILVER | 0.037 | dimming about 105" away in both sectors, image verdict inconclusive; star is a 567 d binary in Gaia DR4; FPP 0.0006 | doubtful, hold |

FPP values of one or two runs are incomplete: Linux had stopped the program for lack of memory (fixed the same day).

None of the six should be reported. TIC 96025853 and 470984719 pass TRICERATOPS and LEO: only the image test catches them. This supports
making the full-frame difference image a requirement for SILVER (decision 0016).

Marked the same day with `tools/hold_leads.py`: manifest status `DO_NOT_SEND` and the verdict in `reviews.reasons`. Tiers are unchanged. Old values: `/var/lib/vic/backup/hold-*/`.
