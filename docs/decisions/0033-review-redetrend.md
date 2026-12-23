# 0033 Masked detrending in the review step

Date: 2026-12-15 (UTC). Status: proposed, switch `review_redetrend` off.

The review fit and the verification use the same 1 d running median as the search. It follows transits of 6 h and more. On TIC 29778632
the depths came out about 25% too small, and the bright shoulders beside the transits, turned upside down, raised the noise floor from
5.9 to 8.3. That demoted the 9.70 d signal (criterion D2).

With the switch on the median is taken again without the in-transit points, then the transit is fitted again. The verification does the
same for PDCSAP and SAP flux. The transit count in the verification also uses the real cadence when `cadence_count` is on (0032).

Risk: leaving out the dip can also deepen a false one. It goes live only if the review benchmark passes and no more signals from
scrambled copies pass the review limits.

Results: pending.
