import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import requests, pathlib, hashlib
out = pathlib.Path(vpath("state/imaging")); out.mkdir(parents=True, exist_ok=True)
files = {1070675: "TOI7333I-sd20250806-832_sensitivity.dat", 1070676: "TOI7333I-sd20250806-562_sensitivity.dat",
         1066316: "TOI7333I-dc20250705-Kcont_plot.tbl", 1057976: "TOI7357I-dc20250515-Kcont_plot.tbl",
         1051245: "TIC270494650-01_20250522_LCO-McD-1m0_ip_merged_NEB-table.txt", 1051224: "TIC270494650-01_20250522_LCO-McD-1m0_gp-ip_notes.txt"}
for fid, name in files.items():
    for url in (f"https://exofop.ipac.caltech.edu/tess/get_file.php?id={fid}",):
        r = requests.get(url, timeout=60)
        print(name, r.status_code, len(r.content), r.headers.get("content-type"))
        if r.status_code == 200 and len(r.content) > 50:
            (out / name).write_bytes(r.content)
            print("   sha256", hashlib.sha256(r.content).hexdigest()[:16]); print("  ", r.text[:400].replace("\n", " | "))
