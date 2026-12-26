# Lessons learned

Each entry: what happened, the evidence, the lesson, and where it is now enforced. Newest first. Modelled on the NASA Lessons
Learned Information System format (event, lesson, recommendation). Added to whenever a failure, a wrong diagnosis or a surprise
teaches something that should change how the work is done.

## 2026-12-23

**L1. A clean pass from a new checker is a reason to test the checker.** B4 reported 197 of 197 packages consistent on its first
run. Before trusting it, a mutation test planted a 0.1% period error and a 1.5-sigma depth error; both were caught. The B3 audit
built the same way then found 195 stale reports. *Enforced:* every new audit tool gets a mutation test before its result is quoted.

**L2. A benchmark is only as good as its labels.** The regression benchmark's 210 "known planets" are 73% unconfirmed TFOPWG PC
(153 PC, 28 CP, 28 KP). Three "self-demoted planets" (0065) turned out to carry binary-like evidence. Losses measured on it
mix real planets with possible false positives, and fixes tuned on it can erase binary evidence. *Enforced:* A4 re-founded on
TFOP CP/KP + FP (0066); trials judged on confirmed planets (0064 amendment, 0068 plan); risk I20.

**L3. Test the diagnosis before building the fix.** 0065 assumed ephemeris drift caused self-demotion and built a phase check.
A cheap development run showed the repeats sat at phase ~0.45 (a second dip), not on the transits; the old rule was right.
Withdrawn before a trial gate. *Enforced:* every proposed fix gets a development check on the failing cases before its trial.

**L4. Losses form a chain; a single-link fix can look useless.** With prewhitening (0064), three confirmed planets were found by the
search but then stopped by white-noise flags and the SDE rule; its trial showed 0 gain on confirmed planets. *Enforced:* risk I23;
0068 plan judges fixes alone and combined.

**L5. White-noise significance on long multi-sector light curves over-flags.** Odd/even, secondary and variable-star flags used
white-noise errors only, and the secondary test took the best of 41 phases without a trials correction: 2.7-5.1% of confirmed
planets flagged (A4 limit 2%). The field's answer is the model-shift approach (red-noise ratio F_red, false-alarm threshold for
the number of independent phases). *Enforced:* 0067 (validation on an independent pre-registered draw), 0068.

**L6. Fixing the code does not fix stored outputs.** 0059 corrected the printed density in the code, but 195 of 197 stored
packages still print the old quantity. *Enforced:* B3 audit (tools/correlate.py, B3=1); packages are regenerated from each gated
release (risk I21).

**L7. Manual data clean-ups need a guard, not care.** A clean-up on 2026-12-21 deleted reviewed signal rows: 37 reviews lost the
source of their numbers. *Enforced:* database trigger m0009 refuses to delete a reviewed signal (test), risk I22.

**L8. Write the decision record before the commit that cites it.** 0058, 0063 and 0066 were cited before their records existed.
*Enforced:* working rule; the documentation audit checks README rows against files.

**L9. Code paths no test or gate runs will break silently.** The deep stage crashed on every new lead in release 45ba016
(variable shadowing) and the gate never ran it. *Enforced:* tests/test_deep_run_one.py, shown to fail on the old code (I18).

**L10. `pgrep -f` matches its own command lines and shell notes.** The flow calibration's gate-wait matched a shell note and stalled
for hours. *Enforced:* argv-based process matching (d26cc0b); I17.

