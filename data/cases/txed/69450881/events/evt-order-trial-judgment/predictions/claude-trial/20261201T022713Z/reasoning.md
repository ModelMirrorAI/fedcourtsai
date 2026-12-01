# Reasoning for my numbers

**Inputs read.** The provisioned snapshot (2026-11-19), `context.json` (forward mode), `trial.json`, and the event definition. I read the docket listing in full and the text of Dkt. 57, 59, 106, 107, 111, 113, 116 and 118. I made no retrieval calls.

**The event appears already decided in the snapshot.** The snapshot's own entries show Dkt. 117 (a joint motion to dismiss, 2026-10-15) and Dkt. 118 (2026-10-21), an order signed by Judge Gilstrap granting it, dismissing all claims with prejudice, each party bearing its own costs, and directing the clerk to close the case. That reads as the final disposition (`no-merits-decision`). The docket header's `date_terminated` is still null, but the order text is unambiguous. I have flagged this in `flags.json` (`data-quality`, `warning`) as a mis-provisioned forward cell. The evaluation should discount this cell accordingly.

**Forecast from the pre-decision record.** Setting Dkt. 114–118 aside, the record through Dkt. 113 already supports nearly the same number:

- Jan. 2026 joint notice of settlement in principle by the plaintiff and all five defendants, described as part of a global resolution of this and similar cases (Dkt. 106).
- Three successive stays whose only stated purpose was the filing of dismissal papers (Dkt. 107, 111, 113), the last running to 2026-11-10.
- A guardian ad litem appointed on an unopposed motion (Dkt. 108–109), the normal step toward finalizing a settlement involving minors.
- Before that, the claims had been sent to arbitration (Dkt. 59) and only one plaintiff's claims returned to court (Dkt. 70); no dispositive motion was ever decided on the merits.

Announced global settlements with sophisticated defendants rarely collapse. Residual risks: the deal falling apart over a minor-settlement approval or payment term (small), or a quirk in how the closing order is labelled (e.g., an "agreed final judgment" read as something other than a settlement — the contract counts consent judgments as no-merits anyway). I put 0.98 on `no-merits-decision`, 0.01 on `defendant` (collapse followed by a defence win on arbitration or the merits), and 0.005 each on `plaintiff` and `mixed`. Headline probability 0.01.

**Discount.** My number is honest on the pre-decision record, but I did see the dismissal order in the snapshot before writing it, so I cannot claim it is uncontaminated. The difference is small: without Dkt. 118 I would have written roughly 0.95–0.97 on `no-merits-decision`.

**Stakes.** 0.3: a widely watched early AI-companion-chatbot harm suit, but a confidential settlement resolves no legal question for other cases.
