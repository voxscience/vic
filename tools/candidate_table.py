"""Rewrite the numeric cells of the public candidate list (ops/publish/overlay/candidates/README.md) from the vetting sheet JSONs,
so the list carries exactly the numbers of the sheets (trust test B4). Status, sheet link and Zenodo cells are kept as written.
  python tools/candidate_table.py SHEET_DIR [README.md]"""
import sys, json, glob, re, pathlib

COLS = ("period", "depth", "rp", "tmag", "ruwe", "s5", "rho", "sec3")


def cells(d):
    return [f"{d['period']:.5f}", f"{d['depth_ppm']:.0f} ± {d['depth_err_ppm']:.0f}", f"{d['rp_re']:.2f}", f"{d['tmag']:.2f}",
            f"{d['ruwe']:.2f}" if d.get("ruwe") is not None else "n/a", f"{d['s5_fap']:.3g}" if d.get("s5_fap") is not None else "n/a",
            f"{d['rho_max_ratio']:.2f}" if d.get("rho_max_ratio") is not None else "n/a", f"{d['secondary_3sigma_limit_ppm']:.0f}"]


def main(sheet_dir, readme=None):
    readme = pathlib.Path(readme or pathlib.Path(__file__).resolve().parents[1] / "ops" / "publish" / "overlay" / "candidates" / "README.md")
    S = {int(json.load(open(f))["tic"]): json.load(open(f)) for f in glob.glob(str(pathlib.Path(sheet_dir) / "TIC*_vetting_sheet.json"))}
    out, n = [], 0
    for line in readme.read_text().splitlines():
        m = re.match(r"\| TIC (\d+) \|", line)
        if m and int(m[1]) in S:
            p = [x.strip() for x in line.strip().strip("|").split("|")]
            p[1:9] = cells(S[int(m[1])]); line = "| " + " | ".join(p) + " |"; n += 1
        out.append(line)
    readme.write_text("\n".join(out) + "\n"); print(f"{n} rows rewritten from {len(S)} sheets -> {readme}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
