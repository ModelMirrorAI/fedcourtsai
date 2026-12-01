# Predictor Rationale (`cand/68889092` / `evt-motion-trial-summary-judgment-693`)

## 1. Summary of Forecast

- **Headline binary (`trial-ruling-granted`):** `probability = 0.82` (`granted = 1`)
- **Ruling distribution (`trial-ruling`):**
  - `granted`: `0.08`
  - `granted-in-part`: `0.74`
  - `denied`: `0.12`
  - `withdrawn`: `0.005`
  - `mooted`: `0.055`
- **Salience (`big_case_score`):** `0.88`

## 2. Inputs Read and Record Coverage

This cell ran in `forward` mode against the provisioned snapshot `2026-12-01.json` (1,055 docket entries running through `#939` on November 30, 2026) and `record/trial.json`. Unusually for a complex civil docket with sealed filings, the RECAP archive inside the provisioned snapshot held extracted `plain_text` for virtually every central filing needed to evaluate Anthropic PBC's motion for summary judgment (`#693`), including:

- **Target motion briefing:** Anthropic's Motion for Summary Judgment and Opposition to Publishers' Motion for Partial Summary Judgment (`#693`, filed April 22, 2026, correcting `#686`), Publishers' combined Opposition and Reply (`#756`, filed August 17, 2026), Anthropic's Reply (`#801`, filed September 8, 2026), and Publishers' cross-motion (`#808-1`).
- **Supplemental authorities and post-briefing filings:** Anthropic's Statement of Recent Decision (`#805`) on *Doe 1 v. GitHub, Inc.*, No. 24-7700 (9th Cir. Sept. 16, 2026); Publishers' Statement of Recent Decision (`#907`) on *Thomson Reuters Enterprise Centre GmbH v. Ross Intelligence Inc.*, No. 25-2153 (3d Cir. Sept. 29, 2026); Judge Eumi K. Lee's October 12, 2026 order (`#909`) inviting supplemental briefing on *Doe 1 v. GitHub* as applied to Anthropic's motion for summary judgment on 17 U.S.C. § 1202(b); both sides' supplemental briefs (`#911`, `#912`); the October 21, 2026 minute entry (`#913`, reflecting a 4-hour, 43-minute summary judgment and *Daubert* hearing); Judge Lee's written Questions for the October 21, 2026 Hearing (`#918`); and the continued *Daubert* hearing minute entry (`#926`).
- **Operative pleadings, stipulations, and prior dispositive rulings:** Judge Lee's prior orders denying a preliminary injunction (`#321`), granting in part the first motion to dismiss with leave to amend (`#322`), and denying the motion to dismiss the First Amended Complaint (`#461`); Publishers' notice voluntarily dismissing secondary-liability counts (`#685`), the May 20, 2026 Stipulation and Order granting leave to file the Second Amended Complaint (`#716`), and the Second Amended Complaint itself (`#728`).

Beyond the provisioned snapshot, we used the CourtListener MCP server to read the full appellate opinions in *Doe v. GitHub, Inc.* (9th Cir. Sept. 16, 2026) and *Thomson Reuters v. Ross Intelligence* (3d Cir. Sept. 29, 2026) (the attachments to `#805` and `#907` had empty `plain_text` in the snapshot) and to check Judge Lee's summary judgment orders in unrelated civil cases. Certain sealed underlying declarations, deposition transcripts, expert reports, and unredacted portions of the briefs were redacted in the public filings, so our assessment of the underlying empirical record rests on the unredacted portions of `#693`, `#756`, `#801`, `#911`, `#912`, and Judge Lee's synthesis in `#918`.

## 3. Procedural Posture, Prior Partial Mootness (`#716`), and Non-Merits Risk (`withdrawn` = 0.005, `mooted` = 0.055)

First, we verified that `#693` remains genuinely undecided as of December 1, 2026. On May 20, 2026, when entering the parties' stipulation for leave to file the Second Amended Complaint (`#716`), Judge Lee dismissed Publishers' contributory and vicarious infringement counts with prejudice and noted (`#716` ¶ 6) that the secondary-liability portion of Anthropic's pending summary judgment motion (pages 29–33) was denied as moot, while carving newly discovered shadow-library/torrent claims into companion actions (`5:26-cv-00880` and later `5:26-cv-12473`, reassigned to Judge Lee at `#938`). That stipulation left `#693` live and pending as to all claims in the Second Amended Complaint (`#728`): Count I (direct copyright infringement for training inputs and Claude outputs) and Count II (DMCA § 1202(b) CMI removal/distribution). Briefing closed in September (`#801`) with supplemental briefing in October (`#911`, `#912`), and Judge Lee heard extensive oral argument on October 21, 2026 (`#913`).

