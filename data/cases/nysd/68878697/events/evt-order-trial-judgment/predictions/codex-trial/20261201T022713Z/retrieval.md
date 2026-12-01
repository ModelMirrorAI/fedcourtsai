CourtListener MCP lookups beyond the provisioned record were as follows.

1. `get_endpoint_item` for docket 73641108 identified the companion case as *Sony Music Entertainment v. Uncharted Labs, Inc.*, No. 1:26-cv-06120, filed July 20, 2026.
2. `call_endpoint` for entry 1 on that docket failed field validation because the endpoint rejected nested RECAP document field names.
3. `search` of RECAP for SDNY No. 1:26-cv-06120, document 1, returned the complaint and its exhibit listing asserted recordings.
4. `search` for Second Circuit opinions in *Yout*, No. 22-2760, returned zero matches. The search concerned authority cited at ECF 156.
5. `call_endpoint` for the 15 most recent docket entries on companion docket 73641108 returned an answer at ECF 25, administrative and reassignment entries, and a November 30 entry with an empty description.
6. `read_document` for RECAP document 486877706, chunk 0, returned the opening of the companion complaint, including the 30,117 recordings asserted, the relationship to the original action and the labels’ licensing allegations.
7. `search` of RECAP for SDNY No. 1:26-cv-06120, document 25, located Udio’s August 27 answer, RECAP document 491660992.
8. `read_document` for RECAP document 491660992, chunk 0, returned Udio’s responses, including its admission in paragraph 7 that the UMG and Warner settlements included licenses.
