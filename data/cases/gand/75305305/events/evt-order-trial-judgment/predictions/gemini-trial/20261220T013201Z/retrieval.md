# Retrieval Log

## 1. CourtListener MCP Calls (3 attempted; all throttled HTTP 429)

1. `mcp_courtlistener_call_endpoint` — `endpoint_id="docket-entries"`, `num_results=50`, `query={"docket": 75305305, "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"]}`
   - **Result:** Error / HTTP 429 rate-limit throttled (`Request was throttled. Rate limit exceeded: 300/hour. Expected available in 1639 seconds.`).
2. `mcp_courtlistener_search` — `type="r"`, `party_name="Fetcherr"`
   - **Result:** Error / HTTP 429 rate-limit throttled (`Rate limit exceeded: 300/hour. Expected available in 1639 seconds.`).
3. `mcp_courtlistener_search` — `type="r"`, `case_name="Delta Air Lines"`, `filed_after="2025-01-01"`, `q="Fetcherr OR wiretap OR 2520 OR pricing"`
   - **Result:** Error / HTTP 429 rate-limit throttled (`Rate limit exceeded: 300/hour. Expected available in 1638 seconds.`).

Per prompt instructions, no direct CourtListener REST fallback was attempted after the MCP server returned HTTP 429.

## 2. Local Corpus Lookups

- None (`corpus/corpus.db` is not staged in this environment, and the Supreme Court corpus priors do not cover district-court trial events). `uv run fedcourts paths --court "gand" --docket "75305305" --event "evt-order-trial-judgment" --role predictor` was executed solely to resolve paths per the prompt contract.

## 3. Web Searches (`google_web_search` — 5 queries)

1. **Query:** `"Forman" "Delta Air Lines" "Fetcherr" "Sabre" -fedcourtsai -site:fedcourts.ai`
   - **Returned:** Public legal-news summaries confirming *Forman et al. v. Delta Air Lines, Inc., Fetcherr, Inc., and Sabre Corporation*, No. 1:26-cv-07320-MHC (N.D. Ga., filed Dec. 1, 2026), remains at the initial complaint stage before Judge Mark H. Cohen with summonses issued Dec. 2, 2026, no responsive motions filed yet as of mid-to-late December 2026, Delta's public denial that it uses personal data to set individualized fares, and context on the October 28, 2026 FTC Section 6(b) surveillance-pricing orders. No external forecast or probability surfaced.
2. **Query:** `"Delta" "Contract of Carriage" OR "Terms of Use" arbitration "Rule 16" OR "Privacy Policy" -fedcourtsai -site:fedcourts.ai`
   - **Returned:** Summaries of Delta's domestic Contract of Carriage Rule 16(D) ("lowest applicable published fare") and Rule 4 (Privacy Policy reference), confirming that Delta Air Lines' domestic Contract of Carriage historically contains **no** mandatory passenger arbitration clause.
3. **Query:** `"Mark H. Cohen" ("2511" OR "16-9-93" OR "41713" OR "intrusion upon seclusion" OR "tracking") "Northern District of Georgia" -fedcourtsai -site:fedcourts.ai`
   - **Returned:** Coverage of *Forman v. Delta Air Lines* assigned to Judge Mark H. Cohen and overview of the federal Wiretap Act (18 U.S.C. § 2511), O.C.G.A. § 16-9-93, and ADA preemption (49 U.S.C. § 41713) issues in the suit; no separate prior opinion by Judge Cohen on pixel wiretapping surfaced.
4. **Query:** `("Northern District of Georgia" OR "Eleventh Circuit") ("2511(2)(d)" OR "crime-tort" OR "16-9-93") ("pixel" OR "tracking" OR "cookies" OR "session replay") -Forman -fedcourtsai -site:fedcourts.ai`
   - **Returned:** Northern District of Georgia precedent split on ECPA § 2511(2)(d) crime-tort exception and O.C.G.A. § 16-9-93 in website-tracking suits: *T.D. v. Piedmont Healthcare, Inc.*, No. 1:23-cv-05416-TWT (N.D. Ga. Aug. 28, 2024) (dismissing ECPA and O.C.G.A. § 16-9-93 claims where commercial motivation lacked an independent criminal/tortious purpose) and *Doe v. CRH Healthcare, LLC*, No. 1:25-cv-06353-TWT (N.D. Ga. July 29, 2026) (same), contrasted with *Doe v. Wellstar Health System, Inc.*, No. 1:24-cv-01748-JPB (N.D. Ga. Aug. 21, 2025) (denying MTD based on HIPAA predicate, followed by a $4.25M class settlement in July 2026), and confirming no binding Eleventh Circuit pixel-tracking decision as of late 2026.
5. **Query:** `("Airline Deregulation Act" OR "41713") ("Privacy Policy" OR "wiretap" OR "CIPA" OR "ECPA" OR "session replay" OR "Contract of Carriage") ("Delta Air Lines" OR "Eleventh Circuit" OR "Wolens") -Forman -fedcourtsai -site:fedcourts.ai`
   - **Returned:** Controlling Eleventh Circuit and airline-tracking ADA preemption precedents: *Koutsouradis v. Delta Air Lines, Inc.*, 427 F.3d 1339 (11th Cir. 2005) (broad Eleventh Circuit definition of air-carrier "services"); *American Airlines, Inc. v. Wolens*, 513 U.S. 219 (1995); *Dolan v. JetBlue Airways Corp.*, 385 F. Supp. 3d 1338 (S.D. Fla. 2019) (ADA preempts privacy-policy-based state claims); *Fudge v. Delta Air Lines, Inc.*, No. 2:24-cv-04531 (C.D. Cal. Oct. 4, 2024) (ADA preempts CIPA wiretap and Privacy Policy contract claims over Delta.com tracking); and *McGarry v. Delta Air Lines, Inc.*, 2019 WL 2558199 (C.D. Cal. June 18, 2019), *aff'd*, 812 F. App'x 591 (9th Cir. 2020) (Delta's Privacy Policy expressly disclaims being a contract, defeating *Wolens* contract exception).
