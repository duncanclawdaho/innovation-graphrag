// innovation-graphrag bootstrap.cypher
// Neo4j 5.x constraints/indexes + starter analytics query snippets.

// -----------------------------------------------------------------------------
// 1) Core uniqueness constraints
// -----------------------------------------------------------------------------
CREATE CONSTRAINT paper_doc_id IF NOT EXISTS
FOR (p:Paper)
REQUIRE p.doc_id IS UNIQUE;

CREATE CONSTRAINT patent_doc_id IF NOT EXISTS
FOR (p:Patent)
REQUIRE p.doc_id IS UNIQUE;

CREATE CONSTRAINT claim_key IF NOT EXISTS
FOR (c:Claim)
REQUIRE (c.doc_id, c.claim_no) IS UNIQUE;

CREATE CONSTRAINT concept_name IF NOT EXISTS
FOR (c:Concept)
REQUIRE c.name IS UNIQUE;

CREATE CONSTRAINT entity_key IF NOT EXISTS
FOR (e:Entity)
REQUIRE e.entity_id IS UNIQUE;

CREATE CONSTRAINT method_name IF NOT EXISTS
FOR (m:Method)
REQUIRE m.name IS UNIQUE;

CREATE CONSTRAINT organization_name IF NOT EXISTS
FOR (o:Organization)
REQUIRE o.name IS UNIQUE;

CREATE CONSTRAINT assignee_name IF NOT EXISTS
FOR (a:Assignee)
REQUIRE a.name IS UNIQUE;

CREATE CONSTRAINT inventor_name IF NOT EXISTS
FOR (i:Inventor)
REQUIRE i.name IS UNIQUE;

CREATE CONSTRAINT patent_family_id IF NOT EXISTS
FOR (f:PatentFamily)
REQUIRE f.family_id IS UNIQUE;

// -----------------------------------------------------------------------------
// 2) Lookup/performance indexes
// -----------------------------------------------------------------------------
CREATE INDEX paper_pub_date IF NOT EXISTS
FOR (p:Paper)
ON (p.pub_date);

CREATE INDEX patent_pub_date IF NOT EXISTS
FOR (p:Patent)
ON (p.pub_date);

CREATE INDEX patent_jurisdiction IF NOT EXISTS
FOR (p:Patent)
ON (p.jurisdiction);

CREATE INDEX concept_frequency IF NOT EXISTS
FOR (c:Concept)
ON (c.mention_count);

CREATE INDEX claim_independent IF NOT EXISTS
FOR (c:Claim)
ON (c.independent);

CREATE TEXT INDEX concept_name_text IF NOT EXISTS
FOR (c:Concept)
ON EACH [c.name, c.aliases];

// -----------------------------------------------------------------------------
// 3) Relationship property index for evidence filters
// -----------------------------------------------------------------------------
CREATE INDEX rel_source_doc_id IF NOT EXISTS
FOR ()-[r:MENTIONS]-()
ON (r.source_doc_id);

// -----------------------------------------------------------------------------
// 4) Starter query snippets (adjust labels/properties to your ingest model)
// -----------------------------------------------------------------------------

// Q1) Rising concepts with low patenting
MATCH (c:Concept)
OPTIONAL MATCH (p:Paper)-[:MENTIONS]->(c)
  WHERE p.pub_date >= date() - duration('P3Y')
OPTIONAL MATCH (t:Patent)-[:MENTIONS]->(c)
  WHERE t.pub_date >= date() - duration('P3Y')
WITH c, count(DISTINCT p) AS papers_3y, count(DISTINCT t) AS patents_3y
WHERE papers_3y >= 10 AND patents_3y <= 2
RETURN c.name AS concept, papers_3y, patents_3y,
       toFloat(papers_3y) / (patents_3y + 1) AS paper_to_patent_ratio
ORDER BY paper_to_patent_ratio DESC, papers_3y DESC
LIMIT 50;

// Q2) Assignee concentration by concept
MATCH (a:Assignee)<-[:ASSIGNED_TO]-(p:Patent)-[:MENTIONS]->(c:Concept)
WITH c, a, count(*) AS patents
WITH c, collect({assignee: a.name, patents: patents}) AS by_assignee,
     sum(patents) AS total_patents
RETURN c.name AS concept,
       total_patents,
       [x IN by_assignee | x.patents][0..5] AS top_assignee_counts,
       by_assignee[0..5] AS top_assignees
ORDER BY total_patents DESC
LIMIT 50;

