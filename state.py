from typing import TypedDict, List, Dict, Any

class AgentState(TypedDict):
    query: str
    user_id: str
    intent: str
    entities: dict          # {equipment_tag: str, concepts: List[str]}
    graph_context: dict     # nodes and edges from Neo4j traversal
    retrieved_chunks: List[dict]  # [{chunk, doc_id, date, score}]
    response: str
    sources: List[dict]     # [{doc_id, chunk, date}]
    session_id: str
