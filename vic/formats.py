"""Standard file formats for candidate packages (council report: data standards).

FITS 4.0 binary table for the analysed light-curve window, with header keywords following the MAST High Level
Science Product (HLSP) guidelines and the FITS time standard (Rots et al. 2015): TIMESYS=TDB, TIMEREF=SOLARSYSTEM,
BJDREFI=2457000 so TIME is BJD_TDB - 2457000 (the TESS convention, "BTJD").
ECSV 1.0 (astropy Enhanced Character Separated Values) for tables: plain text, readable anywhere, with units and
metadata in a YAML header. CSV copies stay for spreadsheet users and ExoFOP's upload form.

Full light curves are not repackaged: they are public at MAST and each package lists their exact URLs."""
import datetime, numpy as np
from astropy.io import fits
from astropy.table import Table
import astropy.units as u
from . import __version__
from .config import SETTINGS

LICENSE = SETTINGS.get("publish", {}).get("license", "CC-BY-4.0")
LICENURL = SETTINGS.get("publish", {}).get("license_url", "https://creativecommons.org/licenses/by/4.0/")
LEAD = "R Carter"

def _hlsp_header(h, tic, f, kind):
    for k, v, c in [
        ("TELESCOP", "TESS", "telescope that took the data"), ("INSTRUME", "TESS Photometer", ""),
        ("FILTER", "TESS", "TESS bandpass 600-1000 nm"), ("OBJECT", f"TIC {tic}", ""), ("TICID", int(tic), "TESS Input Catalog ID"),
        ("RA_OBJ", float(f.get("ra") or np.nan), "[deg] right ascension (TIC, J2000)"),
        ("DEC_OBJ", float(f.get("dec") or np.nan), "[deg] declination (TIC, J2000)"), ("RADESYS", "ICRS", ""),
        ("EQUINOX", 2000.0, ""), ("TIMESYS", "TDB", "time scale"), ("TIMEREF", "SOLARSYSTEM", "barycentric times"),
        ("TIMEUNIT", "d", ""), ("BJDREFI", 2457000, "TIME = BJD_TDB - 2457000"), ("BJDREFF", 0.0, ""),
        ("HLSPLEAD", LEAD, "lead of this product"), ("HLSPNAME", "Vic", "project name"),
        ("HLSPTARG", f"TIC {tic}", ""), ("HLSPVER", __version__, "software version"), ("HLSP_LVL", 3, "derived product"),
        ("ORIGIN", "Vic (independent, R Carter)", ""), ("CREATOR", f"vic {__version__}", ""),
        ("DATE", datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"), "UTC creation time"),
        ("LICENSE", LICENSE, ""), ("LICENURL", LICENURL, ""), ("EXTNAME", kind, ""),
        ("PERIOD", float(f["period"]), "[d] fitted period"), ("PER_ERR", float(f["period_err"]), "[d]"),
        ("EPOCH", float(f["epoch_bjd"]), "[BJD_TDB] fitted mid-transit"), ("EPO_ERR", float(f["epoch_err"]), "[d]"),
        ("DEPTH", float(f["depth_ppm"]), "[ppm] fitted depth"), ("DUR", float(f["duration_h"]), "[h] T14"),
        ("RP_RE", float(f["rp_re"]), "[Earth radii] from Rp/Rs and TIC stellar radius"),
        ("AI_USE", "AI-assisted code and text; see README", "AI-use disclosure"),
        ("DISPOSIT", "candidate", "not validated, not confirmed")]:
        h[k] = (v, c)

def lightcurve_fits(path, tic, f, t_bjd, flux_ppm, err_ppm, sector, phase_h):
    cols = [fits.Column(name="TIME", format="D", unit="d", array=np.asarray(t_bjd) - 2457000),
            fits.Column(name="FLUX", format="E", unit="ppm", array=np.asarray(flux_ppm, float)),
            fits.Column(name="FLUX_ERR", format="E", unit="ppm", array=np.asarray(err_ppm, float)),
            fits.Column(name="PHASE", format="E", unit="h", array=np.asarray(phase_h, float)),
            fits.Column(name="SECTOR", format="I", array=np.asarray(sector, int))]
    tb = fits.BinTableHDU.from_columns(cols)
    _hlsp_header(tb.header, tic, f, "LIGHTCURVE")
    tb.header["COMMENT"] = ("Detrended relative flux (1-day running median, 10-min bins) within 3 transit durations "
                            "of each predicted transit. Full PDCSAP light curves: see data_sources.txt (MAST).")
    ph = fits.PrimaryHDU(); _hlsp_header(ph.header, tic, f, "PRIMARY")
    fits.HDUList([ph, tb]).writeto(path, overwrite=True, checksum=True)

def ecsv(path, rows_or_table, units=None, meta=None, description=None):
    t = rows_or_table if isinstance(rows_or_table, Table) else Table(rows=[list(r.values()) for r in rows_or_table],
                                                                     names=list(rows_or_table[0].keys()))
    for k, un in (units or {}).items():
        if k in t.colnames: t[k].unit = un
    for k, d in (description or {}).items():
        if k in t.colnames: t[k].description = d
    t.meta.update(meta or {})
    t.write(path, format="ascii.ecsv", overwrite=True)

def package_tables(dest, tic, f, in_transit_csv, pred):
    """Write data/ in a package: FITS light-curve window plus ECSV tables. Returns the files written."""
    import pandas as pd
    data = dest / "data"; data.mkdir(exist_ok=True)
    meta = dict(tic=int(tic), software=f"vic {__version__}", license=LICENSE, time_standard="BJD_TDB",
                disposition="candidate (not validated)", lead=LEAD)
    out = []
    if in_transit_csv.exists():
        d = pd.read_csv(in_transit_csv)
        lightcurve_fits(data / f"hlsp_vic_tess_phot_tic{tic}_lc.fits", tic, f, d["BJD_TDB"], d["rel_flux_ppm"],
                        d["err_ppm"], d["sector"], d["phase_hours"])
        ecsv(data / f"tic{tic}_in_transit_data.ecsv", Table.from_pandas(d),
             units=dict(BJD_TDB=u.day, phase_hours=u.hour, rel_flux_ppm=u.dimensionless_unscaled, err_ppm=u.dimensionless_unscaled),
             meta=meta | dict(flux_unit="ppm relative to the detrended baseline"))
        out += [data / f"hlsp_vic_tess_phot_tic{tic}_lc.fits", data / f"tic{tic}_in_transit_data.ecsv"]
    par = [dict(parameter=k, value=float(f[k]), error=float(f[e]) if e else np.nan, unit=un) for k, e, un in (
        ("period", "period_err", "d"), ("epoch_bjd", "epoch_err", "d"), ("depth_ppm", "depth_err_ppm", "ppm"),
        ("duration_h", "duration_err_h", "h"), ("rp_rs", None, ""), ("rp_re", None, "earthRad"),
        ("rstar", None, "solRad"), ("teff", None, "K")) if f.get(k) is not None]
    ecsv(data / f"tic{tic}_parameters.ecsv", par, meta=meta | dict(epoch_time_standard="BJD_TDB"))
    out.append(data / f"tic{tic}_parameters.ecsv")
    if pred:
        ecsv(data / f"tic{tic}_predicted_transits.ecsv", pred, meta=meta | dict(note="next transits from the fitted ephemeris"))
        out.append(data / f"tic{tic}_predicted_transits.ecsv")
    return out
