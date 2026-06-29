# Neo4j Cypher Queries

# Entity lookup + 2-hop traversal
ENTITY_TRAVERSAL_QUERY = """
MATCH (e:Equipment {tag_id: $tag})
OPTIONAL MATCH (e)-[:FAILED_AS]->(f:FailureEvent)
OPTIONAL MATCH (e)-[:REQUIRES_COMPLIANCE]->(r:RegulatoryClause)
OPTIONAL MATCH (e)-[:SIMILAR_TO]->(s:Equipment)
RETURN e, collect(f) as failure_events, collect(r) as regulatory_clauses, collect(s) as similar_equipment
"""

# Vector search on document chunks
VECTOR_SEARCH_QUERY = """
CALL db.index.vector.queryNodes(
  'chunk_embeddings', 10, $embedding
) YIELD node, score
WHERE score > 0.75
AND node.equipment_tag = $tag
RETURN node, score
ORDER BY score DESC
LIMIT 5
"""

# Compliance gap detection
COMPLIANCE_GAP_QUERY = """
MATCH (e:Equipment {tag_id: $tag})-[:REQUIRES_COMPLIANCE]->(r:RegulatoryClause)
OPTIONAL MATCH (r)<-[:REFERENCES]-(c:DocumentChunk)
WHERE c.date > date() - duration({months: 6})
RETURN r, c IS NULL as gap
"""
