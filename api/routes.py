from fastapi import APIRouter, File, UploadFile, Form
from pydantic import BaseModel
from typing import List, Optional
from ps8.state import AgentState
from ps8.pipeline import pipeline_app
from ps8.graph.neo4j_client import neo4j_client

router = APIRouter()

class QueryRequest(BaseModel):
    user_id: str
    query: str

class QueryResponse(BaseModel):
    answer: str
    sources: List[dict]
    confidence: float

@router.post("/query", response_model=QueryResponse)
async def query_pipeline(req: QueryRequest):
    initial_state = AgentState(
        query=req.query,
        user_id=req.user_id,
        intent="",
        entities={},
        graph_context={},
        retrieved_chunks=[],
        response="",
        sources=[],
        session_id="default_session"
    )
    
    # Run the state machine
    final_state = pipeline_app.invoke(initial_state)
    
    # Calculate confidence based on top vector score or default
    chunks = final_state.get("retrieved_chunks", [])
    confidence = float(max([c.get("score", 0.90) for c in chunks])) if chunks else 0.85
    
    return QueryResponse(
        answer=final_state.get("response", "No response generated."),
        sources=final_state.get("sources", []),
        confidence=round(confidence, 2)
    )

@router.post("/ingest")
async def ingest_document(
    file: UploadFile = File(...),
    doc_type: str = Form(...),
    equipment_tag: str = Form(...)
):
    try:
        content = await file.read()
        text_content = content.decode("utf-8", errors="ignore")
    except Exception as e:
        text_content = f"Could not read upload binary: {str(e)}"

    res = neo4j_client.ingest_document_nodes(
        doc_type=doc_type,
        equipment_tag=equipment_tag,
        text_content=text_content
    )
    
    return {
        "status": res.get("status", "success"),
        "entities_extracted": res.get("entities_extracted", [equipment_tag, doc_type]),
        "nodes_created": res.get("nodes_created", 2)
    }

@router.get("/graph/{entity_id}")
async def get_graph(entity_id: str):
    res = neo4j_client.query_entity_traversal(entity_id)
    
    nodes = []
    edges = []
    
    # Extract central equipment node
    eq = res.get("equipment", {})
    if eq:
        nodes.append({"id": eq.get("tag_id"), "label": "Equipment", "properties": eq})
        
        # Extract surrounding nodes and map edges
        for f in res.get("failure_events", []):
            f_id = f.get("event_id", "F-UNK")
            nodes.append({"id": f_id, "label": "FailureEvent", "properties": f})
            edges.append({"source": eq.get("tag_id"), "target": f_id, "type": "FAILED_AS"})
            
        for r in res.get("regulatory_clauses", []):
            r_id = r.get("clause_id", "R-UNK")
            nodes.append({"id": r_id, "label": "RegulatoryClause", "properties": r})
            edges.append({"source": eq.get("tag_id"), "target": r_id, "type": "REQUIRES_COMPLIANCE"})
            
        for s in res.get("similar_equipment", []):
            s_id = s.get("tag_id", "S-UNK")
            nodes.append({"id": s_id, "label": "Equipment", "properties": s})
            edges.append({"source": eq.get("tag_id"), "target": s_id, "type": "SIMILAR_TO"})
            
    return {
        "nodes": nodes,
        "edges": edges,
        "ring_id": f"ring_{entity_id}"
    }

@router.get("/compliance/{equipment_tag}")
async def get_compliance(equipment_tag: str):
    gaps = neo4j_client.query_compliance_gaps(equipment_tag)
    return {
        "gaps": gaps
    }
