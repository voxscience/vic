"""Draw a DEVELOPMENT host sample for D1-related changes (decision 0104): same rule as sample_d1 (status DONE, 2-minute data,
Tmag 7-13.5, no TOI) and in no pre-registered sample, sample_d1 included, so tuning never touches the graded D1 hosts. Seed fixed.
Not for grading."""
import json, glob, hashlib, sqlite3, time, pathlib, numpy as np, pandas as pd
HERE = pathlib.Path(__file__).resolve().parent
c = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
t = pd.read_sql("select tic, nsec, tmag from targets where status='DONE' and nsec >= 1 and tmag between 7 and 13.5", c)
excl = set(pd.read_csv("/var/lib/vic/state/toi.csv", usecols=["TIC ID"])["TIC ID"])
for f in sorted(glob.glob(str(HERE / "*.preregistered.json"))):
    excl |= {int(x["tic"]) for x in json.load(open(f))["sample"]}
pool = sorted(set(t.tic) - excl)
rng = np.random.default_rng(20271224); pick = sorted(int(x) for x in rng.choice(pool, 300, replace=False))
assert not set(pick) & excl
out = dict(created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), decision="0104", test="D1 development", seed=20271224,
           pool=len(pool), excluded=len(excl), rule=__doc__.strip(), sample=[dict(tic=x) for x in pick])
p = HERE / "sample_d1dev.development.json"; p.write_text(json.dumps(out, indent=0))
print(p.name, len(pick), "of", len(pool), hashlib.sha256(p.read_bytes()).hexdigest())