**L11. Check what a resource number means before planning on it.** A TRICERATOPS snapshot showed 1.2 GB; the measured peak (0057)
is 9.9 GB. Planning on the snapshot would have caused out-of-memory failures. Deep-stage time is ~100% TRICERATOPS (median 780 s

**L12. A sampler that has not converged still prints numbers.** The first physical fit on real data gave a 1.9% grazing probability
for b = 0.11 because some walkers had not left their start (chain ~14 autocorrelation times; emcee recommends 50). *Enforced:*
physfit samples until 50 autocorrelation times and a stable estimate, and reports `converged`.

**L13.
repository. *Enforced:* exporter hard stop on location patterns (e52e74c); history rewritten.

**L14. Box-model timing errors are too small.** The first O-C test called confirmed hot Jupiter TOI-3364.01 a timing-variation
case (chi2 76 for 27 dof, p = 1.5e-6). A box's sharp edges make chi2 jump as points cross them, and correlated noise was ignored.
A trapezoid template with a parabolic chi2 minimum and the Winn et al. (2008) red-noise factor gives p = 0.66; a synthetic 10-minute
TTV is still caught (p < 1e-3). *Enforced:* tests/test_c3_timing.py (quiet on periodic, catches TTV).

**L15. One component of a published vetting system is not the system.** Replacing SDE with only the model-shift uniqueness tests
(MS1-MS3) rescued confirmed TOI-2128.01 but let 5x more scrambled noise through (20.5 vs 4.1 per 1,000). In the Kepler Robovetter
and LEO-Vetter those tests sit inside a suite of false-alarm tests. *Enforced:* 0068 redesign uses the full suite; the trial gate's
scrambled-copy check caught it before adoption.

**L16. A borrowed test inherits the assumptions of its home pipeline.** LEO-Vetter's secondary test, run on Vic's light curves,
flagged 7.1% of confirmed planets (LEO reports 0.12% on its own data). Its code treats the red-noise condition as met whenever the
red-noise factor F_red > 1.8; Vic's 1-day running median leaves enough red noise that 14 of 21 flagged planets had F_red > 1.8.
Re-detrended with a biweight of max(3 T14, 0.5 d) (wotan), median F_red fell 1.95 -> 1.21 and the flags 21 -> 10 (development
sample only). *Enforced:* detrending is fixed and measured before flags are re-judged (research plan order: change 4 before 3).

**L17. Check a research recommendation against the code before planning on it.** The research said Vic applies astrophysical flags
as hard rejects inside the search. In the code every flagged signal is stored with all its metrics and masking continues; the
real defects are narrower: false-alarm and false-positive tests are folded into one WEAK verdict with no stage reason, and a
strong signal with one false-positive flag never reaches review or the pixel tests. *Enforced:* decision 0070 scoped to those.

**L18. A timing test with no power must say "untested", not "failed".** The first C3 batch reported timing variations on all 7
leading candidates (p 1e-14 to 1e-117). Their transits have per-transit SNR ~3; at that SNR individual mid-times are not Gaussian
and the grid search locks on noise. Measured on strictly periodic synthetic transits, all transits used: p < 0.01 in 20/20 runs at
per-transit SNR 2.7, 18/20 at 4.8, 9/20 at 6.8, 1/20 at 12.8. *Enforced:* tools/c3_check.py oc_test uses transits with per-transit
SNR >= 10 only (false alarms 1-4 of 40 at p < 0.01 above it; 5-minute TTV still caught 18/20 at p < 1e-3) and reports
testable=False below 3 such transits; tests/test_c3_timing.py::test_low_snr_is_untested_not_failed.

**L19. A row-prefix edit must be scoped to its table.** Refreshing the SE verification matrix by replacing lines that start with
"| R1 |" also overwrote the requirements table, which uses the same IDs. Caught on the diff before commit; restored from git.
*Enforced:* table edits in docs are scoped to the section (find the heading, edit between headings) and checked with git diff.

**L20. A simulated false-positive population must be physical, or its leakage rate means nothing.** Flow 0063's eb_secondary draws
the secondary/primary depth ratio (0.05-0.5) independently of the companion size (Rp/R* 0.022-0.14) and shapes both eclipses with
the target star's density. An undiluted companion of 2-15 Earth radii cannot have a self-luminous secondary that deep; what the set
actually represents is a blended binary whose eclipses happen to have the target's planet-like shape: the hardest case, not a
population. So "28 of 148 reached SHORTLIST" is a stress test of the secondary flag (whose 15% rule is still a real defect), not an
estimate of how often real binaries leak (research round 2: Santerne 2012; Moe & Di Stefano 2017; Prsa 2022).
*Enforced:* plan W1.6: physically drawn companions (mass ratio, radius, temperature), isotropic inclinations, dilution, results
reported per scenario (grazing, diluted, low-mass undiluted, eccentric); flow F4 carries this caveat.

**L21. Build an exclusion set once.** tools/a5_bench.py select ran 13 minutes at 100% CPU because the union of five exclusion sets
was written inside the generator and rebuilt for each of ~490,000 rows; built once it takes 1 second. *Enforced:* fixed (c4c732b);
flowcal.select already built it once.

**L22. Timestamps come from the clock, not from estimates.** Several times written into the plan, the SE document and a decision
amendment were 20-45 minutes ahead of the real time, and one progress rate was computed from a wrong elapsed time. *Enforced:* run
`date -u` before writing any time or rate; corrected entries say so. *Recurrence 2026-12-23 19:32 UTC:* five stamps written 10-20 minutes ahead again after a long turn; the rule was known but not run. Fix: `date -u` in the same command that writes the stamp.

**L23. Default maths-library threading oversubscribes a shared machine.** OpenBLAS and numba start 24 threads per process; five
concurrent jobs reached load 43 on 24 hardware threads with CPU pressure 21-34%. Capped at one maths thread per worker with the
work split into processes, the development benchmark went from ~260 to ~1,250 objects per hour. *Enforced:* ops/cpu_budget.sh
sourced by launchers; admission rule; plan W5.9.

**L24. A silent fallback hides a broken switch.** `prep.redetrend` returned its input unchanged for any detrender but the running
median, and `prepare` returned early from the biweight branch; with a 0.5-day window the biweight erased a 9-hour synthetic
transit, while every science check of the 0070 trial gate looked better (its benchmark holds few long transits). Only the unit tests, run by the gate
with the trial switch on, caught it. *Enforced:* both fixed (7e49f17); 0070 amendment 2 adds a long-duration injection pass mark
and a rerun gate; trial gates keep running the full suite with the switch on.

**L25. A catalogue check must read the catalogue's verdict, not the page's existence.** K2 counted a star as a TESS eclipsing
binary whenever its Villanova page existed, but the live site has a page for every syndicated target, including stars whose signal
it rejected. In calibration 0058, 5 of the 8 confirmed planets (and 1 false positive) that failed K2 failed only this way; the
"positive control" passed trivially because it checked the same thing. The other 2 planets (TOI-1694.01, TOI-564.01) are listed
in the vetted Prša et al. 2022 catalogue at the planet's period, and 1 (TOI-1288.01) is staged for inclusion: real catalogue
contamination, a rule-design question, not a parsing one. *Enforced:* membership = a signal row marked True or staged; a positive
and a negative control; tests/test_eb_membership.py.

**L26. A label written from a guess becomes a false finding, and so does its correction.** The calibration analysis labelled
deep-stage demotions "no grade (no package or deep check failed)": of 14 planets reported as deep "failures", 12 were deep
decisions (8 TRICERATOPS, 4 difference image). For the other 2, deep.py's message said "TESScut download"; I first called that a
guess and blamed CPU contention, also without evidence. The retry then showed both TRICERATOPS processes at 0.2% CPU, one thread,
waiting on an open HTTPS connection to MAST for 30 minutes: a stalled download after all. *Enforced:* calib_analyze labels the
stored deep outcome; fpp.py sets a 300-s socket default timeout so a stalled read raises into its retry loops (v4-report and the
calibration code, recorded in the 0058 record); check the process state before naming a cause.

**L27. Environment variables with common names collide.** The calibration chain took its result name from `$NAME`, which WSL sets
to the machine's host name, so the 0058 result file and log lines carry the host name instead of "0058". *Enforced:* the retry
chain uses CALNAME and refuses to run without it.

**L28. Check the pixel method before trusting its verdict.** The difference image pooled all in- and out-of-transit cadences of a
sector into one median; pointing drift between transits produced a dipole far larger than the transit, so four confirmed planets
(TOI-172.01 among them) were demoted as "off target" and the difference-image SNR was sometimes negative. Found by the round-3
research agent reproducing the numbers on public pixel files, then confirmed here (offsets 5.0-19.9" -> 1.4-2.5"). *Enforced:*
per-transit difference images, tests/test_diff_image_per_transit.py (fails on the old code), decision 0077 for the offset rule.

**L29. Check that a host sample can supply the data the test needs before pre-registering it.** The pixel-level NEB injection drew its
hosts from the A5 noise-test sample; those are mostly full-frame-only stars, so 89 of 100 had no target pixel file and the run was
void. A 1-host smoke run would have shown it. *Enforced:* draw b selects hosts with 2-minute sectors; decision 0077 amendment 3;
the smoke run comes before the pre-registration, not after.

**L30. A gate must test a frozen copy of the code.** Trial gates ran `tools/gate.py` from the development working tree; while the
0080 gate ran, vet.py and analyze.py were edited and committed (new switches, off by default). Later stages of that gate import
whatever is on disk at that moment, so the tested code is not exactly the commit recorded. Here the edits were guarded by switches that
were off, so behaviour did not change, but nothing guaranteed it. *Enforced:* ~/m3/gate-trial.sh now runs each gate from a
detached git worktree of HEAD (~/gate-wt/<decision>) and notes uncommitted changes; first used by the 0067 gate.

**L31. A simulation must break the rule the way nature does.** The difference-image rule averaged sector offsets in pixel
coordinates, and the simulated neighbours were placed in pixel coordinates too, so a defect that only shows when a star is seen
by different cameras (pixel axes rotated on the sky) could not appear in the injection test, which passed at 86-89%. Found only
while drawing the error ellipse on the sheet. *Enforced:* offsets combined in the sky frame; injections fixed on the sky
(neb_inject NEB_SKY_FIXED=1); unit test with rotated pixel axes; earlier grade withdrawn (0077 amendment 8).

**L32. Calibrate the check, not only the candidate.** C3's two checks (second detrending agrees within 3 sigma; O-C constant
period) had been run only on 7 candidates, where they looked reasonable. On 1,384 confirmed planets the detrending check fails
22% of real planets and the timing test calls a timing variation on 47%: both error models are too optimistic. A check applied to
a handful of candidates says nothing about its own false-alarm rate. Also: printing holdout rows next to development rows in a
first look spends the holdout (disclosed in 0083). *Enforced:* every C3 threshold goes through the population engine; first looks
are run on the development part only (loop_engine/diff_loops already filter; c3 analysis scripts must too).

