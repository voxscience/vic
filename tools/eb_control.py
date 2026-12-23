"""Positive control for the Villanova per-star check: TESS eclipsing binaries named in published papers
(arXiv 2511.07554, 2510.27470) should be detected as listed by the same test the scorecard uses."""
import requests
def listed(t):
    v = requests.get(f"https://tessebs.villanova.edu/{t:010d}", timeout=30).text
    return ("is not in the catalog" not in v and f"TIC {t}" in v), len(v)
for t in (25818450, 48089827, 64832327, 29778632, 470984719):
    print(t, *listed(t))
