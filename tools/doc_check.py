"""Documentation consistency check (master manifest, docs/PROJECT_PLAN.md). Exit 1 on any problem.
1. Every decision number cited as a filed record ("decision 0NNN", "0NNN:" in decisions README rows) has a file in docs/decisions,
   except numbers the plan lists as "to file" (lesson L8: records were cited before they existed, three times).
2. The private mirrors of SYSTEMS_ENGINEERING.md, LESSONS_LEARNED.md and PROJECT_PLAN.md are identical to the repo copies.
3. Every decision file is listed in docs/decisions/README.md.
Usage: python tools/doc_check.py [mirror_dir]"""
import re, sys, pathlib
root = pathlib.Path(__file__).resolve().parents[1]; docs = root / "docs"; dec = docs / "decisions"
mirror = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
filed = {p.name[:4] for p in dec.glob("[0-9][0-9][0-9][0-9]-*.md")}
for p in dec.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9]-*.md"):          # combined records, e.g. 0018-0024-...
    filed |= {f"{n:04d}" for n in range(int(p.name[:4]), int(p.name[5:9]) + 1)}
plan = (docs / "PROJECT_PLAN.md").read_text()
to_file = set(re.findall(r"\b(0\d{3}) \(to file\)", plan))
problems = []
for p in list(docs.glob("*.md")) + list((docs / "calibration").glob("*.md")) + list(dec.glob("*.md")):
    for n in set(re.findall(r"\b(?:decision|record|Decision|Record)s? (0\d{3})\b", p.read_text())):
        if n not in filed and n not in to_file: problems.append(f"{p.relative_to(root)} cites decision {n}, which has no record")
readme = (dec / "README.md").read_text()
ranges = re.findall(r"\[(0\d{3})-(0\d{3})\]", readme)
indexed = {f"{n:04d}" for a, b in ranges for n in range(int(a), int(b) + 1)}
for n in sorted(filed):
    if n not in indexed and f"[{n}]" not in readme and f"| {n} " not in readme: problems.append(f"decision {n} is not in docs/decisions/README.md")
if mirror:
    for name in ("SYSTEMS_ENGINEERING.md", "LESSONS_LEARNED.md", "PROJECT_PLAN.md"):
        m = mirror / name
        if not m.exists() or m.read_text() != (docs / name).read_text(): problems.append(f"mirror {m} differs from docs/{name}")
print("\n".join(problems) or f"documentation consistent: {len(filed)} decision records, mirrors checked: {bool(mirror)}")
sys.exit(1 if problems else 0)
