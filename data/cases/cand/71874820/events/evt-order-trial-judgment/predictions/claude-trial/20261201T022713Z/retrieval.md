# Retrieval log

Beyond the provisioned inputs, three CourtListener MCP calls:

1. `call_endpoint` `docket-entries`, docket 71874820, newest first, fields `entry_number`, `date_filed`, `description` (6 results). Purpose: see whether entry 142, blank in the snapshot, had docket text. Returned the same six latest entries as the snapshot; entry 142's description was still empty.
2. `call_endpoint` `recap-documents`, id 503273584 (the document at entry 142), metadata fields only. Returned: available, 20 pages, uploaded 30 November 2026, description "Order AND ~Util - Terminate Motions".
3. `read_document`, RECAP document 503273584, full text (about 78,600 characters). It is the order granting in part and denying in part the motion to dismiss the first amended complaint and vacating the discovery stay. I read the opening pages and the last seven. It does not end the case.

No corpus lookups (`fedcourts query`, `open-events`) and no web searches. I did not look for anyone's forecast of this event and none surfaced.