With a jury trial scheduled to begin January 25, 2027 (order of February 26, 2026), a written summary judgment ruling from Judge Lee is likely within the next four to seven weeks:

- **`withdrawn` (`0.005`):** Unilateral withdrawal of a fully briefed, already-argued summary judgment motion weeks before trial—outside of a global settlement—is exceedingly rare.
- **`mooted` (`0.055`):** A pre-ruling settlement or stipulated dismissal closing `24-cv-03811` before Judge Lee enters her order is the main non-merits pathway. High-stakes AI copyright litigation can settle on the eve of trial, but the probability of settlement *before* the imminent summary judgment order is moderated here because (a) the parties just invested in full briefing and a nearly five-hour hearing six weeks ago, and (b) companion actions between the same camps over pirated/torrented acquisitions (`26-cv-00880`, `26-cv-12473`) remain in earlier stages before Judge Lee (`#716`, `#938`), giving both sides strong incentives to obtain Judge Lee's legal ruling first before pricing any global resolution. That leaves a `0.94` probability that Judge Lee enters a merits order on `#693`.

## 4. Merits Decomposition Across the Three Live Pillars of `#693`

Although the Federal Judicial Center's 2006 civil reference figure shows ruled-on summary judgment motions breaking 48% `granted`, 15% `granted-in-part`, and 36% `denied`, general civil motions frequently target a single dispositive element. By contrast, `#693` attacks three legally and factually distinct pillars across two statutory regimes. For `#693` to resolve as `granted` in full, Anthropic must win all three completely; for `#693` to resolve as `denied` in full, Anthropic must lose every single claim and sub-theory.

### Pillar A: Direct Infringement — Training / Input Fair Use (Strong Edge to Anthropic)

Judge Lee's hearing questions (`#918` at 2) open by stating that the court "is inclined to analyze the fair use defense separately as to each 'use' listed below based on the acts of infringement alleged in the complaint," separating training-process copying from verbatim outputs, mash-up/derivative outputs, and synthetic lyrics. That framing rejects Publishers' threshold attempt (`#756` at 11–14) to defeat training fair use by tying training copies to allegedly infringing outputs.

Once training on publicly crawled web text (with shadow-library piracy carved out of this case under `#716`) is analyzed on its own footing:

1. **Factor 1:** Both prior N.D. Cal. summary judgment rulings on LLM pretraining—*Bartz v. Anthropic PBC*, 787 F. Supp. 3d 1007 (N.D. Cal. 2025), and *Kadrey v. Meta Platforms, Inc.*, 788 F. Supp. 3d 1026 (N.D. Cal. 2025)—held LLM training highly transformative, and the Third Circuit's September 29, 2026 opinion in *Thomson Reuters v. Ross Intelligence* (cited by Publishers at `#907`) expressly distinguished generative AI LLMs in *Bartz* and *Kadrey* from Ross's non-generative legal search engine (slip op. at 17 n.7). In `#918` (at 2), Judge Lee sharply questioned Publishers' *Warhol* "justification" Catch-22, asking whether Factor 1 really weighs against fair use unless an LLM developer proactively purges song lyrics when assembling a massive corpus of diverse internet texts.
2. **Factor 4:** Even under Judge Chhabria's market-dilution framework in *Kadrey*, summary judgment went to the defendant because the plaintiffs lacked empirical proof of actual or likely market harm. Here, Judge Lee already found Publishers' market-harm showing speculative at the preliminary-injunction stage (`#321`), and her Factor 4 hearing questions (`#918` at 3) highlight two structural hurdles for Publishers: (a) musical compositions consist of music plus lyrics while Claude outputs text alone, undercutting substitution in streaming or synchronization markets, and (b) licensing deals with specialized music-generation tools do not readily establish a cognizable licensing market for general-purpose text LLM pretraining.

We still assign a ~30–35% chance that Judge Lee finds a triable jury issue on training fair use (for instance, treating emerging AI lyric licensing or dispute over how aggressively Anthropic deduplicated/filtered training lyrics as material fact questions), and a ~65–70% chance she grants summary judgment to Anthropic on training fair use.

### Pillar B: Direct Infringement — Outputs and Volitional Conduct (Strong Edge to Publishers Avoiding Full Summary Judgment)

Crucially, in Part I.B of `#693` (pp. 9, 22–25), Anthropic **did not move** for summary judgment on fair use for Claude outputs, stating explicitly that whether non-verbatim outputs are fair use is a fact-intensive question for the jury. Instead, to eliminate all output claims in `#693` (Part II.A), Anthropic staked everything on a sweeping legal rule that it lacked "volitional conduct" under *VHT v. Zillow* and *Giganews* whenever Claude generates outputs in response to prompts.

