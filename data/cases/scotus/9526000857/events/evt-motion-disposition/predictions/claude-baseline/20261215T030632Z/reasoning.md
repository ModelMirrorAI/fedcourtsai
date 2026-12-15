# Reasoning: why 0.005

**Inputs read.** The snapshot `2026-11-22.json` (one entry: application for a stay submitted to Justice Jackson, 21 Nov 2026; arrival-position cut, so nothing later is in my baseline), `context.json` (forward mode, band null, no response requested, not referred, zero amicus), and `record/documents/application.txt` (23 pages, OCR-derived, not truncated). I did not consult the Court's live docket page; the forecast rests on the provisioned record.

**The application.** A self-represented applicant asks for a stay of Massachusetts Supreme Judicial Court orders of 22 October and 19 November 2026 and for an injunction against eviction proceedings and against alleged obstruction of her filings, pending a certiorari petition. The appended SJC rescript (read from OCR text; I rely on its substance, not on any figure) shows the appeals were dismissed because she did not file certificates of service on the respondents after an extended deadline, and that the court added she would lose anyway: her G. L. c. 211, § 3 petition asked a state court to vacate two federal district court decisions and a Housing Court judgment and to order a monetary settlement. The federal claims pressed here (indigent access under Boddie and M.L.B.; recusal under Caperton and Williams) are asserted in conclusory terms, with no showing they were passed on below.

**Base rate.** I read the statpack's interim section, whose caption is the scored-base-rate version. The scored pool for an OT2026 application (ten prior Terms, finer reading) is 156/1337 = 11.7%, well above the floor of 50. That pool is dominated in its grants by government applicants. The applicant-class table gives `private`, `unmarked` (not capital) 63/906 = 7.0%; that is the cell I read, and the caption class is right (the applicant is a private individual). It moved me from 11.7% to about 7% before case specifics.

**Adjustment down from 7%.** The private cell still mixes counselled applications with real federal questions and pro se filings like this one. Features here that put it at the bottom of that cell:
- pro se, in forma pauperis, no counsel on either side of the docket;
- the judgment below rests on independent state procedural grounds, so certiorari jurisdiction over the federal claims is doubtful;
- a stay of orders that merely dismissed appeals would change nothing, and the injunction sought is against proceedings not before the SJC in these dockets; an original injunction from a Circuit Justice requires indisputably clear legal rights;
- no rung of the escalation ladder has fired.
Applications of this shape are denied essentially always. I leave 0.5% for the unforeseeable.

**Other claims.** Response requested 0.01: a Circuit Justice calls for a response only where she is considering relief. Referral 0.12: the application will not be referred on its first pass, but pro se applicants often renew a denied application to another Justice under Rule 22.4, and renewed applications are by practice referred to the Court; I have no committed cut for that rate, so this is my judgement. Amicus 0.005. Order-writers near zero for every Justice.

**Corpus query.** One `fedcourts query` run for denied 2020s SCOTUS rows returned cert-petition priors unrelated to this application; it did not move the number.

**Where to discount me.** The application text is OCR-derived and the SJC docket pages in the appendix are partly unreadable, so my account of the proceedings below comes from the rescript opinion text. The referral number is the softest: it depends on the applicant's own persistence, which the filing history below (dozens of motions) suggests is high, against the chance the renewal is not accepted for filing or is not made.

**Big-case score 0.02.** Stakes are confined to the applicant.