**L33. An agreed design drifted in my own launcher.** The CPU-budget design (pinned maths threads, source ops/cpu_budget.sh) was
in every launcher but one I wrote at 22:39 for the C3 v2 run: 8 processes x 77 threads drove the load to 84 on 24 threads while a
trial gate ran. Found within 8 minutes from the load figure; stopped, pinned and restarted (resumes, nothing lost). *Enforced:*
`grep -L cpu_budget ~/m3/*.sh` audit is part of the job-launch routine; new launchers start from an existing one.

**L34. A rule withdrawn on 3 unconfirmed objects was wrong at scale.** Decision 0065 (phase-aware repeat check) was withdrawn
because 3 "self-demoted" benchmark PCs looked like binaries. On 1,040 strong confirmed planets the same repeat rule demotes 31,
mostly deep hot Jupiters whose "second dip" after masking is an occultation or a residual of the deep transit, and 4 by a pure
mask residual (A2 fails at scale; the 210-object gate showed 0). Small, unconfirmed samples can validate a wrong rule as easily
as reject a right one. *Enforced:* rule decisions affecting A1-A3 are checked on the 0083 population before adoption.

**L35. Run a known-bad control through every new test.** The 0086 injection benchmark passed all flags, including the v1 flags
that reject 5-8% of confirmed planets. Without that control the result would have read as "A4 PASS". A validation method must
be shown able to fail something before its passes mean anything (Thompson et al. 2018 measure Robovetter on both injections
and real KOIs for this reason). *Enforced:* every calibration report includes at least one known-bad variant.

