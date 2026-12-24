"""Compare CANDIDATE rules on the copies of one trial gate of pink_snr_gate (decision 0013). Read-only.

  python tools/candidate_rules.py state/gate/<trial>.db

Works because that trial records every signal above the search SNR, whatever its SDE. C: injected planets with expected SNR >= 9."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sqlite3, sys
from vic import numbers as N
c = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
n = c.execute("SELECT COUNT(*) FROM injections WHERE dist='leo' AND exp_snr>=9").fetchone()[0]; m = c.execute("SELECT COUNT(*) FROM truth_copies WHERE method='scramble'").fetchone()[0]
inj = c.execute("SELECT t.snr, t.snr_pink, t.sde, t.ntr FROM tces t JOIN injections i ON i.id=t.injection_id WHERE t.is_injection=1 AND i.exp_snr>=9 AND i.outcome IN ('recovered','below_threshold') AND coalesce(t.flags,'')=''").fetchall()
nul = c.execute("SELECT t.snr, t.snr_pink, t.sde, t.source, t.tic FROM tces t WHERE t.source IN ('scramble','invert') AND coalesce(t.flags,'')=''").fetchall()
RULES = [("SNR>=9 and SDE>=10 (now)", lambda s, p, z: s >= 9 and z >= 10), ("red-noise SNR>9", lambda s, p, z: p > 9), ("SDE>=7", lambda s, p, z: z >= 7), ("red-noise SNR>9 or SDE>=7", lambda s, p, z: p > 9 or z >= 7),
         ("red-noise SNR>9 and SDE>=7", lambda s, p, z: p > 9 and z >= 7), ("red-noise SNR>9 and SDE>=8", lambda s, p, z: p > 9 and z >= 8), ("red-noise SNR>9 and SDE>=10", lambda s, p, z: p > 9 and z >= 10),
         ("SDE>=10 and SNR>=9, or red-noise SNR>30", lambda s, p, z: (s >= 9 and z >= 10) or p > 30), ("SDE>=7 and red-noise SNR>9, or red-noise SNR>30", lambda s, p, z: (p > 9 and z >= 7) or p > 30), ("red-noise SNR>9 and SDE>=8, or red-noise SNR>30", lambda s, p, z: (p > 9 and z >= 8) or p > 30), ("red-noise SNR>9 and SDE>=8, or red-noise SNR>15", lambda s, p, z: (p > 9 and z >= 8) or p > 15), ("red-noise SNR>12", lambda s, p, z: p > 12), ("red-noise SNR>15", lambda s, p, z: p > 15)]
print(f"{n} injected planets with expected SNR >= 9; {m} scrambled copies\n\n| rule | planets kept | C | scrambled escapes | on stars | per 1,000 copies (1 sigma) | inverted |\n|---|---|---|---|---|---|---|")
for name, f in RULES:
    k = sum(f(a, b or 0, z) for a, b, z, _ in inj); e = [x for x in nul if f(x[0], x[1] or 0, x[2])]; s = [x for x in e if x[3] == "scramble"]; lo, hi = N.poisson(len(s))
    print(f"| {name} | {k} | {k / n:.3f} | {len(s)} | {len({x[4] for x in s})} | {1000 * len(s) / m:.1f} ({1000 * lo / m:.1f}-{1000 * hi / m:.1f}) | {len(e) - len(s)} |")
