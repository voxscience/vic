import json, requests
for tic in (160585062, 270494650, 262843927):
    j = requests.get(f"https://exofop.ipac.caltech.edu/tess/target.php?id={tic}&json", timeout=60).json()
    print(f"\n=== TIC {tic}")
    for f in j.get("files", []):
        if any(k in json.dumps(f).lower() for k in ("contrast", "sens", "speckle", "ao", "imag", ".dat", ".txt", ".csv", ".tbl")):
            print({k: v for k, v in f.items() if v})
    for im in j.get("imaging", []):
        print("imaging:", im.get("itel"), im.get("iinst"), im.get("ifilt"), im.get("icont"), im.get("idate"), "tag", im.get("itag"))
