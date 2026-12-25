"""Trust test B3: every number REPORT.md prints is the quantity the deciding check used (decision 0059 class of error).
The density row must print rho_max_ratio (the b = 0 bound that review.py's "transit too long" rule uses) for fits stored after
8236a19, and rho_ratio (the quantity the earlier rule used) for fits stored before it; the vetting rows must print the vet
statistics that the flags are computed from (vet.py: odd_even_sig, secondary_sig, centroid_sig, max_single_frac)."""
import re
from vic.review import render_report

FIT = dict(period=3.5, period_err=1e-5, epoch_bjd=2459000.1, epoch_err=1e-3, depth_ppm=1200.0, depth_err_ppm=80.0, duration_h=2.5,
           duration_err_h=0.1, rp_rs=0.0346, rstar=1.0, rp_re=3.8, depth_snr=15.0, ra=10.0, dec=-20.0, tmag=10.2, teff=5600,
           gaia_source=123, known_on_star=None, n2min=3, nffi=0, sectors=[1, 2, 3], red_chi2=1.1, sector_consistency_p=0.42,
           sector_depths=[(1, 1.2e-3, 1e-4)], gaia_blends=[], rho_ratio=0.0412, rho_max_ratio=0.873)
ROW = dict(ntr=7, odd_even_sig=1.37, secondary_sig=2.81, centroid_sig=0.64, max_single_frac=0.21)


def _row(md, label_start):
    line = next(l for l in md.splitlines() if l.startswith("| " + label_start))
    return line.rsplit("|", 2)[-2].strip()


def test_density_row_prints_the_deciding_bound():
    md = render_report(1, 2, FIT, [], ROW)
    assert _row(md, "Max transit-implied stellar density (b = 0)") == f"{FIT['rho_max_ratio']:.2g}"
    assert f"{FIT['rho_ratio']:.2g}" not in md            # the fitted-b ratio (0059 error) is not printed


def test_density_row_for_a_fit_stored_before_the_b0_rule():
    old = {k: v for k, v in FIT.items() if k != "rho_max_ratio"}
    md = render_report(1, 2, old, [], ROW)
    assert _row(md, "Transit-implied stellar density (fitted b)") == f"{FIT['rho_ratio']:.2g}"
    assert "8236a19" in md


def test_vetting_rows_print_the_flag_statistics():
    md = render_report(1, 2, FIT, [], ROW)
    assert re.search(r"\| Odd/even depth difference \| 1\.4 sigma \|", md)
    assert re.search(r"\| Secondary eclipse \(phase 0\.25-0\.75\) \| 2\.8 sigma \|", md)
    assert re.search(r"\| In-transit centroid shift \| 0\.6 sigma \|", md)
    assert re.search(r"\| Largest single-transit share of signal \| 0\.21 \|", md)