// Q3) Paper-to-patent lag by concept
MATCH (c:Concept)
OPTIONAL MATCH (c)<-[:MENTIONS]-(p:Paper)
WITH c, min(p.pub_date) AS first_paper
OPTIONAL MATCH (c)<-[:MENTIONS]-(t:Patent)
WITH c, first_paper, min(t.pub_date) AS first_patent
WHERE first_paper IS NOT NULL AND first_patent IS NOT NULL
RETURN c.name AS concept,
       first_paper,
       first_patent,
       duration.between(first_paper, first_patent) AS lag
ORDER BY lag DESC
LIMIT 100;

// Q4) Recent contradictions in a topic
MATCH (c:Concept {name: $topic})
MATCH (a:Paper)-[r1:RELATES_TO]->(c)
MATCH (b:Paper)-[r2:RELATES_TO]->(c)
WHERE r1.relation = 'supports'
  AND r2.relation = 'contradicts'
  AND a.pub_date >= date() - duration('P2Y')
  AND b.pub_date >= date() - duration('P2Y')
RETURN c.name AS concept,
       a.doc_id AS supporting_doc,
       b.doc_id AS contradicting_doc,
       r1.confidence AS support_conf,
       r2.confidence AS contradict_conf
ORDER BY (r1.confidence + r2.confidence) DESC
LIMIT 50;

// Q5) Top bridge concepts by betweenness (requires GDS projection)
// CALL gds.graph.project('conceptGraph', 'Concept', {RELATES_TO: {orientation:'UNDIRECTED'}});
// CALL gds.betweenness.stream('conceptGraph') YIELD nodeId, score
// RETURN gds.util.asNode(nodeId).name AS concept, score
// ORDER BY score DESC LIMIT 50;

// Q6) Claims similar to candidate claim (ANN bridge via external vector store)
// 1) Run ANN in vector DB with candidate embedding => top chunk_ids
// 2) Feed ids into Cypher:
WITH $candidate_chunk_ids AS chunkIds
MATCH (cl:Claim)
WHERE cl.chunk_id IN chunkIds
RETURN cl.doc_id, cl.claim_no, cl.text, cl.similarity_score
ORDER BY cl.similarity_score DESC
LIMIT 20;

// Q7) Concept clusters missing cross-citations
MATCH (c1:Concept)-[:RELATES_TO]-(c2:Concept)
WHERE c1.cluster_id <> c2.cluster_id
WITH c1.cluster_id AS cluster_a, c2.cluster_id AS cluster_b, count(*) AS links
WHERE links < 3
RETURN cluster_a, cluster_b, links
ORDER BY links ASC
LIMIT 50;

// Q8) Jurisdiction-wise whitespace candidates
MATCH (c:Concept)
OPTIONAL MATCH (p:Paper)-[:MENTIONS]->(c)
OPTIONAL MATCH (t:Patent)-[:MENTIONS]->(c)
WITH c, count(DISTINCT p) AS papers,
     collect(DISTINCT t.jurisdiction) AS jurisdictions,
     count(DISTINCT t) AS patents
WHERE papers > 20 AND patents < 10
RETURN c.name AS concept, papers, patents, jurisdictions
ORDER BY papers DESC
LIMIT 100;

// Q9) Low-crowding high-momentum cells
MATCH (c:Concept)
OPTIONAL MATCH (p:Paper)-[:MENTIONS]->(c)
  WHERE p.pub_date >= date() - duration('P2Y')
OPTIONAL MATCH (t:Patent)-[:MENTIONS]->(c)
  WHERE t.pub_date >= date() - duration('P2Y')
WITH c, count(DISTINCT p) AS paper_momentum, count(DISTINCT t) AS patent_crowding
WHERE paper_momentum >= 15 AND patent_crowding <= 3
RETURN c.name AS concept, paper_momentum, patent_crowding,
       paper_momentum * 1.0 / (patent_crowding + 1) AS opportunity_score
ORDER BY opportunity_score DESC
LIMIT 50;

// Q10) Evidence chain for top opportunity
MATCH (c:Concept {name: $concept})
MATCH (p)-[m:MENTIONS]->(c)
OPTIONAL MATCH (p)-[r:RELATES_TO]->(e:Entity)
RETURN c.name AS concept,
       labels(p) AS source_type,
       p.doc_id AS source_doc,
       m.source_span AS mention_span,
       m.confidence AS mention_conf,
       type(r) AS relation,
       e.name AS related_entity,
       r.source_span AS relation_span,
       r.confidence AS relation_conf
ORDER BY mention_conf DESC, relation_conf DESC
LIMIT 100;
