# Retrieval Log

All external calls attempted beyond the provisioned `data/cases/txed/75274491/record/` inputs and repository files:

1. **CourtListener MCP — `call_endpoint`**
   - **Parameters:** `endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 69450881, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-entry_number"}`
   - **Purpose:** Check final docket entries in *A.F. v. Character Technologies, Inc.*, No. 2:24-cv-01014 (E.D. Tex.), a prior minor-chatbot product-liability suit involving Google before Judge Rodney Gilstrap.
   - **Result:** Failed — `Rate limit exceeded: HTTP 429: {'detail': 'Request was throttled. Rate limit exceeded: 1400/day. Expected available in 11385 seconds.'}`. No further CourtListener MCP calls were attempted after confirming daily quota exhaustion.

2. **Google Web Search — `google_web_search`**
   - **Query:** `"2:26-cv-01076" OR ("EdTech Law Center" "Tech Justice Law" Google Gemini schools lawsuit)`
   - **Result:** Returned public reporting on the December 1, 2026 filing of *Sophia et al. v. Google LLC et al.*, No. 2:26-cv-01076 (E.D. Tex.), confirming its injunctive-only posture and challenge to Google's late-2026 policy linking school Google Search access to AI features. (Note: the search summary contained inaccurate first names for several co-plaintiffs, which were disregarded in favor of the authoritative text of Entry #1 ¶¶ 21–28 in the provisioned snapshot.)

3. **Google Web Search — `google_web_search`**
   - **Query:** `"A.F. v. Character Technologies" "2:24-cv-01014" transfer OR settlement OR dismissal`
   - **Result:** Returned public reporting showing that *A.F. v. Character Technologies, Inc.*, No. 2:24-cv-01014 (E.D. Tex., Judge Gilstrap), was stayed pending arbitration in April 2025, reached a settlement in principle in January 2026, and closed on October 21, 2026 via an unopposed dismissal with prejudice.

4. **Google Web Search — `google_web_search`**
   - **Query:** `"Google Workspace for Education Terms of Service" "Santa Clara" OR "governing law" OR "venue"`
   - **Result:** Returned summaries of the standard Google Workspace for Education Terms of Service confirming California governing law and exclusive venue in the federal or state courts of Santa Clara County, California (with a standard carve-out leaving governing law and venue silent where the customer is a U.S. city, county, or state government entity).

5. **Google Web Search — `google_web_search`**
   - **Query:** `"5:26-cv-13205" OR ("Emma" "Google" "Companion Chatbot" Gemini lawsuit November 2026)`
   - **Result:** Returned public reporting on *Doe v. Google LLC*, No. 5:26-cv-13205 (N.D. Cal., removed Nov. 4, 2026), an individual personal-injury and California Companion Chatbot Law action pending in the Northern District of California (San Jose Division) referenced in the *Sophia* complaint.

6. **Google Web Search — `google_web_search`**
   - **Query:** `Google response "Workspace for Education" "AI Overviews" OR "Gemini" schools lawsuit December 2026`
   - **Result:** Returned public news coverage of the December 1, 2026 lawsuit, the late-2026 congressional letter from roughly forty lawmakers urging antitrust and consumer-protection scrutiny of Google's K-12 Search/AI tying policy, and confirmation that the suit remains newly filed with no judicial ruling or settlement announced as of December 8, 2026.

7. **Google Web Search — `google_web_search`**
   - **Query:** `"In re Social Media Adolescent Addiction" products liability negligence 2023 OR 2024 OR 2025 OR 2026`
   - **Result:** Returned summaries of Judge Yvonne Gonzalez Rogers's Rule 12 rulings in *In re Social Media Adolescent Addiction/Personal Injury Products Liability Litigation*, MDL No. 3047 (N.D. Cal.), distinguishing intangible software content/services under strict products liability while permitting targeted negligence design-defect and failure-to-warn claims on non-expressive platform features to proceed.

8. **Google Web Search — `google_web_search`**
   - **Query:** `"In re TikTok" OR "In re Google" "1404(a)" "Eastern District of Texas" "Fifth Circuit" mandamus transfer California`
   - **Result:** Returned Fifth Circuit venue-transfer mandamus precedent, notably *In re Google, L.L.C.*, No. 25-40788 (5th Cir. 2026) (granting mandamus ordering transfer from the Eastern District of Texas, Marshall Division, to the Northern District of California) and *In re TikTok, Inc.*, 85 F.4th 352 (5th Cir. 2023).
