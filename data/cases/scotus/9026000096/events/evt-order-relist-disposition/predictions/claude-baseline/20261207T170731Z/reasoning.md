# Reasoning for my numbers

**P(any grant) = 0.79.**

*Anchor.* `context.json` freezes band `federal` with `cert_anchor.rate` 0.731 (reached rate, ten prior Terms) and an amicus-line reference of 0.836 for the `some` arm (n=61); the docket carries five cert-stage amicus briefs. The statpack's relist-count cut is a much weaker cross-check for this petition: pooled buckets 1+ run roughly 13.6% grant-family at relist 1 (n=2530), 41.6% at 2 (n=498), 37.1% at 3+ (n=485), but that pool is dominated by private petitioners and counts pre-conference reschedules; it tells me only that a true relist moves a petition up, not where a Solicitor General petition lands.

*What moved me up from 0.73.*
- This is a real relist: the petition was fully briefed (BIO Oct 21, reply Nov 3), considered at the Dec 4 conference and redistributed Dec 7 for Dec 11. For an SG petition, the Court's current practice of relisting once before granting makes that the expected pre-grant pattern.
- The lower-court docket record (from CourtListener, as staged) shows rehearing en banc denied with a dissent; the government's reply says seven judges dissented, and the staged decision-below text ends with a panel response to Judge Tung's dissent, which is consistent.
- Five amici (Idaho/Nevada/Utah governors, Chamber, NAM, National Mining Association, MSLF), and experienced counsel on all sides (SG; Estrada on the companion 26-109; Katyal for the Tribes).
- The government frames the ruling as threatening disposal authority over 4+ million acres under dozens of similar statutes.
- Crucially, **both** live paths to resolution count as grants. A web search (Turtle Talk 2026-10-30; Idaho Capital Sun 2026-12-03) shows § 1091(b) of the Senate FY2027 NDAA would "reaffirm and ratify" the very land patent at issue. The government's reply already says that if Congress moots the case the Court should grant and vacate under *Munsingwear*. So legislation converts a possible denial into a likely GVR rather than removing the case from the grant family. This forward-mode public information was decisive for my route split and material for my top-line number.

*What held me down.*
- No circuit split (the BIO's lead point); the decision construes one 1900 statute about one reservation's ceded lands. The BIO disputes the "dozens of similar statutes" claim.
- Interlocutory posture, and district-court alternative grounds for invalidating the exchange that the Ninth Circuit did not reach — real vehicle arguments.
- A relist can also mean a Justice is writing on a denial, or that the Court is simply waiting on Congress; if legislation passes, the Court could conceivably deny rather than vacate (e.g., if it thought vacatur unwarranted because the government procured the mootness), though vacatur for mootness by act of Congress is the norm.
- The pending legislation might itself lower some Justices' appetite for plenary review.

Rough decomposition: P(provision enacted in the near term) ≈ 0.45, P(GVR | enacted) ≈ 0.85; P(plenary grant | not enacted) ≈ 0.75. Total ≈ 0.38 + 0.41 = 0.79. `summary-disposition-route` (conditional on a grant) follows at ≈ 0.45–0.48; I wrote 0.45 and label the disposition `granted` because plenary is marginally the modal grant route. That label is close to a coin flip against `gvr`; discount it accordingly.

**Other claims.**
- `relist-increment` 0.50: context shows distribution_count 2. A clean grant on Dec 11 means no more distributions; waiting for Congress or an opinion-in-progress means more. I have no table for the forward hazard for federal petitioners specifically.
- `cvsg-increment` 0.01: the United States is the petitioner.
- `dissent-from-denial` 0.35 (conditional on denial): a denial after a relist of an SG petition with a multi-judge en banc dissent below is the kind that draws a writing; the relist itself would, in that world, most plausibly be for a writing.
- `order-writers`: small numbers everywhere, highest on Gorsuch (Indian-law interest; could write on a denial or on a vacatur), Thomas and Alito (dissent from a denial), consistent with the 0.35 conditional weighted by ~0.2 denial probability, plus a small chance of a writing on a grant/GVR order.

**Inputs used.** Snapshot `2026-12-07.json`; `questions-presented.txt`; the opening and structure of `brief-in-opposition.txt` and `cert-reply.txt` (read in part, not in full); the tail of `decision-below.txt` (I did not read the whole opinion); `lower-court-docket.txt`; `record/related/26-109.json` (relation `Vide`, the Simplot companion — same distribution dates); `same-question.json` (empty list, no reliance). The petition text itself I did not read beyond the QP. Corpus queries were for shape only and did not move the number.

**Where to discount me.** I do not know the status of the NDAA conference text; my 0.45 enactment figure is a guess from news snippets saying the Senate bill "has not advanced". I also carry a general sense, not a committed table, that relisted SG petitions are granted at a high rate.
