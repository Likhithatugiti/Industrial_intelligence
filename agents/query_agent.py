import os
from typing import Dict, Any
from langchain_core.messages import SystemMessage, HumanMessage
from ps8.state import AgentState
from ps8.prompts.system_prompts import QUERY_AGENT_PROMPT
from ps8.agents.orchestrator import get_llm

def fallback_query_agent(state: AgentState) -> str:
    """
    Structured fallback formatting for Query Agent when LLM is unavailable.
    """
    query = state.get("query", "")
    entities = state.get("entities", {})
    tag = entities.get("equipment_tag", "P-101")
    graph_context = state.get("graph_context", {})
    retrieved_chunks = state.get("retrieved_chunks", [])
    
    eq = graph_context.get("equipment", {})
    failures = graph_context.get("failure_events", [])
    
    # 1. Direct Answer
    answer = f"Based on the plant documentation, equipment {tag} ({eq.get('equipment_type', 'Pump')}) located in {eq.get('process_unit', 'Process Area')} is currently being analyzed for query: '{query}'."
    
    # 2. Supporting details
    detail_lines = []
    if failures:
        detail_lines.append(f"Historically, {tag} has experienced {len(failures)} failure events:")
        for f in failures:
            detail_lines.append(f" - [{f.get('date', 'N/A')}] {f.get('failure_mode', 'General Failure')} (Severity: {f.get('severity', 'Medium')})")
    else:
        detail_lines.append(f"No failure events were found in the graph database for {tag}.")
        
    if retrieved_chunks:
        detail_lines.append("\nRelevant procedural snippets retrieved:")
        for idx, chunk in enumerate(retrieved_chunks):
            doc_id = chunk.get("doc_id", "DOC-UNK")
            dt = chunk.get("date", "2026")
            text = chunk.get("chunk", "")
            detail_lines.append(f" - Snippet from {doc_id} on {dt}: \"{text[:120]}...\" [{doc_id}, {dt}]")
            
    supporting_detail = "\n".join(detail_lines)
    
    # 3. Source list
    sources_lines = ["Sources consulted:"]
    for c in retrieved_chunks:
        sources_lines.append(f" - Document ID: {c.get('doc_id')}, Date: {c.get('date')}")
    sources = "\n".join(sources_lines)
    
    final_response = f"""### Direct Answer
{answer}

### Supporting Details
{supporting_detail}

### Source List
{sources}"""
    return final_response

def query_agent(state: AgentState) -> Dict[str, Any]:
    print("--- Entering Query Agent ---")
    query = state.get("query", "")
    retrieved_chunks = state.get("retrieved_chunks", [])
    graph_context = state.get("graph_context", {})
    
    llm = get_llm()
    if llm:
        try:
            context_str = f"Question: {query}\n\nDocument Chunks:\n"
            for c in retrieved_chunks:
                context_str += f"- Doc: {c.get('doc_id')}, Date: {c.get('date')}\n  Content: {c.get('chunk')}\n"
                
            context_str += f"\nKnowledge Graph context for equipment:\n{json.dumps(graph_context, indent=2)}\n"
            
            messages = [
                SystemMessage(content=QUERY_AGENT_PROMPT),
                HumanMessage(content=context_str)
            ]
            response = llm.invoke(messages)
            final_response = response.content.strip()
        except Exception as e:
            print(f"Query Agent LLM invocation error: {e}. Using fallback formatter.")
            final_response = fallback_query_agent(state)
    else:
        print("No LLM key configured. Running rule-based Query Agent response.")
        final_response = fallback_query_agent(state)
        
    return {"response": final_response}
