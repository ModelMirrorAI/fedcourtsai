# Evaluation — `claude-baseline` (`scotus/9026000096`, `evt-petition-arrival-disposition`)

## Outcome and quantitative summary

On December 16, 2026, following initial distribution for the December 4 conference and one relist for the December 11 conference (`distribution_count: 2`, `cvsg_date: null`), the Supreme Court granted plenary certiorari (`actual_disposition: "granted"`, `actual_granted: 1`, `disposition_route: "plenary"`), consolidating No. 26-96 with companion petition No. 26-109 (*J.R. Simplot Co. v. Shoshone-Bannock Tribes*) for one hour of oral argument.

`claude-baseline` predicted `granted` with `probability: 0.78`, achieving `correct = 1` and `brier_score = 0.0484`, outperforming the stamped segment base rate on this `federal` arrival cell.

## Reasoning quality (`reasoning_quality = 0.93`)

Base-rate usage was verified against historical statpack build `ab6fb84c09a6` (`sha256:f8abdb31530370551ced5a16ef3db2ecf512b450e040799d9ec5d03b7b9f48c4`), reconstructed via `uv run fedcourts statpack-at` rather than the current committed statpack. `claude-baseline` applied the arrival-moment conditioning discipline accurately against `ab6fb84c09a6`, pooling the bracketed `reached` risk-set figures for `band: federal` under `sal-v3` strictly prior to OT2026 before making explicit, disciplined case-specific adjustments.

The legal and procedural analysis in `reasoning.md` is comprehensive and well-calibrated. On the pro-grant side, `claude-baseline` identified why an affirmative petition signed personally by the Solicitor General stands above the `federal` band's routine average, cited both Judge Bumatay's panel dissent and the separate en banc dissents by Judges Collins and Tung, noted the government's systemic stakes (35+ statutes, 4M+ federal acres) alongside the Court's established practice of granting SG western public-lands petitions without a circuit split (*Cowpasture*, *Babbitt*, *Andrus*), and spotted the companion Simplot petition (`Vide` No. 26-109) and industry participation on the arrival snapshot. On the countervailing side, `claude-baseline` weighed the absence of a circuit split, the certified interlocutory appeal posture, and elite respondent counsel (Neal Katyal) whose brief in opposition had not yet been filed. Every secondary mechanical claim explanation was likewise well-grounded, including recognizing that `relist-increment` from `distribution_count: 0` measures reaching at least one conference distribution. The only minor omission was not explicitly mentioning the district court's unaddressed alternative NEPA and FLPMA valuation holdings.

## Predicted reasoning (`predicted_reasoning_quality = 0.92`)

`predicted_reasoning.md` offered concrete, discriminating commitments across five central cert-stage claims, all of which were borne out by the realized record:

1. **Plenary OT2026 grant for briefing and oral argument rather than GVR or summary reversal** — *borne out* (`actual_disposition: "granted"`, `disposition_route: "plenary"`, one hour allotted for oral argument on Dec 16, 2026).
2. **One to two relists after briefing before a grant order in late 2026 or January 2027** — *borne out* (`distribution_count: 2`, reflecting one relist from the Dec 4 to the Dec 11 conference, followed by the Dec 16, 2026 grant order; first distribution slipped about three weeks past the candidate's October/early-November estimate only because respondents later received a second 30-day BIO extension to Oct 21).
3. **No CVSG** with the Solicitor General as petitioner — *borne out* (`cvsg_date: null`).
4. **Single statutory question presented taken as written without narrowing or reformulation** — *borne out* (unmodified full grant on Dec 16, 2026).
5. **Companion petition No. 26-109 (*J.R. Simplot Co.*) granted alongside or held and consolidated** — *borne out* (the Dec 16, 2026 order granted No. 26-109 alongside No. 26-96 and consolidated both cases).

Because every central commitment was specific, non-trivial from an August 2026 arrival snapshot, and borne out — with only a minor three-week shift on initial conference timing due to a subsequent BIO extension and a slight hedge between simultaneous grant-and-consolidation versus hold — the forecast earns `0.92`.

## Leakage check

`retrieval_log.json` records a `forward` run on `2026-08-16` with `result_capture_coverage: 1.0`, four months prior to the `2026-12-16` resolution. Tool calls were strictly confined to provisioned arrival files, `metrics/statpack.md`, and one zero-row `fedcourts query` on prior Supreme Court citations (`590 U.S. 604`, `529 U.S. 728`, `446 U.S. 500`), with no external web or CourtListener queries (`leakage_suspected: false`, `influenced_prediction: "not_applicable"`).