**L36. A gate's "noise" set can hold real signals.** The 0081 trial gate failed on scrambled false alarms (2 -> 5 of 488
copies); all escapes in both gates come from two TOI hosts (TOI-6757.01, 4224.01, both PC) whose signals survive sector
scrambling (2-6 sectors, signal phase kept within each sector). The baseline 4.10/1,000 is itself one TOI's copies. The A5
sample (pre-registered, TOI-free) measures noise; the gate's scrambled set measures "noise plus real signals on TOI hosts".

**L37. A finished waiter must be restarted the same turn.** After the 0067 gate result woke the session (01:05 UTC), the waiter
was not re-armed; 0081, the injections, C1 and the 0087 population run all finished between 02:47 and 03:40 and nothing woke the
*Enforced:* re-arm ~/m3/wait_any.sh
with the next targets in the same turn that reads a wake-up; `~/m3/st` shows what is done.

**L38. Measure the flag where the pipeline uses it.** A4 was measured at the TOI catalogue ephemeris (feature store). Drifted
and single-transit ephemerides put the vetting windows off the transit, so flags fired on the misplaced window: v1 odd/even
5.2%, secondary 7.0%, variable-star 8.0% of confirmed planets. On the signals Vic itself found at the right period, the same
flags fire on 1.6%, 2.3% and 1.5%. Two days of A4 remediation were aimed at an inflated number. CLAUDE.md already says "read the
code that makes the number and confirm it is the quantity the check uses"; this broke that rule. *Enforced:* A4 numbers come
from population-search records (flags on the found signal); catalogue-ephemeris numbers are labelled as such.

**L39. A new development population must exclude every pre-registered calibration sample.** The 0083 population was drawn an
hour after the B2 sample and took every TOI, B2's 104 objects included; aggregate tuning then ran on them. Found while preparing
the B2 run, before any B2 grade. *Enforced:* population/selection scripts take the list of pre-registered samples as an
exclusion input and assert the overlap is zero.

**L40. A known-bad control is only as good as the number that made it "bad".** 0088's validity condition required the v1 flags
to fail at > 2%, a premise taken from the catalogue-ephemeris rates that L38 showed were inflated. The injections reproduced
the true (pipeline-ephemeris) rates and were declared insensitive by the rule. *Enforced:* a control's expected result is
re-derived from the current best measurement when the control is pre-registered, and its source is cited in the record.

