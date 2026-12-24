# 0096: scorecard - one card per object; disagreeing searches take the lowest tier

Date: 2026-12-24 (UTC 09:55). Status: adopted in code.
next scorecard rebuild (grading is frozen, decision 0060, so no live tier changes until then).

## Evidence (L43)
The live scorecard (197 cards) has one card per outbox package. Stars searched twice have two packages for one object: 197 cards
are 148 objects; "12 GOLD" is 8 objects. 4 objects got different tiers from their two searches (2 GOLD/BRONZE, 2 SILVER/BRONZE).

## Rule
tools/evidence_standard.py dedupe(): cards on the same star within 0.1% in period are one object; the latest signal is the card
(earlier ids listed as duplicates); if the searches' tiers differ the object takes the lowest tier seen and is marked
tier_unstable. Basis: a result counts only when repeating the analysis gives it again (CLAUDE.md first principles; replication
as in B4). Not a loosening: tiers can only fall. Effect on the live cards: GOLD 12 cards -> 6 objects, SILVER 100 -> 68,
BRONZE 85 -> 74. The GOLD side quest (v5 code) re-found all 8 earlier GOLD objects as clean CANDIDATEs; tiers need review/deep.
