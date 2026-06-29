import os
import json
import re
from typing import Dict, Any
from langchain_core.messages import SystemMessage, HumanMessage
from ps8.state import AgentState
from ps8.prompts.system_prompts import ORCHESTRATOR_PROMPT
from ps8.graph.neo4j_client import neo4j_client
from ps8.graph.embeddings import embedding_client

def get_llm():
    """
    Returns an LLM client (Groq or Google) depending on configured environment variables.
    """
    groq_key = os.getenv("GROQ_API_KEY")
    google_key = os.getenv("GOOGLE_API_KEY") # or standard GCP keys
    
    if groq_key:
        try:
            from langchain_groq import ChatGroq
            return ChatGroq(api_key=groq_key, model="llama3-8b-8192", temperature=0.0)
        except Exception as e:
            print(f"Error loading ChatGroq: {e}")
            
    if google_key:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(google_api_key=google_key, model="gemini-1.5-flash", temperature=0.0)
        except Exception as e:
            print(f"Error loading ChatGoogleGenerativeAI: {e}")
            
    return None

def fallback_orchestrator(query: str) -> Dict[str, Any]:
    """
    Rule-based fallback parser for intent routing and entity extraction if LLM keys are absent.
    """
    query_lower = query.lower()
    
    # 1. Classify intent
    if "ingest" in query_lower or "upload" in query_lower:
        intent = "ingest"
    elif "maintenance" in query_lower or "fail" in query_lower or "rca" in query_lower or "vibrat" in query_lower:
        intent = "maintenance"
    elif "compliance" in query_lower or "gap" in query_lower or "oisd" in query_lower or "audit" in query_lower:
        intent = "compliance"
    else:
        intent = "query"
        
    # 2. Extract equipment tag (e.g. P-101, HX-204, etc.)
    tags = re.findall(r'[A-Za-z]+-\d+', query)
    equipment_tag = tags[0].upper() if tags else "P-101"
    
    # 3. Extract concepts
    concepts = []
    for word in ["vibration", "leak", "temperature", "seal", "bearing", "pressure", "standard", "oisd"]:
        if word in query_lower:
            concepts.append(word)
            
    return {
        "intent": intent,
        "entities": {
            "equipment_tag": equipment_tag,
            "concepts": concepts
        }
    }

def orchestrator_agent(state: AgentState) -> Dict[str, Any]:
    print(f"--- Entering Orchestrator ---")
    query = state.get("query", "")
    llm = get_llm()
    
    intent = "query"
    entities = {"equipment_tag": "P-101", "concepts": []}
    
    if llm:
        try:
            messages = [
                SystemMessage(content=ORCHESTRATOR_PROMPT),
                HumanMessage(content=query)
            ]
            response = llm.invoke(messages)
            content = response.content.strip()
            
            # Clean JSON if wrapped in markdown blocks
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
                
            parsed = json.loads(content)
            intent = parsed.get("intent", "query")
            entities = parsed.get("entities", {"equipment_tag": "P-101", "concepts": []})
        except Exception as e:
            print(f"Orchestrator LLM invocation error: {e}. Using fallback parser.")
            fallback = fallback_orchestrator(query)
            intent = fallback["intent"]
            entities = fallback["entities"]
    else:
        print("No LLM key configured. Running rule-based Orchestrator fallback.")
        fallback = fallback_orchestrator(query)
        intent = fallback["intent"]
        entities = fallback["entities"]
        
    # Normalize equipment_tag
    tag = entities.get("equipment_tag", "P-101")
    if not tag:
        tag = "P-101"
    entities["equipment_tag"] = tag
    
    print(f"Orchestrator classified intent: '{intent}' for tag: '{tag}'")
    
    # Run Neo4j traversal and vector search
    graph_context = neo4j_client.query_entity_traversal(tag)
    
    # Generate query embedding
    embedding = embedding_client.get_embedding(query)
    
    # Run vector search
    retrieved_chunks = neo4j_client.query_vector_search(embedding, tag)
    
    # Map sources format
    sources = [{"doc_id": c["doc_id"], "chunk": c["chunk"], "date": c["date"]} for c in retrieved_chunks]
    
    return {
        "intent": intent,
        "entities": entities,
        "graph_context": graph_context,
        "retrieved_chunks": retrieved_chunks,
        "sources": sources
    }

def route_intent(state: AgentState) -> str:
    """
    Routing logic function to choose the next node based on classified intent.
    """
    intent = state.get("intent", "query")
    if intent == "compliance":
        return "maintenance"
    if intent not in ["query", "maintenance", "ingest"]:
        return "query"
    return intent
