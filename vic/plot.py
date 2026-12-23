import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
from .config import CAND

def plot(tic, d, s):
    t = d["t"]; r = d["r"] * 1e6
    fig, ax = plt.subplots(3, 1, figsize=(9, 9), dpi=64)
    t0 = s["t0"] - 2457000.0; D = s["dur_h"] / 24
    ax[0].plot(t, r, ",", color="0.4"); ax[0].set_title(f"TIC {tic}  {s['verdict']}  SNR {s['snr']:.1f}  depth {s['depth_ppm']:.0f} ppm  Rp~{s['rp_re']:.1f} Re")
    ax[0].set_xlabel("BTJD"); ax[0].set_ylabel("ppm")
    if s["kind"] == "periodic":
        P = s["period"]
        ph = ((t - t0) / P + 0.5) % 1 - 0.5
        x = ph * P * 24
        m = np.abs(x) < 4 * s["dur_h"]
        ep = np.round((t - t0) / P).astype(int)
        for k, c in ((0, "tab:blue"), (1, "tab:orange")):
            mm = m & (ep % 2 == k)
            ax[1].plot(x[mm], r[mm], ".", ms=2, color=c, alpha=0.5, label="even" if k == 0 else "odd")
        bins = np.linspace(-4 * s["dur_h"], 4 * s["dur_h"], 61)
        idx = np.digitize(x[m], bins)
        bm = [np.median(r[m][idx == i]) if (idx == i).sum() > 2 else np.nan for i in range(1, len(bins))]
        ax[1].plot((bins[1:] + bins[:-1]) / 2, bm, "k-", lw=2)
        ax[1].set_title(f"P = {P:.5f} d, duration {s['dur_h']:.2f} h, {s['ntr']} transits; flags: {s['flags'] or 'none'}")
        ax[1].set_xlabel("hours from mid-transit"); ax[1].legend()
        ph2 = ((t - t0) / P) % 1
        ax[2].plot(ph2, r, ",", color="0.4"); ax[2].set_xlabel("phase (secondary eclipse would be near 0.5)")
    else:
        m = np.abs(t - t0) < 2
        ax[1].plot((t[m] - t0) * 24, r[m], ".", ms=3); ax[1].set_xlabel("hours from event"); ax[1].set_title("single event")
        ax[2].axis("off")
    for a in ax: a.set_ylim(np.nanpercentile(r, 0.2) * 1.5, np.nanpercentile(r, 99.8) * 1.5)
    fig.tight_layout()
    p = CAND / f"TIC{tic}_{s['rank']}_{s['verdict']}.png"
    fig.savefig(p); plt.close(fig)
    return str(p)
