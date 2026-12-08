# Retrieval Log

`context.json` placed this cell in `forward` mode (`snapshot_date: "2026-12-08"`). All retrieval calls attempted beyond the provisioned files in `data/cases/arwd/73729630/record/` and `events/evt-order-trial-judgment/event.yaml` are listed below.

## 1. Local Corpus CLI

- `uv run fedcourts paths --court "arwd" --docket "73729630" --event "evt-order-trial-judgment" --role predictor`
  - **Result:** Resolved `case_id` (`arwd/73729630`), `corpus` (`corpus/corpus.db`), and `event` path (`data/cases/arwd/73729630/events/evt-order-trial-judgment/event.yaml`). No `fedcourts query` or `fedcourts open-events` corpus queries were run (Supreme Court priors do not apply to district-court events).

## 2. CourtListener MCP Server Calls (All Throttled / Unavailable)

1. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=11244803, fields=["id", "case_name", "date_filed", "sub_opinions", "judges"])`
   - **Purpose:** Inspect the opinion cluster (`11244803`) referenced in the provisioned snapshot header (`clusters` array), corresponding to the November 10, 2026 Order on Motion to Stay.
   - **Result:** Error — `HTTP 429: Rate limit exceeded: 1400/day. Expected available in 11305 seconds.`
2. `mcp_courtlistener_search(type="r", q=""MDL No. 3205" OR ("Grok" AND ("2255" OR "Sexual Exploitation" OR "Spicy Mode"))", fields=["caseName", "court_id", "docketNumber", "docket_id", "dateFiled", "suitNature"], num_results=20)`
   - **Purpose:** Locate RECAP dockets and rulings in related Grok minor-exploitation cases and MDL No. 3205.
   - **Result:** Error — `HTTP 429: Rate limit exceeded: 1400/day. Expected available in 11297 seconds.`
3. `mcp_courtlistener_search(type="o", q="("X.AI" OR "xAI") AND "Grok"", fields=["caseName", "court_id", "docketNumber", "dateFiled", "cluster_id", "opinions", "snippet"], num_results=15)`
   - **Purpose:** Check indexed district or appellate opinions in parallel xAI/Grok suits.
   - **Result:** Error — `fetch failed` (concurrent upstream rate-limit error).

Following the prompt contract ("When an MCP call errors, proceed on the provisioned inputs and say so in `reasoning.md`"), no further CourtListener MCP calls or direct REST calls were attempted.

## 3. Web Searches (`google_web_search`, Forward Mode)

All web queries explicitly excluded forecasting platforms and repository mirrors (`-fedcourtsai -github -polymarket -kalshi -metaculus`) where case-related, and no third-party forecasts or odds surfaced.

1. `google_web_search(query=""MDL No. 3205" OR "MDL 3205" Grok JPML -fedcourtsai -github -polymarket -kalshi -metaculus")`
   - **Result:** Confirmed that the JPML held oral argument in *In re: x.AI/Grok Artificial Intelligence Minor Sexual Exploitation Litigation* (MDL No. 3205) on December 3, 2026 in New Orleans; no Transfer Order had issued as of December 8, 2026; plaintiffs requested centralization in W.D. Ark. before Chief Judge Timothy L. Brooks; and related class actions in N.D. Cal. were consolidated on October 23, 2026 before Judge P. Casey Pitts (*In re Grok Sexualized Content Litigation*, No. 5:26-cv-00772).
2. `google_web_search(query=""5:26-cv-05193" OR "Timothy L. Brooks" Grok "X.AI" -fedcourtsai -github -polymarket -kalshi -metaculus")`
   - **Result:** Confirmed that `5:26-cv-05193-TLB` is the designated Lead Case in W.D. Ark.; summarized key dates from the November 23, 2026 Initial Scheduling Order (`#34`), which set Rule 26(f) meeting reports due March 24, 2027 and a Case Management Hearing for April 12, 2027; noted defendants' stay motion was denied/mooted as case coordination proceeded; and surfaced cited Masha's Law precedent (*M.H. v. Omegle.com LLC*, 11th Cir. 2024; *Amy v. Apple Inc.*, N.D. Cal. 2026; *Prewett v. Weems*, 6th Cir. 2014).
3. `google_web_search(query=""16-118-119" "5-14-139" Arkansas deepfake")`
   - **Result:** Confirmed statutory structure of Arkansas Act 827 of 2025 (enacting Ark. Code Ann. § 5-14-139 and § 16-118-121, cited as § 16-118-119 in legislative drafts and Count 4 of the Complaint), which creates an express private civil cause of action against both deepfake creators and prompt-based image-generation technology developers that lacked "reasonable safeguards" to prevent nonconsensual sexually explicit deepfakes, providing actual, compensatory, and punitive damages, injunctive relief, and attorney's fees.
4. `google_web_search(query=""Grok" ("motion to dismiss" OR "arbitration" OR "Section 230") ("X.AI" OR "xAI") California lawsuit -fedcourtsai -github -polymarket -kalshi -metaculus")`
   - **Result:** Surfaced parallel N.D. Cal. xAI rulings and filings, including *Rose v. X.AI LLC* (No. 5:26-cv-05648, Oct. 22, 2026 order denying xAI's motion to compel arbitration for lack of conspicuous notice) and parallel California deepfake filings arguing generative AI platforms act as "information content providers" outside 47 U.S.C. § 230(c)(1).
5. `google_web_search(query=""MDL 3205" OR "MDL No. 3205" OR "In re Grok Sexualized Content Litigation" "Northern District" "Western District of Arkansas" -fedcourtsai -github -polymarket -kalshi -metaculus")`
   - **Result:** Confirmed that on September 28, 2026 in *In re Grok Sexualized Content Litigation* (No. 5:26-cv-00772-PCP, N.D. Cal.), Judge P. Casey Pitts denied xAI's motion to stay and transfer the California actions to Texas under X's Terms-of-Service forum-selection clause; also noted xAI's February 2026 corporate reorganization under SpaceX and separate N.D. Tex. user-indemnification suits.
6. `google_web_search(query=""Section 230" ("2255" OR "Masha's Law" OR "1595") ("Eighth Circuit" OR "Omegle" OR "generative AI") -fedcourtsai -github -polymarket -kalshi -metaculus")`
   - **Result:** Confirmed controlling Eighth Circuit Section 230 baseline (*Johnson v. Arden*, 614 F.3d 785 (8th Cir. 2010)), Eleventh Circuit § 2255 / § 1595 / FOSTA analysis (*M.H. v. Omegle.com LLC*, 11th Cir. 2024), and product-design / algorithmic material-contribution authorities (*A.M. v. Omegle.com*, D. Or. 2022; *Anderson v. TikTok*, 3d Cir. 2024).
