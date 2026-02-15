# Schema Spec v0.1

## Canonical Document (JSON)
- `doc_id`, `doc_type` (paper|patent), `title`, `abstract`, `pub_date`, `language`, `source`
- `identifiers`: DOI/PMID/arXiv/patent publication/application/family
- `sections[]`: `{section_type, text, page_start, page_end}`
- `claims[]` (for patents): `{claim_no, text, independent}`

## Provenance
- `source_name`, `source_uri`, `license`, `retrieved_at`
- `extraction_model`, `extraction_version`
- `source_span`: `{section, char_start, char_end}`
- `confidence`

## Graph Model
### Node labels
`Paper`, `Patent`, `Claim`, `Concept`, `Entity`, `Method`, `Organization`, `Assignee`, `Inventor`, `PatentFamily`

### Edges
`CITES`, `MENTIONS`, `HAS_CLAIM`, `ASSIGNED_TO`, `INVENTED_BY`, `RELATES_TO`, `SAME_AS`, `HAS_CPC`, `HAS_IPC`

### Edge properties
`confidence`, `source_doc_id`, `source_span`, `created_at`, `valid_from`, `valid_to`

## Vector Payload
- collections: `doc_chunks`, `patent_claims`, `entity_profiles`
- metadata: `doc_id`, `chunk_id`, `doc_type`, `year`, `jurisdiction`, `cpc_codes`, `confidence`, `quality_tier`

## Starter Cypher queries
1. Rising concepts with low patenting
2. Assignee concentration by concept
3. Paper-to-patent lag by concept
4. Recent contradictions in a topic
5. Top bridge concepts by betweenness
6. Claims similar to candidate claim (ANN bridge)
7. Concept clusters missing cross-citations
8. Jurisdiction-wise whitespace candidates
9. Low-crowding high-momentum cells
10. Evidence chain for top opportunity
