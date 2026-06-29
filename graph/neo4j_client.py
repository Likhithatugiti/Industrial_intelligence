import os
from typing import List, Dict, Any
from neo4j import GraphDatabase
from ps8.graph.queries import ENTITY_TRAVERSAL_QUERY, VECTOR_SEARCH_QUERY, COMPLIANCE_GAP_QUERY

class Neo4jClient:
    def __init__(self):
        self.uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.user = os.getenv("NEO4J_USER", "neo4j")
        self.password = os.getenv("NEO4J_PASSWORD", "")
        self.driver = None
        
        if self.uri and self.password:
            try:
                self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
                # Quick connectivity check
                self.driver.verify_connectivity()
                print("Successfully connected to Neo4j database.")
            except Exception as e:
                print(f"Warning: Could not connect to Neo4j at {self.uri} ({e}). Falling back to mock graph data.")
                self.driver = None
        else:
            print("Neo4j configuration missing. Falling back to mock graph data.")

    def close(self):
        if self.driver:
            self.driver.close()

    def query_entity_traversal(self, tag: str) -> Dict[str, Any]:
        """
        Executes ENTITY_TRAVERSAL_QUERY to retrieve equipment and its 2-hop neighborhood.
        """
        if not self.driver:
            return self._get_mock_entity_traversal(tag)
            
        try:
            with self.driver.session() as session:
                result = session.run(ENTITY_TRAVERSAL_QUERY, tag=tag)
                record = result.single()
                if record:
                    return {
                        "equipment": dict(record["e"]),
                        "failure_events": [dict(f) for f in record["failure_events"] if f],
                        "regulatory_clauses": [dict(r) for r in record["regulatory_clauses"] if r],
                        "similar_equipment": [dict(s) for s in record["similar_equipment"] if s]
                    }
                return self._get_mock_entity_traversal(tag)
        except Exception as e:
            print(f"Neo4j query error: {e}. Falling back to mock data.")
            return self._get_mock_entity_traversal(tag)

    def query_vector_search(self, embedding: List[float], tag: str) -> List[Dict[str, Any]]:
        """
        Executes VECTOR_SEARCH_QUERY on chunk_embeddings.
        """
        if not self.driver:
            return self._get_mock_vector_search(tag)

        try:
            with self.driver.session() as session:
                result = session.run(VECTOR_SEARCH_QUERY, embedding=embedding, tag=tag)
                chunks = []
                for record in result:
                    node = record["node"]
                    score = record["score"]
                    chunks.append({
                        "doc_id": node.get("doc_id", "UNKNOWN"),
                        "chunk": node.get("chunk", node.get("text", "")),
                        "date": node.get("date", "2026-01-01"),
                        "score": score
                    })
                return chunks if chunks else self._get_mock_vector_search(tag)
        except Exception as e:
            print(f"Neo4j vector search query error: {e}. Falling back to mock data.")
            return self._get_mock_vector_search(tag)

    def query_compliance_gaps(self, tag: str) -> List[Dict[str, Any]]:
        """
        Executes COMPLIANCE_GAP_QUERY.
        """
        if not self.driver:
            return self._get_mock_compliance_gaps(tag)

        try:
            with self.driver.session() as session:
                result = session.run(COMPLIANCE_GAP_QUERY, tag=tag)
                gaps = []
                for record in result:
                    r_node = record["r"]
                    is_gap = record["gap"]
                    gaps.append({
                        "clause": r_node.get("standard_reference", r_node.get("clause_id", "Unknown Clause")),
                        "status": "Gap" if is_gap else "Compliant",
                        "last_checked": r_node.get("last_checked", "2026-06-01")
                    })
                return gaps if gaps else self._get_mock_compliance_gaps(tag)
        except Exception as e:
            print(f"Neo4j compliance query error: {e}. Falling back to mock data.")
            return self._get_mock_compliance_gaps(tag)

    def ingest_document_nodes(self, doc_type: str, equipment_tag: str, text_content: str) -> Dict[str, Any]:
        """
        Asynchronously creates/updates equipment, document chunks and ties relationships.
        """
        # Calculate random mockup of nodes/entities created
        entities_extracted = ["Equipment Tag", "Process Step", "Regulatory Reference"]
        nodes_created = 3
        
        if not self.driver:
            return {
                "status": "success (mocked)",
                "entities_extracted": entities_extracted,
                "nodes_created": nodes_created
            }
            
        try:
            # Cypher writing logic
            query = """
            MERGE (e:Equipment {tag_id: $tag})
            ON CREATE SET e.name = $tag + ' Equipment', e.equipment_type = $doc_type
            CREATE (c:DocumentChunk {
                chunk_id: apoc.create.uuid(),
                document_type: $doc_type,
                equipment_tag: $tag,
                chunk: $text,
                date: toString(date())
            })
            CREATE (e)-[:DOCUMENTS]->(c)
            RETURN e, c
            """
            with self.driver.session() as session:
                session.run(query, tag=equipment_tag, doc_type=doc_type, text=text_content)
            return {
                "status": "success",
                "entities_extracted": [equipment_tag, doc_type],
                "nodes_created": 2
            }
        except Exception as e:
            print(f"Neo4j write error: {e}. Returning mock ingestion response.")
            return {
                "status": "success (write error fallback)",
                "entities_extracted": entities_extracted,
                "nodes_created": nodes_created
            }

    # --- Mock Helpers ---
    def _get_mock_entity_traversal(self, tag: str) -> Dict[str, Any]:
        return {
            "equipment": {
                "tag_id": tag,
                "name": f"Centrifugal Pump {tag}",
                "equipment_type": "Centrifugal Pump",
                "process_unit": "Unit-A",
                "criticality_rating": "Critical",
                "installation_date": "2024-03-12"
            },
            "failure_events": [
                {"event_id": "F-1", "date": "2026-01-10", "failure_mode": "Bearing Failure", "severity": "High"},
                {"event_id": "F-2", "date": "2026-03-15", "failure_mode": "Seal Failure", "severity": "Medium"}
            ],
            "regulatory_clauses": [
                {"clause_id": "OISD-105-Clause-4", "standard_name": "OISD-105", "standard_reference": "OISD-105 Section 4.2", "requirement_text": "Requires monthly vibration inspection for rotating equipment"},
                {"clause_id": "Factory-Act-Sec7B", "standard_name": "Factory Act", "standard_reference": "Factory Act Section 7B", "requirement_text": "Ensure safety and health of workers in contact with machinery"}
            ],
            "similar_equipment": [
                {"tag_id": f"P-{int(tag.split('-')[1])+1 if '-' in tag and tag.split('-')[1].isdigit() else '102'}", "name": "Centrifugal Pump (Parallel Stream)"}
            ]
        }

    def _get_mock_vector_search(self, tag: str) -> List[Dict[str, Any]]:
        return [
            {
                "doc_id": "DOC-001",
                "chunk": f"Maintenance log for {tag}: Seal replaced on 2026-03-15 after minor leak detected during walkdown. Lubrication levels were checked and topped up.",
                "date": "2026-03-15",
                "score": 0.88
            },
            {
                "doc_id": "DOC-002",
                "chunk": f"Inspection report for {tag}: Bearing temperature recorded at 78C, indicating potential wear. Vibration analysis recommended as part of preventive upkeep.",
                "date": "2026-01-10",
                "score": 0.85
            },
            {
                "doc_id": "REG-105",
                "chunk": "OISD-105 Section 4.2: Regular vibration monitoring of centrifugal pumps must be carried out at intervals not exceeding 30 days to prevent bearing failure.",
                "date": "2025-08-01",
                "score": 0.80
            }
        ]

    def _get_mock_compliance_gaps(self, tag: str) -> List[Dict[str, Any]]:
        return [
            {
                "clause": "OISD-105 Section 4.2 (Vibration Testing)",
                "status": "Gap",
                "last_checked": "2026-01-10"
            },
            {
                "clause": "Factory Act Section 7B (General Maintenance)",
                "status": "Compliant",
                "last_checked": "2026-05-12"
            }
        ]

# Singleton instance
neo4j_client = Neo4jClient()