Full summary judgment wiping out all output claims on volitional conduct is unlikely for three reasons:

1. Publishers point to undisputed record evidence (`#756` at 9–10) that Anthropic's own personnel prompted Claude pre-launch in ways that generated lyrics from Works in Suit, where third-party user causation cannot break volition.
2. Extending passive-conduit user-upload precedent (*Zillow*, *Giganews*) to immunize an AI developer whose own trained model emits memorized copyrighted expression—especially after secondary-liability counts were dismissed with prejudice in `#716`—is doctrinally strained.
3. Most tellingly, Judge Lee's hearing questions (`#918` at 4, *Trial and manageability*) ask zero questions endorsing blanket lack of volitional conduct and instead ask detailed logistical questions about how the jury will try output fair use for mash-ups/derivatives and how deposit-copy gaps affect verbatim output claims. At the same time, Judge Lee isolated "synthetic" / "new" AI-generated lyrics as a fourth category (`#918` at 2, 4), creating a substantial likelihood that she grants partial summary judgment rejecting output liability for non-substantially-similar "synthetic" lyrics while letting verbatim and mash-up/derivative output claims proceed.

### Pillar C: DMCA Claims Under 17 U.S.C. § 1202(b) (Very Strong Edge to Anthropic, Especially on Outputs)

Although Judge Lee previously allowed the amended DMCA claim past Rule 12(b)(6) (`#461`, Oct. 6, 2025), the Ninth Circuit decided *Doe 1 v. GitHub, Inc.*, 2026 WL 2728464, on September 16, 2026, holding that an LLM generating outputs through probabilistic token prediction creates new text rather than removing or altering CMI from existing "copies of a work" under § 1202(b) and (c). Judge Lee sua sponte ordered supplemental briefing on *GitHub*'s impact on Anthropic's DMCA summary judgment motion (`#909`), and then posed no further DMCA questions in `#918`.

Under *GitHub*, Anthropic has an ~85–90% likelihood of winning summary judgment on at least the output branch of § 1202(b) (particularly since the registered works here are musical compositions and Claude never outputs music). On the training-input § 1202(b)(1) branch (which was forfeited in *GitHub*), Anthropic also holds a solid (~65–70%) edge under *Stevens v. CoreLogic, Inc.*, 899 F.3d 666 (9th Cir. 2018), because generic HTML/boilerplate cleaning and deduplication across billions of web pages is weak evidence of affirmative intent or knowledge to conceal copyright infringement when Anthropic already disclosed web-crawl training and deployed output guardrails. Even if Judge Lee lets the input § 1202(b)(1) sub-theory go to the jury while granting summary judgment on the output § 1202(b) theory under *GitHub*, the ruling on `#693` is still `granted-in-part`.

## 5. Synthesis of Probabilities, Uncertainties, and Reasons to Discount

Combining `P(merits ruling) = 0.94` with the three-pillar structure yields a heavily concentrated modal forecast of **`granted-in-part` (`0.74`)**:

- **`granted` (`0.08`):** Requires Judge Lee not only to grant training fair use and both halves of DMCA § 1202(b), but also to hold as a matter of law that Anthropic lacked volitional conduct across *every* output in the record (including internal pre-launch outputs and verbatim outputs). Possible if she reads *Zillow* broadly and deems internal test outputs de minimis or unactionable, so `0.08` is warranted, but no higher.
- **`granted-in-part` (`0.74`):** Captures every mixed merits configuration—most prominently granting training fair use and DMCA § 1202(b) (in whole or on outputs under *GitHub*) plus narrowing "synthetic" lyric claims while denying blanket volitional-conduct summary judgment on verbatim and mash-up outputs, as well as configurations where training fair use goes to the jury because of Factor 4 disputes yet Anthropic still wins partial summary judgment on DMCA § 1202(b) under *GitHub* and/or synthetic-lyric outputs.
- **`denied` (`0.12`):** Captures the real tail risk that Judge Lee finds genuine factual disputes on training fair use (Factor 4 licensing/dilution or Factor 1 justification), declines summary judgment on all output claims, and concludes that disputed intent on training-stage CMI stripping preserves Count II for trial without entering partial summary judgment on sub-theories ahead of the January 25, 2027 jury trial.

**Key uncertainties / where to discount this forecast:** (1) We could not read the sealed underlying expert reports and deposition exhibits or the transcript of the October 21, 2026 oral argument (`#913` has no transcript filed in the snapshot), where counsel's concessions or Judge Lee's oral reactions could have shifted the odds on volitional conduct or training Factor 4; and (2) if Judge Lee views Count II as indivisible and finds a triable scienter question on training-stage CMI removal while also sending training fair use to the jury, `denied` is more plausible than `0.12` implies.
