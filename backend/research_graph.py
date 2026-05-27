import time
from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import StateGraph, START, END
from backend.agent_logic import (
    run_search_agent,
    run_summarizer_agent,
    run_writer_agent
)

# Define the State Schema
class ResearchState(TypedDict):
    query: str
    api_keys: Dict[str, str]
    status_history: List[Dict[str, Any]] # Logs of what agents are doing
    search_results: Optional[List[Dict[str, Any]]]
    summary_data: Optional[Dict[str, Any]]
    final_report: Optional[str]
    current_step: str

# Helper to append to status history safely
def add_status_log(state: ResearchState, agent: str, message: str) -> List[Dict[str, Any]]:
    history = state.get("status_history", [])
    new_log = {
        "timestamp": time.time(),
        "agent": agent,
        "message": message
    }
    # Create a new list copy to ensure LangGraph state updates correctly
    return history + [new_log]

# ==========================================
# GRAPH NODES
# ==========================================

def orchestrator_node(state: ResearchState) -> ResearchState:
    """
    Orchestrator Node: The main brain.
    Inspects state and decides what needs to happen.
    """
    query = state.get("query", "")
    search_results = state.get("search_results")
    summary_data = state.get("summary_data")
    final_report = state.get("final_report")
    
    print(f"\n[Orchestrator] Evaluating state for query: '{query}'")
    
    if not search_results:
        log_msg = "Search results empty. Directing Search Agent to collect web resources."
        agent_to_run = "search"
    elif not summary_data:
        log_msg = f"Search done ({len(search_results)} pages). Directing Summarizer Agent to extract structured facts."
        agent_to_run = "summarizer"
    elif not final_report:
        log_msg = "Fact summarization complete. Directing Writer Agent to compile a cited research report."
        agent_to_run = "writer"
    else:
        log_msg = "Research report is fully compiled. Finishing task."
        agent_to_run = "complete"

    updated_history = add_status_log(state, "Orchestrator", log_msg)
    
    return {
        **state,
        "status_history": updated_history,
        "current_step": agent_to_run
    }

def search_node(state: ResearchState) -> ResearchState:
    """
    Search Node: Calls the Search Agent.
    """
    query = state.get("query", "")
    api_keys = state.get("api_keys", {})
    
    # 1. Update log
    state["status_history"] = add_status_log(state, "Search Agent", "Initiating web crawling and snippet collection...")
    
    # 2. Run the agent
    results = run_search_agent(query, api_keys)
    
    # 3. Post logs
    updated_history = add_status_log(state, "Search Agent", f"Web search complete. Discovered {len(results)} sources.")
    
    return {
        **state,
        "search_results": results,
        "status_history": updated_history,
        "current_step": "orchestrator" # hand back control
    }

def summarizer_node(state: ResearchState) -> ResearchState:
    """
    Summarizer Node: Calls the Summarizer Agent.
    """
    query = state.get("query", "")
    search_results = state.get("search_results", [])
    api_keys = state.get("api_keys", {})
    
    # 1. Log start
    state["status_history"] = add_status_log(state, "Summarizer Agent", "Filtering raw web data and performing semantic summarization...")
    
    # 2. Run summarizer
    summary = run_summarizer_agent(query, search_results, api_keys)
    
    # 3. Log completion
    core_count = len(summary.get("core_concepts", []))
    findings_count = len(summary.get("key_findings", []))
    log_msg = f"Extracted {core_count} core concepts, {findings_count} key findings and full technology stack."
    updated_history = add_status_log(state, "Summarizer Agent", log_msg)
    
    return {
        **state,
        "summary_data": summary,
        "status_history": updated_history,
        "current_step": "orchestrator" # hand back control
    }

def writer_node(state: ResearchState) -> ResearchState:
    """
    Writer Node: Calls the Writer Agent.
    """
    query = state.get("query", "")
    summary_data = state.get("summary_data", {})
    search_results = state.get("search_results", [])
    api_keys = state.get("api_keys", {})
    
    # 1. Log start
    state["status_history"] = add_status_log(state, "Writer Agent", "Synthesizing report sections and generating source inline citations...")
    
    # 2. Run writer
    report = run_writer_agent(query, summary_data, search_results, api_keys)
    
    # 3. Log complete
    updated_history = add_status_log(state, "Writer Agent", "Successfully completed report generation and compiled references list.")
    
    return {
        **state,
        "final_report": report,
        "status_history": updated_history,
        "current_step": "orchestrator" # hand back control
    }

# ==========================================
# GRAPH ROUTING FUNCTION
# ==========================================

def route_next(state: ResearchState) -> str:
    """
    Conditional edge function that reads current_step.
    """
    step = state.get("current_step", "orchestrator")
    if step == "search":
        return "search_agent"
    elif step == "summarizer":
        return "summarizer_agent"
    elif step == "writer":
        return "writer_agent"
    else:
        return "end"

# ==========================================
# COMPILE STATEGRAPH
# ==========================================

workflow = StateGraph(ResearchState)

# Add Nodes
workflow.add_node("orchestrator", orchestrator_node)
workflow.add_node("search_agent", search_node)
workflow.add_node("summarizer_agent", summarizer_node)
workflow.add_node("writer_agent", writer_node)

# Set Entry Point
workflow.set_entry_point("orchestrator")

# Add Conditional Edges from Orchestrator
workflow.add_conditional_edges(
    "orchestrator",
    route_next,
    {
        "search_agent": "search_agent",
        "summarizer_agent": "summarizer_agent",
        "writer_agent": "writer_agent",
        "end": END
    }
)

# Connect Agents back to Orchestrator
workflow.add_edge("search_agent", "orchestrator")
workflow.add_edge("summarizer_agent", "orchestrator")
workflow.add_edge("writer_agent", "orchestrator")

# Compile
research_graph = workflow.compile()
print("[Research Graph] LangGraph successfully built and compiled.")
