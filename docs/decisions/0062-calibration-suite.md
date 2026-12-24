# 0062: calibration suite (EB, FA, PAR, TRI), pre-registered

Date: 2026-12-23. Status: adopted.
(sha256 83336f651f7c4c13c732012dd31208d77a1357cf0ec39274a514039e7d847594), sample_fa.preregistered.json
(sha256 3d61c051dfc42a054387a401ec49f0ffca5f7c5ec39a6e0eb4c29dc5f0347548); hashes in the activity log before any run.

| Test | Question | Sample | Pass mark |
|---|---|---|---|
| EB | Do eclipsing binaries reach the top tier? | 60 detached, shallow (0.03-5%) EBs from the TESS EB catalogue, P 1-30 d, Tmag 9-12.5 | 0 top tier, excluding K1 and K2 (K2 reads this catalogue) |
| FA | Do instrumental false alarms reach the top tier? | all 71 TFOPWG "FA" TOIs with P 1-30 d | 0 top tier, excluding K1 |
| PAR | Are reported parameters accurate and are the error bars honest? | every calibration (0058) planet recovered at its period | >= 90% of periods and of epochs (propagated) within 3 sigma of the TOI value; median depth ratio within 0.85-1.15 |
| TRI | Does TRICERATOPS separate planets from false positives on these stars? | every 0058 object that reaches deep checks | 0 known false positives with FPP < 0.015 and NFPP < 1e-3; ROC reported |

Blinding as in 0058. Additionally, every outcome is reported with the rule that decided it, and the false-positive result is shown
with and without rules that read catalogue membership (K1, K2, and the review rule "very strong giant-size signal that never became
a TOI"), because hiding a star's catalogue entries makes such rules fire on the blinding itself.
Order: after the first calibration (0058) finishes, run EB and FA in their own roots; PAR and TRI are computed from 0058's results.
