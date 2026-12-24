# 0014 One reporting format and the searchable-dwarf sample

Date: 2026-12-15 (UTC). Status: proposed.

Every report starts with the same line, for all stars and for three samples:

    N vetted (C, R_FA), K known TOIs, M new; S SILVER; G GOLD

- C: recovered share of injected planets with expected SNR of at least 9, with the number of injections.
- R_FA: 1 - expected false alarms / N, from scrambled copies of the same sample. Without any escape it is a limit, not a value.
- Searchable dwarf: G < 14, parallax/error > 5, log g > 3.5, contamination < 0.5, RUWE <= 1.4. A star with an unknown value is
  not a member. Subsamples: Teff < 3900 K, and at least 5 sectors.
- Values: TIC 8 (MAST) and Gaia DR3 RUWE, by the TIC's Gaia source id (`vic/sample.py`, table `star_props`).
- A DR2 id that changed in DR3 leaves RUWE unknown, so the sample loses a few real members.
