# Reasoning

**Number: P(stay granted in whole or in part | not mooted) = 0.015.**

## What I read
- Snapshot `2026-12-09.json`: a capital application (26A815), linked with 26-6349, from the Eleventh Circuit (No. 26-14376), one docket entry — the application submitted to Justice Thomas on Dec 8, 2026. `context.json`: forward mode, band null (normal for interim), no response requested, not referred, zero amicus.
- `record/documents/application.txt` (4 pages, complete, not OCR). It is a short, largely formulaic stay application. It recites the Barefoot standard and asserts that Florida's refusal to treat a re-entered judgment and sentence (after one underlying conviction was reversed for insufficient evidence) as opening renewed postconviction review violates Fourteenth Amendment due process. It develops no split, cites no decision below by name, and does not address the last-minute-filing equities. The certiorari petition itself was not provisioned, so I do not know the precise question presented or the ground on which the Eleventh Circuit ruled; I infer from the posture (federal habeas, Eleventh Circuit, warrant pending) that it likely involves a second-or-successive or COA ruling, but that is inference.
- No decision below, response, or related docket was provisioned. The corpus row for 26-6349 shows it docketed Dec 8 with no distribution.

## Base rates
- Scored baseline: the statpack's interim pool for an OT2026 application (ten prior Terms, finer reading) is 156/1337 = 11.7%, read from the bottom-right cell of the "Substantive applications by applicant class" table, which the pack says is that pool. It clears the 50 floor.
- The cell that actually describes this application is `private` x `capital`: 10/288 = 3.5%. I leaned on that cell, not the margin; the whole-pool rate is driven by federal and state applicants, who win far more often.
- I go below 3.5% for three reasons. (1) Those ten Terms include 2017–2021, when the Court still occasionally stayed executions; in recent Terms grants to condemned applicants have been nearly nonexistent, and to my knowledge the Court denied every stay application arising from Florida's heavy run of warrants in 2025–2026. That recollection is from general knowledge, not from a committed table, so discount it accordingly. (2) The few capital grants in recent years rested on distinctive claims (religious-exercise in the chamber, DNA-testing access, a State's confession of error); this is a procedural due-process claim about state postconviction review reaching the Court through federal habeas, the kind the Court routinely declines. (3) The application is thin and filed two days before the execution, which the Court weighs against the applicant.
- I keep a nonzero floor (~1.5%) because I have not seen the petition or the decision below, and a "new judgment" argument has some doctrinal footing (Magwood-type reasoning) that could be stronger than the application lets on.

## Other claims
- `referral-increment` 0.95: capital stay applications are almost always referred to the Court; the remainder covers the application being mooted or a docket text that does not record the referral.
- `response-requested-increment` 0.03: the State responds on its own in warrant cases; a formal call is rare and time is short.
- `amicus-increment` 0.02: two days, a case-specific claim.
- `order-writers`: small numbers everywhere; Sotomayor and Jackson highest because they are the Justices who most often write or note dissents on execution-eve denials. Justice Sotomayor dissented from denial of this prisoner's 2019 Hurst-related petition (surfaced in a CourtListener search), a minor reason to keep her number up.

## Retrieval and limits
The CourtListener opinion search returned only pre-2020 Crain decisions; nothing on the 2026 Eleventh Circuit ruling. I did not search the web. No outcome information for this application surfaced. The priors query returned only extension applications and was not useful.
