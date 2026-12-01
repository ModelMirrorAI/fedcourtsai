## CourtListener MCP lookups

1. Queried the RECAP documents endpoint for attachment 2 to Doe ECF 6 (docket entry 484787835), the corrected public complaint. The endpoint rejected the attachment-number filter.
2. Searched Florida Middle District opinions for “Garcia v. Character Technologies” filed before November 30, 2026. The opinion search returned zero results.
3. Retried the RECAP documents lookup for Doe ECF 6 using only the docket-entry filter. It returned only the unavailable main motion, document 500636120.
4. Searched Florida Middle District RECAP docket 6:24-cv-01903 for entries in the May 20–23, 2025 date window to locate the Garcia pleading order. The search returned HTTP 429.
5. Searched the same Garcia docket for “settlement” in the January 5–10, 2026 entry-date window. The search returned ECF 242, a January 7 notice of resolution.
6. Read the first 3,000 characters of Garcia ECF 242 (RECAP document 464312744). The parties reported a mediated settlement in principle of all claims and requested a stay to complete the agreement.
7. Searched the Garcia docket in the same May window with a dismissal-description filter. The search returned HTTP 429.
8. Queried the docket-entries endpoint for the Garcia docket (69300919) on May 21, 2025. The endpoint returned HTTP 429.
9. Retried the May 21 docket-entries query. It returned ECF 115, granting in part and denying in part four dismissal motions and directing the defendants to answer.
10. Queried the RECAP documents endpoint for the Garcia order’s docket entry (426058367). It returned available document 440217013.
11. Searched document 440217013 for “failure to warn.” The retrieved passages explained why the allegations about how the parent would have responded to a warning sufficed at the pleading stage.
