# 0031 TGLC light curves for faint stars

Date: 2026-12-15 (UTC). Status: not adopted.

Proposal: use TGLC light curves (Han & Brandt 2023) for stars fainter than Tmag 13.5, switch `tglc_faint`.

**Availability.** The archive at MAST holds TGLC for sectors 1-11 only (none for 12-14 or any later sector sampled), at 30 minutes.

**Test.** `tools/faint_track.py`: 40 stars (Tmag 13.5-16), the same 30-minute sectors, four injected planets (3-14 Earth radii, 0.6-12 d) per star,
one inverted and one scrambled copy, with `cadence_count` and `transit_safe_filter` on.

| | TESS-SPOC | TGLC |
|---|---|---|
| Injected | 160 | 160 |
| Found | 125 | 111 |
| Kept as CANDIDATE | 111 | 96 |
| False CANDIDATEs | 0 | 0 |

TGLC kept more planets on 2 stars and fewer on 13 (difference -15, 95% range -24 to -6). Its noise is 1.24 times higher (median), and no
magnitude range favours it. 929 stars had to be tried to find 40 with both products.

**A first run is void.** It compared 30-minute TGLC with 2-minute SPOC data on 38 of 40 stars (86 found against 109).

**Decision.** Keep TESS-SPOC. No code reads the switch `tglc_faint`; it stays off. Not tested: stars that have no SPOC light curve at all, where TGLC could
add targets. Look again if TGLC is published for later sectors.
