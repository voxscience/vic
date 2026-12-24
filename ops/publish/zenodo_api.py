"""Vic -> Zenodo: create or update UNPUBLISHED drafts. This tool can never publish.

  python zenodo_api.py check                 verify the token works (lists nothing, changes nothing)
  python zenodo_api.py draft FOLDER [...]    one folder per planet, as written by zenodo_drafts.py (zip + zenodo_metadata.json)
  python zenodo_api.py status                drafts this tool knows about, and their state on Zenodo

Safety:
- Token: ~/.config/vic/zenodo_token, mode 600. Create it on zenodo.org with ONLY the deposit:write scope
  (not deposit:actions): Zenodo itself then refuses any publish call made with it.
- Every request goes through _req(), which refuses any URL containing /actions/ (publish, discard, edit, newversion).
- Only planets that are GOLD in the live scorecards are drafted. A record that is already published is never touched.
- One draft per planet: the ledger state/zenodo_drafts.json maps TIC -> deposition id; a rerun updates that draft in place.
- Activity-log line for every draft created or updated. R Carter presses Publish on zenodo.org."""
import sys, os, json, stat, pathlib, hashlib, datetime, subprocess, requests

API = "https://zenodo.org/api/deposit/depositions"
TOKEN = pathlib.Path("~/.config/vic/zenodo_token")
LEDGER = pathlib.Path("/var/lib/vic/state/zenodo_drafts.json")
CARDS = pathlib.Path("/var/lib/vic/state/evidence/scorecards.json")
ACTLOG = str(pathlib.Path(__file__).resolve().parents[1] / "actlog")

def log(what, result): subprocess.run([ACTLOG, what, result], check=False)

def token():
    if not TOKEN.exists(): raise SystemExit(f"no token at {TOKEN} (see the docstring)")
    if TOKEN.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO): raise SystemExit(f"{TOKEN} must be chmod 600")
    return TOKEN.read_text().strip()

def _req(method, url, **kw):
    if "/actions/" in url: raise SystemExit(f"REFUSED: {url} (this tool never publishes, discards or versions)")
    kw.setdefault("timeout", 120); kw.setdefault("headers", {})["Authorization"] = f"Bearer {token()}"
    r = requests.request(method, url, **kw)
    if r.status_code >= 400: raise SystemExit(f"Zenodo {method} {url.split('?')[0]}: HTTP {r.status_code} {r.text[:300]}")
    return r

def ledger(): return json.load(open(LEDGER)) if LEDGER.exists() else {}
def save(L):
    tmp = LEDGER.with_suffix(".tmp"); json.dump(L, open(tmp, "w"), indent=1); os.replace(tmp, LEDGER)

def gold_tics():   # the scoreboard's GOLD list (newest fully measured package per planet, decision 0046) is the authority
    return set(json.load(open("/var/lib/vic/scoreboard/latest.json"))["live"].get("gold_list") or [])

def draft(folder):
    folder = pathlib.Path(folder); meta = json.load(open(folder / "zenodo_metadata.json")); meta = meta.get("metadata", meta)
    zips = sorted(folder.glob("*.zip"))
    if len(zips) != 1: raise SystemExit(f"{folder}: expected exactly one zip, found {len(zips)}")
    z = zips[0]; tic = int(folder.name.replace("TIC", "").split("_")[0])
    if tic not in gold_tics(): raise SystemExit(f"TIC {tic} is not GOLD in the live scoreboard: not drafted")
    sha = hashlib.sha256(z.read_bytes()).hexdigest(); L = ledger(); e = L.get(str(tic))
    if e and str(e.get("state", "")).startswith("PUBLISHED"):
        raise SystemExit(f"TIC {tic}: already published as {e['url']}; a change must be a new version of that record (R Carter), not a new draft")
    if e:
        d = _req("GET", f"{API}/{e['id']}").json()
        if d.get("submitted") or d.get("state") == "done":
            raise SystemExit(f"TIC {tic}: deposition {e['id']} is already published; not touched (a new version needs R Carter)")
        if e.get("zip_sha256") == sha and e.get("meta_sha256") == hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest():
            print(f"TIC {tic}: draft {e['id']} already up to date"); return
        for f in _req("GET", f"{API}/{e['id']}/files").json():           # replace the old file(s) in the draft
            _req("DELETE", f"{API}/{e['id']}/files/{f['id']}")
        verb = "updated"
    else:
        d = _req("POST", API, json={}).json(); verb = "created"
    with open(z, "rb") as fh: _req("PUT", f"{d['links']['bucket']}/{z.name}", data=fh, timeout=900)
    _req("PUT", f"{API}/{d['id']}", json={"metadata": meta})
    url = f"https://zenodo.org/uploads/{d['id']}"
    L[str(tic)] = dict(id=d["id"], url=url, zip=z.name, zip_sha256=sha,
                       meta_sha256=hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest(),
                       utc=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), state="draft (unpublished)")
    save(L); print(f"TIC {tic}: draft {verb} {url}")
    log(f"Zenodo draft {verb} for TIC {tic} (unpublished)", f"{url}; R Carter publishes")

def status():
    for tic, e in sorted(ledger().items()):
        try: d = _req("GET", f"{API}/{e['id']}").json(); st = "PUBLISHED" if d.get("submitted") else "draft"
        except SystemExit as x: st = f"? {x}"
        print(f"TIC {tic}  {st:10s} {e['url']}  {e.get('zip', '')}")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "check": _req("GET", f"{API}?size=1"); print("token OK (read access works)")
    elif cmd == "draft":
        bad = 0
        for f in sys.argv[2:]:
            try: draft(f)
            except SystemExit as x: print(f"{f}: {x}"); bad += 1      # one refused or failed planet never stops the others
        sys.exit(1 if bad else 0)
    elif cmd == "status": status()
    else: print(__doc__)