**L41. A regression gate whose "false alarms" are all one real signal blocks every flag change.** Every scrambled-copy
CANDIDATE in the v3 baseline gate (2), the 45ba016 release gate (2) and the failed 0081 gate (5) was the host's own TOI at its
catalogued period (TOI-6757.01, 4224.01), surviving a catalogue-ephemeris mask; clean escapes were 0 in all three. L36 named the
cause at 01:xx UTC but the gate rule was not changed, so the 0081 red-noise flags (which pass validation) stayed out of the
release for 6 hours. *Enforced:* decision 0095 (tools/gate.py leaks(): own-catalogued-period CANDIDATEs reported as leaks and
excluded on both sides). Lesson: when a diagnosis shows a measurement is wrong, fix the measurement the same turn.

**L42. Unit tests that read global switches fail only inside trial gates.** The combined gate (0085 + 0077) failed on 2 tests
written for the 0071 CANDIDATE rule: the gate runs the suite with its trial switches on, so 0085's rule replaced 0071's in the
test (TypeError on the fa_ok signature; limit 8 instead of 10.5). A 3-hour gate failed on a 1-second defect, found at the end.
*Enforced:* a test of one rule pins the competing switches off; before any trial gate, the full suite is run once with that
gate's switches on (16 min) in parallel with the gate start.

**L43. The live scorecard counts re-searched signals twice.** "12 GOLD" is 8 objects: 4 stars were searched twice and each search
left a GOLD card at the same period (signal ids 17825/181827, 12584/161091, 782/272541, 119040/238428; periods equal to 1e-13).
numbers.vetted() de-duplicates by star and period, the scorecard does not. *Enforced:* tools/evidence_standard.py dedupe() (one card per star and
period; tests/test_scorecard_dedupe.py). Worse: 4 objects get different tiers from their two searches (2 GOLD/BRONZE, 2
SILVER/BRONZE; e.g. TIC 288390777 P 55.23 d GOLD on one search, BRONZE on S1 on the other, and its GOLD card had status
CHECKS_INCOMPLETE). Such an object takes the lowest tier seen and is marked tier_unstable. Live cards: 197 cards = 148 objects;
GOLD 12 cards -> 6 reproducible objects. Counts quoted from now on are of objects.

**L44. A status line that reports intent instead of a process lies.** The digest printed "B2 armed" for hours from the mere
absence of ~/m3/release.deployed; the B2 waiter (go.sh) was not running at all (found 14:2x UTC at the v5 release step, before
any time was lost: the release had not deployed yet). *Enforced:* ~/m3/st now checks the process (pgrep) and prints
"NOT RUNNING"; every "armed" claim names the process it checked.

**L45. "Converged" under rule v2 was an OR with the old rule.** vic/physfit.py sets converged=True when either the old
emcee criterion (N > 50 tau and tau stable to 1%) or the 0089 rule (N > 50 tau, split-R-hat <= 1.01, ESS >= 400) is met; 0089's
record says v2 *replaces* the 1% clause. The SBC re-run reported 44/60 converged; by the 0089 rule alone 27/60 (49/60 with
R-hat <= 1.02). The 16 failures are runs that hit max_steps (40,000) with tau 340-2,400 steps, mostly wide-b posteriors
reaching grazing (b 95% upper > 1 in 5) and small Rp/R* (0.02-0.04). *Enforced:* the C1 grade uses the strict count; the code
fix goes with the C1 remediation decision (research running, reports/Vic A2 A3 C1 remediation.md).

**L46. An "armed" calibration kit that was never dry-run fails at the moment it is needed.** At the v5 deploy (16:55 UTC) the B2
kit failed twice in setup: the DB trigger m0009 (reviewed signals are protected) refused deleting signals before reviews, and
the setup removed the candidates/ and outbox/ folders the search writes into. Both fixed (~/m3/b2/setup.py: reviews first;
folders recreated) and B2 restarted 16:58 UTC, ~3 minutes lost. *Enforced:* every armed kit gets a dry run on a throwaway root
(setup + first search step) when it is armed, not when it fires.

**L47. `git commit -a` swept an unrelated, untested change into a commit about something else.** The C1 four-ensemble code
(vic/physfit.py, conv="v3") went into d666f6e, titled "L46: B2 kit setup failures", while its smoke test was still running.
It is inert unless C1_CONV=v3 is set, so no gate or release is affected. *Enforced:* commits name their files (`git add <paths>`),
never `-a`; decision 0098 records which commit holds the code.

