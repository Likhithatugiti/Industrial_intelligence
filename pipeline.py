from langgraph.graph import StateGraph, END
from ps8.state import AgentState
from ps8.agents.orchestrator import orchestrator_agent, route_intent
from ps8.agents.query_agent import query_agent
from ps8.agents.maintenance_agent import maintenance_agent
from ps8.agents.ingestion_agent import ingestion_agent

# Assemble LangGraph
workflow = StateGraph(AgentState)

# Add nodes
workflow.add_node("orchestrator", orchestrator_agent)
workflow.add_node("query_agent", query_agent)
workflow.add_node("maintenance_agent", maintenance_agent)
workflow.add_node("ingestion_agent", ingestion_agent)

# Set starting point
workflow.set_entry_point("orchestrator")

# Set conditional edges
workflow.add_conditional_edges("orchestrator", route_intent, {
    "query": "query_agent",
    "maintenance": "maintenance_agent",
    "ingest": "ingestion_agent"
})

# Terminal edges to END
workflow.add_edge("query_agent", END)
workflow.add_edge("maintenance_agent", END)
workflow.add_edge("ingestion_agent", END)

# Compile graph app
pipeline_app = workflow.compile()
