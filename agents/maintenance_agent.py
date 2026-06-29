import os
import json
from typing import Dict, Any
from langchain_core.messages import SystemMessage, HumanMessage
from ps8.state import AgentState
from ps8.prompts.system_prompts import MAINTENANCE_AGENT_PROMPT
from ps8.agents.orchestrator import get_llm
from ps8.graph.neo4j_client import neo4j_client

def fallback_maintenance_agent(state: AgentState) -> str:
    """
    Structured fallback formatting for Maintenance Agent when LLM is unavailable.
    """
    entities = state.get("entities", {})
    tag = entities.get("equipment_tag", "P-101")
    graph_context = state.get("graph_context", {})
    retrieved_chunks = state.get("retrieved_chunks", [])
    
    eq = graph_context.get("equipment", {})
    failures = graph_context.get("failure_events", [])
    similar = graph_context.get("similar_equipment", [])
    
    # Check compliance gaps
    gaps_data = neo4j_client.query_compliance_gaps(tag)
    
    # 1. Root Cause Analysis
    rca = f"Based on the failure pattern of {tag}, "
    if failures:
        modes = [f.get("failure_mode", "General Failure") for f in failures]
        rca += f"recurring events of {', '.join(set(modes))} suggest wear and tear or incorrect lubrication. "
    else:
        rca += "no prior failures are recorded, suggesting a new anomalous condition. "
    rca += "Vibration signatures should be verified."
    
    # 2. Prioritized Checks
    checks = [
        "1. Perform vibration spectrum check to identify bearing wear [REG-105, 2025-08-01].",
        "2. Inspect seal condition and check for leakages [DOC-001, 2026-03-15].",
        "3. Check lubrication fluid level and temperature [DOC-002, 2026-01-10]."
    ]
    checks_str = "\n".join(checks)
    
    # 3. Overdue Maintenance / Compliance gaps
    gaps_lines = []
    for g in gaps_data:
        if g.get("status") == "Gap":
            gaps_lines.append(f" - WARNING: Overdue Compliance on {g.get('clause')}. Last checked: {g.get('last_checked')}.")
        else:
            gaps_lines.append(f" - COMPLIANT: {g.get('clause')} was successfully validated on {g.get('last_checked')}.")
    gaps_str = "\n".join(gaps_lines) if gaps_lines else " - No compliance clauses require verification."
    
    # 4. Similar equipment
    similar_str = ""
    if similar:
        names = [f"{s.get('tag_id', 'Unknown')} ({s.get('name', 'Similar Model')})" for s in similar]
        similar_str = f"Similar failures observed in parallel unit: {', '.join(names)}."
    else:
        similar_str = "No comparable parallel equipment found in unit."

    final_response = f"""### 1. Root Cause Diagnosis
{rca}

### 2. Prioritized Checks for Technician
{checks_str}

### 3. Compliance & Overdue Maintenance Audit
{gaps_str}

### 4. Cross-Equipment Reference
{similar_str}
"""
    return final_response

def maintenance_agent(state: AgentState) -> Dict[str, Any]:
    print("--- Entering Maintenance Agent ---")
    query = state.get("query", "")
    retrieved_chunks = state.get("retrieved_chunks", [])
    graph_context = state.get("graph_context", {})
    tag = state.get("entities", {}).get("equipment_tag", "P-101")
    
    # Query compliance gaps dynamically
    gaps = neo4j_client.query_compliance_gaps(tag)
    
    llm = get_llm()
    if llm:
        try:
            context_str = f"Question: {query}\n\nDocument Chunks:\n"
            for c in retrieved_chunks:
                context_str += f"- Doc: {c.get('doc_id')}, Date: {c.get('date')}\n  Content: {c.get('chunk')}\n"
                
            context_str += f"\nGraph Context:\n{json.dumps(graph_context, indent=2)}\n"
            context_str += f"\nCompliance Gaps:\n{json.dumps(gaps, indent=2)}\n"
            
            messages = [
                SystemMessage(content=MAINTENANCE_AGENT_PROMPT),
                HumanMessage(content=context_str)
            ]
            response = llm.invoke(messages)
            final_response = response.content.strip()
        except Exception as e:
            print(f"Maintenance Agent LLM invocation error: {e}. Using fallback formatter.")
            final_response = fallback_maintenance_agent(state)
    else:
        print("No LLM key configured. Running rule-based Maintenance Agent response.")
        final_response = fallback_maintenance_agent(state)
        
    return {"response": final_response}