**L48. The running-median detrend damages more than the search.** One cause, three symptoms: a trend fitted with transits
inside its window (1) leaves a false dip half an orbit away that the next search finds (A2, TOI-1916.01), (2) raises the
baseline beside a long transit, which widens LEO's trapezoid until "unphysical duration" fires (A3, TOI-4512.01 = K2-174 b: 8.3 h
fitted vs 5.8-6.4 h published). Separately, LEO-Vetter scales single-transit SNRs by one global noise, so one noisy sector
fails CHI (TOI-421.02). Evidence in decisions 0097 and 0100. *Enforced:* masked re-fitting of the trend is tested on the
population (0097), and the vet light curve's re-fit (masked_redetrend) next.

**L49. 267 stored signals have a duration in hours exactly equal to their period in days (D = P/24 to 1e-15),** among them
4 CANDIDATEs, one the GOLD object TIC 230227930 (P = 4.4988 d, T14 4.4988 h). Looked like a bug; it is grid quantization. The GPU
search uses nb = ceil(3P / d_lo) phase bins (bls_gpu.py:90); at the 30-minute duration floor nb = ceil(144 P), durations are whole
numbers of bins, D = dur x P / nb, and dur = nb / 24 gives D = P/24 exactly whenever nb is a multiple of 24. Traced on TIC 230227930:
the GPU peak had D = P/24 and refine() (which tries 0.6-1.6 x D) found no better box, so it kept it. The review's trapezoid fit
gives 5.5 +/- 0.5 h for that signal: the box duration is one grid step short, as boxes usually are. *Lesson:* an exact numerical
coincidence is evidence of a grid, not necessarily of a defect; trace it before calling it either. No change.

