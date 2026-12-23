# 0028 Gaia DR4: binaries and star sizes

Date: 2026-12-15 (UTC). Status: proposed, shadow only.

Gaia DR4 came out on 2026-12-02. `vic/gaia_dr4.py` maps each reviewed star from its DR3 to its DR4 number and stores the
velocities, orbits, eclipses and star sizes in the table `scores` (model `gaia-dr4`). Nothing that decides reads them.

## First look: 349 signals on 341 stars (SHORTLIST, CAUTION, OUTBOX, STRONG, UPDATE, CHECK_PRIOR)

| Status | Stars with a DR4 orbit at our period or double it |
|---|---|
| CAUTION | 25 |
| SHORTLIST | 8 (56245597, 196681768, 301233075, 421732632, 42205626, 48418928, 233728101, 363477121) |
| UPDATE | 1 (409696823) |
| OUTBOX, STRONG | 0 |

Where a velocity swing is given it is 10-71 km/s, the mark of a star, except TIC 363477121 (2.4 km/s).

Other outbox and STRONG stars to look at:
- TIC 470984719: binary with a 567 d orbit, 4.4 km/s. Already off target in 0016.
- TIC 445837596: weak astrometric orbit at 5.74 d, not our period. Already doubtful in 0016.
- TIC 220036349: weak astrometric orbit at 2.08 d (significance 2.9), not our period.
- TIC 160489326: accelerated proper motion, so probably a distant companion.
- TIC 76228620, 288390777, 274954711, 69052663: velocity not constant (p at most 0.001), no orbit given.

TIC 29778632 (GOLD): no companion in any table, constant velocity (p = 0.61, 29 visits), RUWE 0.94, radius 1.32 Rsun (DR3: 1.37).

## Defect found: assumed radius

37 of the 349 signals were sized with an assumed 1 Rsun. DR4 has a radius for the listed ones. For the outbox and STRONG leads:

| TIC | Status | Star (DR4, Rsun) | Planet before | Planet with DR4 |
|---|---|---|---|---|
| 38680704 | STRONG | 1.46 | 1.65 | 2.42 |
| 309616710 | STRONG | 0.86 | 2.89 | 2.47 |
| 198478908 | STRONG | 1.13 | 1.97 | 2.22 |
| 445858337 | OUTBOX | 0.81 | 2.92 | 2.36 |

## Correction (same day)

The first look skipped 12 outbox signals whose stored review had no Gaia number (the Gaia query had failed). Looked up by position: none
has a DR4 orbit at P or 2P. TIC 308096030 has a velocity swing of 160 km/s.

## Rule 0028, switch `dr4_binary`

A signal is rejected when its star has a DR4 velocity orbit at P or 2P (0.5%) with a companion of at least 0.10 solar masses.
The first draft (velocity swing above 1 km/s) would have rejected at least 14 confirmed planets and brown dwarfs. With the mass limit:

| Sample | Rejected |
|---|---|
| 1,419 KP/CP TOIs, 1,208 stars found in DR4 | 0 |
| CAUTION stars | 21 |
| SHORTLIST stars | 7 |
| UPDATE stars | 1 |

## Rule 0029, switch `dr4_radius`

The review uses the DR4 star size (FLAME, else GSP-Phot), then the old order. When Gaia does not answer, the review is postponed.

Both are off.

## Comparison on the scorecards of 2026-12-15 (`tools/dr4_compare.py`)

With both rules on: GOLD 1 of 1 and SILVER 24 of 24 keep their tier. Four SILVER signals gain a measured radius (S4).
19 BRONZE signals stay BRONZE; 15 BRONZE signals were not looked up (no longer in the review states listed above).

## Link with 0012 (2026-12-15)

Of 80 stars whose deep dips the old filter had cut, two became CANDIDATEs. Both are velocity binaries in DR4 at that period. Switch `dr4_binary` on no later than `transit_safe_filter`.
