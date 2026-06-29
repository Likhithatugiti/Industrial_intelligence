import os
import json
from typing import Dict, Any
from ps8.state import AgentState
from ps8.graph.neo4j_client import neo4j_client

def ingestion_agent(state: AgentState) -> Dict[str, Any]:
    print("--- Entering Ingestion Agent ---")
    query = state.get("query", "")
    entities = state.get("entities", {})
    tag = entities.get("equipment_tag", "P-101")
    
    # Check if query is structured JSON representing ingestion params
    doc_type = "Maintenance Record"
    text_content = query
    
    try:
        data = json.loads(query)
        if isinstance(data, dict):
            doc_type = data.get("doc_type", doc_type)
            text_content = data.get("text", query)
            tag = data.get("equipment_tag", tag)
    except Exception:
        # Standard query string
        pass
        
    ingest_result = neo4j_client.ingest_document_nodes(
        doc_type=doc_type,
        equipment_tag=tag,
        text_content=text_content
    )
    
    response_msg = f"Ingestion processed for tag {tag}. Status: {ingest_result.get('status')}. Nodes created: {ingest_result.get('nodes_created')}."
    
    return {
        "response": response_msg,
        "sources": [{"doc_id": "INGEST-NEW", "chunk": text_content, "date": "Current"}]
    }
