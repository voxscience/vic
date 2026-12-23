# Contributing

Issues and pull requests are welcome, especially reports of a candidate you believe is a false positive or a number you could not reproduce.

- **Report a problem:** open a GitHub issue with the object (TIC), what you expected, what you found, and the file or command you used.
- **Change the method:** every change to a search, vetting or grading rule needs a decision record in `docs/decisions/` stating the
  problem, the change and how it was measured, and must pass the regression gate (`tools/gate.py`) on the exact commit.
- **Tests:** `VIC_ROOT=/tmp/vic-test pytest -q`. Tests marked `gpu` need a CUDA GPU and are skipped elsewhere.
- **Thresholds** change only through a new decision record. Nothing is ever made easier to pass in order to reach a target.
- **AI assistance** must be disclosed in the pull request.