## L50 (2026-12-24): a consistency check passed on the records it looked at and missed the ones it did not
- What happened: B4 (tools/correlate.py) compared each outbox package with its scorecard card; after decision 0096 (one card per
  object) 47 packages became earlier searches of an object whose card names a newer signal, and the public records (sheets,
  candidate list) were never compared at all. Extending the check found both, plus a public depth (TIC 233171940: 436 ppm, the
  sheet's own box fit) that differs from the review fit every other record carries (520 +- 59 ppm).
- Evidence: ~/m3/b4_after_b3.md (148/195), ~/m3/b4_public.md (14/16 public records).
- Lesson: a record check must enumerate every record class named in the test, and a change to one record type (0096 cards)
  re-opens the check for all others. Two numbers called "depth" must be the same quantity or carry different labels.
- Enforced: correlate.py PUBLIC_REPO= mode; sheets print the review-fit depth; tools/candidate_table.py fills the public list from
  the sheets.

## L51 (2026-12-24): D1 is measuring a configuration older than the release it is meant to grade
- What happened: the D1 run on the second machine (commit 00fcfda, trial switches leo_fa_gate_0085 + diffimg_rule_0077) was
  started before v5 adopted 0094, 0087b, 0093 and 0095. Its result describes the pre-v5 hunt.
- Lesson: every graded run states the exact release (commit + switch set) it grades; a run on an older set is a development
  measurement and the grade needs a repeat on the release candidate.
- Enforced: D1 result to be recorded as development; repeat on the next release candidate (VIC_STATE queue).

## L52 (2026-12-24): a precondition stopped the convergence test from running, and the fit was reported as a failure
- What happened: 0098 computed R-hat and ESS only after every ensemble was longer than 50 autocorrelation times. With tau of
  about 950-1,330 steps that needs more than the 40,000-step cap, so sims 9 and 16 of the 0098 draw ended with R-hat inf and
  ESS 0: the test never ran. Under 0103 (no precondition) both converge, at 6,000 and 10,000 steps.
- Lesson: a convergence rule has to be the test itself (R-hat, ESS; Vehtari et al. 2021). Advice for estimating tau reliably
  (emcee docs) is not a gate. "Not measured" must never be shown as "failed".
- Enforced: decision 0103 (fresh pre-registered draw).

## L53 (2026-12-24): a local import shadowed a module name and broke every 2-minute star's sheet
- What happened: the FFI branch of vetting_sheet.py did `from vic import ffi_diff` inside the function, which made
  `ffi_diff` a local name for the whole function. On stars with 2-minute pixels the branch was skipped, so a later use raised
  UnboundLocalError (TIC 306990399 FAILED in the sheets rebuild).
- Lesson: never import a name inside a function that the module also uses at top level; alias it. The smoke test must cover
  both branches (2-minute and FFI-only stars).
- Enforced: 8e1f923 (alias `_fd`); the sheets rebuild covers both kinds of star.

## L54 (2026-12-24): an offline look at one flag printed sealed-holdout rows
- What happened: evaluating the size limit (0106), the query read the whole population table, including the 30% sealed holdout
  (0083), and printed holdout objects next to development ones.
- Evidence: 0106 record; the printed list carried part=holdout rows.
- Lesson: every offline query on the population table filters part == "dev" before looking, unless it is the one pre-registered
  holdout read.
- Where enforced: 0106 disclosure; to do: a dev-only loader in tools/pop_grade.py used by ad-hoc looks.

## L55 (2026-12-24): the decision rule changed but the trust tests' loss accounting did not
- What happened: A3 and A4 were written (0060) when vet flags were the only way a signal lost CANDIDATE. 0085 then made LEO-Vetter
  false-alarm tests part of the CANDIDATE rule (8 < SNR_red <= 20). A3 kept counting LEO-gate losses as "no flag" (unexplained),
  and A4 did not count them at all, so A4's PASS did not see 12 development-half planet losses (>= 3 transits). It looked like
  A3 and A4 pulling against each other; it is one set of losses that was not booked anywhere.
- Evidence: population v5 development half: 16 CP/KP stopped only by the LEO gate (12 with >= 3 transits); 55 TFOP FPs likewise,
  40 of them by FA:unphysical_duration alone.
- Lesson: whenever a decision rule changes, re-derive every trust test's accounting: one loss ledger, each lost planet with exactly
  one cause; A3 = no entry without a measured cause, A4 = total of the caused entries, D1 = the same ledger on injections.
- Where enforced: 0102 (LEO tests booked as measured causes); proposed 0107 (judge each LEO test on its own planet cost).

## L56 (2026-12-24): a speed-up split used an option the run's frozen code did not have
- What happened: to finish a lagging population shard, six processes were started from the run's frozen worktree (2776f0c) with
  RB_ONLY_KEYS; that option was added to rule_bench later (1dd63a5), so each process ignored it and began the whole population.
- Evidence: the six outputs held 187 rows for 71 wanted keys; killed after ~6 minutes; redone with shard arithmetic (shards
  2, 8, ..., 32 of 36 = the lagging shard's items), which that code supports. Only rows for the 71 keys are merged.
- Lesson: before re-using a frozen worktree with new options, check the option exists in that commit (git grep in the worktree).
- Where enforced: this entry; merge script keeps only the wanted keys.

## L57 (2026-12-25): a shell helper overwrote the loop's variable, so half the re-split ran in the wrong root
- What happened: a `start(){ R=$1; ... }` helper reassigned the global R that the calling loop used for the second process's
  root. The "z" shards ran in the main root instead of their own, recomputing keys already done (114 duplicates).
- Evidence: rule-root-pop104 held planet_6..11 files; the merge reported 125 keys missing because it looked only in the z roots.
- Effect: none on the grade. The duplicates agree (same code and switches), and pop_grade keeps one row per key. The cost was
  CPU and a wrong merge message.
- Lesson: shell helpers use `local` variables. A merge counts its own coverage against the registered key list before it writes a done marker.

## L58 (2026-12-25): switch-unaware tests failed the v5.2 release suite (L42 repeated)
- What happened: with the v5.2 switches on in the release config, 3 tests of older rules failed. Two tested the 0085 CANDIDATE
  rule and one tested 0107 alone. They set the switches of their own rule but not those of the newer rules that change the same
  function (0107, 0108 ii).
- Evidence: ~/m3/release_v52.suite.try1: 3 failed, 279 passed.
- Fix: each test pins every switch that changes the function it tests (4f5bb0f). Cost: one suite run (~20 min) and a later gate.
- Lesson: before a release candidate, run the suite once with the candidate config, not only with the development config. The
  release script now does this, but only after the commit; run it on a scratch copy of the config first.

## L59 (2026-12-25): an execution tweak in a frozen code folder made the B2 measure step refuse every object
- What happened: to share TRICERATOPS slots with the second machine during B2's deep stage, config/ops.toml in the frozen B2 code
  folder (b2-code, release e92fa4f) was edited. The provenance guard then saw uncommitted tracked code and refused the later
  measure step (S5, D3) for all 65 objects. Grading went on without those measurements, so no object could reach the top tier.
  The first B2 result (0/44 planets and 0/60 FPs in the top tier) was therefore uninformative.
- Evidence: ~/m3/b2/B2-measure.run1-codenotcommitted.log: 65 x "CodeNotCommitted"; RESULT_B2.run1-codenotcommitted.md.
- Fix: ops.toml restored (deep was done); measure, grade2 and analysis rerun on the clean folder (~/m3/b2/remeasure.sh). The guard
  worked as designed.
- Lesson: execution settings for a frozen code folder go in the data root's ops.local.toml, never in the code folder. A chain step
  that fails for every object must stop the chain rather than let grading continue.

## L60 (2026-12-25): a self-matching pgrep left the finished D1 run unpulled for 2.5 h, and a stale bundle made the C1 half "finish" empty
- What happened: (1) the D1 pull check ran `pgrep -f completeness.py.run` inside `bash -c "..."` on the second machine. The pattern
  matched that bash command line itself, so the check never saw "no D1 process", and results finished at ~02:00 UTC were not pulled
  until 04:30. This is the same mistake as d26cc0b (gate pgrep). (2) The C1 second-machine script ran on a code bundle without
  commit c7bac8a: worktree, hashes and all 10 shards failed, yet it wrote `done`. The local driver pulled an empty file and marked
  the half finished, and the merge would have run on half the simulations.
- Evidence: second machine ~/d1rc/run.log ("start ... done 3091" each minute); ~/c1v5/done next to an empty
  hashes.txt; ~/m3/t2_c1v5.log "fatal: invalid reference: c7bac8a".
- Fix: pgrep patterns use the bracket form (`[c]ompleteness.py run`). Remote scripts write `failed` on any setup error and `done`
  only when rows exist; the local driver marks a half finished only if the pulled file is non-empty. The bundle is rebuilt before
  every remote job that names a new commit.
- Lesson: a "done" marker must be earned by a check of the output, never by the end of a script. Every remote pgrep uses the
  bracket form.

## L61 (2026-12-25): TRICERATOPS silently dropped the background scenarios when its Gaia query failed, and the FPP still looked normal
- What happened: TRICERATOPS 1.1.0 gets the field-star population for its six background scenarios from a Gaia DR3 query made
  inside target(). When the query fails it returns None without a message at verbose=0, and calc_probs skips those scenarios
  but still returns an FPP. tools/fpp.py checked neither the population nor the output shape. One run produced uniform
  probabilities (FPP exactly 20/21), and that was stored as a measurement.
- Evidence: the installed triceratops.py (population query in __init__, `trilegal_missing` skip in calc_probs); an audit of
  scenario CSVs found 4 of 59 in the B2 root, 93 of 885 in live candidates, 8 of 129 in the outbox, 0 of 68 in the B1 (0058)
  root, and none among the 8 public objects' 20-run results. Found by the B2 robustness research (external-services strand),
  then checked by reading the code and auditing the files.
- Fix: fpp.py retries the population query; if it is still missing, the result is INCOMPLETE (retried, never packaged). Output
  with blank scenario names, uniform or non-finite probabilities, or no background scenarios is rejected. Each run gets a
  recorded seed, and the population source, file sha256 and star count are stored with the result. The 4 B2 objects are rerun
  before B2 is graded (label-blind rule: every affected object). The live ones are redone by the v5.2 staged update.
- Lesson: a third-party tool's "result" must be checked for completeness of its own inputs; a degraded input must never
  produce a normal-looking number (CLAUDE.md rule 6). Audit stored outputs whenever a silent-fallback path is discovered.

## L62 (2026-12-25): a CANDIDATE-gate relaxation was graded on labelled objects only; the gate's null copies caught 8 false alarms
- What happened: 0107 removed FA:invalid_transits from the LEO gate and relaxed it above SNR 14. It was judged on TFOP FPs and
  planets, plus 3,000 fresh noise copies that did not contain the failing case. The v5.2 regression gate's scrambled copies gave
  8 CANDIDATEs (baseline 0; v5.1 had 1), all of them 2-3 transit coincidences. A5 on the release candidate (0107's mark 3) had
  not finished before the gate.
- Fix: decision 0111 restricts 0107 to signals with >= 4 transits (replay 8 -> 1; holdout FP rise none). Cost: A4 rises to 4.36%
  (upper 5.41%), above its mark.
- Lesson: any change that loosens the CANDIDATE gate needs a null-copy false-alarm mark (A5-type, on the same benchmark stars as
  the gate) graded BEFORE the release-candidate gate.

## L63 (2026-12-25): L58 repeated within four hours: the 0107 tests did not pin the new 0111 switch
- What happened: the v5.2 try-3 release suite failed 3 tests in tests/test_leo_gate_0107.py. They set 0107's switches but not
  leo_gate_0111, which changes the same function and was switched on in the release-candidate config. L58's lesson (run the
  suite with the candidate config before committing it) was written but not followed.
- Evidence: ~/m3/release_v52.suite (try 3): 3 failed, 293 passed.
- Fix: the 0107 fixture pins leo_gate_0111 off. Before any release-candidate switch commit, the switch-related test files
  (tests/test_leo_gate_*.py, test_candidate_0085.py, test_v3_phase3.py, test_loss_cause.py) are run with the candidate
  config. That takes 16 s, against 15 min for a failed suite cycle.
- Lesson: a new switch that changes an existing function must be added to every existing test fixture of that function in the
  same commit. grep the tests for the function name before committing.
