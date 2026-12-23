# 0005 Phase 1 batch: glitch map, below-threshold peaks, standard package formats, dev worktree

Date: 2026-12-14 (UTC). Status: accepted, pending gate.

## 1. Development worktree (process)

Problem: on 2026-12-13 the hunt stood idle from 23:44 because work in progress in C:\Vic made the
code-version guard refuse to start (correct behaviour, wrong set-up).
Decision: production runs only from C:\Vic (branch v2, always a gated commit). Development happens in a
git worktree, C:\VicDev (branch v2-dev), whose state/ and outbox/ are directory junctions to the shared
data. vic/config.py now separates CODE (the running checkout: settings file, git state, code hash, helper
scripts) from ROOT (the data home). A batch reaches production by merging v2-dev into v2 after tools/gate.py
passes on the exact commit; the supervisor then restarts the hunt on the new HEAD.

## 2. Below-threshold peaks for the threshold study (council improvement 2)

Decision 0004 found that SDE >= 8 discards strong injected signals on sparse multi-year coverage. To measure
better thresholds, analyze() now keeps the strongest first-pass periodogram peak (period, SNR, SDE) even when it
fails the thresholds. Migration 0004 adds injections.peak_period/peak_snr/peak_sde/peak_match (match = injected
period or its 1/2, 2x alias within 1%) and a nullpeaks table (inverted and scrambled copies). tools/threshold_study.py
reports recovery and null pass rate on an SNR x SDE grid, by baseline (<= 1 yr, > 1 yr), and the best grid point
whose null pass rate does not exceed the current one. No threshold changes in this batch: a change will be its
own decision once at least ~50 injections and ~50 null copies of production data exist.

## 3. Instrument-glitch map (council improvement 3)

Method (vic/glitch.py): all 17,897 non-catalogue signals (WEAK and CANDIDATE periodic, SINGLE) on 8,469
stars contribute their transit times, each signal weighted to count once in total, to histograms per
(sector, camera, 0.1 d) and spacecraft-wide. Cameras from the pointing table footprint (rank.cameras_geom,
consistent with ffi_sectors_geom by test). A bin is flagged when weight > max(5 x median, median + 6 sqrt(median), 3).
Result: 49 flagged bins; the strongest are spacecraft-wide events in sectors 18 (BTJD 1791.3), 35 (2266.4-2266.6)
and 74 (3312.9). Outputs: state/glitch/glitch_map.json, glitch_bins.ecsv.

Evaluation (tools/glitch_eval.py, state/glitch/eval.json; signals that built the map are scored leave-one-out):

| set | n | any transit in a flagged window | >= 50% of transits (would be vetoed) |
|---|---|---|---|
| truth-meter false alarms (inverted/scrambled) | 10 | 1 | 0 |
| injected planets recovered | 14 | 3 | 0 |
| pipeline CANDIDATE (periodic) | 334 | 60 | 0 |
| pipeline WEAK (periodic, first 2,000) | 2,000 | 742 | 5 (0.25%) |
| pipeline SINGLE events | 1,048 | 171 | 171 (16.3%) |

Interpretation: for periodic signals the veto removes almost nothing, so it cannot explain or fix false
periodic candidates. For single events, about one in six coincides with an instrument-wide event even after
removing its own contribution: the map is valuable for the Phase 3 single/duo-transit search.
Decision: the glitch fraction is measured and stored for every reviewed signal (fit.glitch_fraction) and every
new single event in a flagged window is labelled "instrument-event-window" in signals.flags. Rejection stays OFF
([glitch_veto] enabled = false): the truth set has no injected single events, so planet loss cannot yet be
measured. Revisit with Phase 3 injections. Bug found and fixed during evaluation: without a sector list the
fraction counted transits in every TESS sector, not only those observing the star.

## 4. Standard formats in candidate packages (council: data standards)

vic/formats.py writes data/ in each outbox package:
- hlsp_vic_tess_phot_tic<TIC>_lc.fits: FITS binary table (TIME = BJD_TDB - 2457000, FLUX, FLUX_ERR in ppm,
  PHASE, SECTOR) for the analysed window around each transit, with MAST HLSP and FITS time keywords (TIMESYS=TDB,
  TIMEREF=SOLARSYSTEM, BJDREFI=2457000), the fitted ephemeris, DISPOSIT='candidate', LICENSE, AI-use note, and
  FITS CHECKSUM/DATASUM.
- tic<TIC>_parameters.ecsv, _predicted_transits.ecsv, _in_transit_data.ecsv: ECSV 1.0 with units and metadata.
CSV copies remain for spreadsheets and ExoFOP. Full light curves are not repackaged (public at MAST; URLs listed).
Verified on an existing package (state/scratch, not the outbox): FITS verify passes, 15,151 rows.

## Tests and gate

13 unit tests pass (4 new: peak alias matching, glitch transit times, camera vs footprint agreement, FITS/ECSV
round trip). Gate: see docs/gate/ for the run on this commit.
