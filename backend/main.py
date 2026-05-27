import os
import json
import asyncio
import time
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Optional

# Import the compiled graph
from backend.research_graph import research_graph

app = FastAPI(
    title="Multi-Agent Research Assistant API",
    description="FastAPI Backend for LangGraph Multi-Agent Search and Synthesizer system."
)

# Enable CORS for localhost frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins in development
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

class ResearchRequest(BaseModel):
    query: str
    tavily_key: Optional[str] = None
    gemini_key: Optional[str] = None
    openai_key: Optional[str] = None
    anthropic_key: Optional[str] = None

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "frameworks": ["FastAPI", "LangGraph", "LangChain"]
    }

async def research_stream_generator(query: str, api_keys: Dict[str, str]):
    """
    Runs the LangGraph research workflow and yields SSE state updates.
    """
    initial_state = {
        "query": query,
        "api_keys": api_keys,
        "status_history": [],
        "search_results": None,
        "summary_data": None,
        "final_report": None,
        "current_step": "orchestrator"
    }

    # Yield initial start state (hide keys)
    safe_init = {**initial_state, "api_keys": {}}
    yield f"data: {json.dumps({'event': 'start', 'state': safe_init})}\n\n"
    await asyncio.sleep(0.5)

    try:
        # We run the graph in a loop using research_graph.stream
        # Since stream() is synchronous, we run it in an async thread pool or 
        # iterate safely using asyncio.to_thread or standard loop to avoid blocking.
        
        loop = asyncio.get_event_loop()
        
        # Helper function to run the stream iteration step
        def run_graph_stream():
            return list(research_graph.stream(initial_state))

        # Run the entire graph
        # For simplicity and smooth streaming, we will invoke the graph steps one by one, 
        # or capture the stream. Let's iterate over the generator in a thread pool.
        
        # We can write a custom generator that runs in a thread pool:
        def get_steps():
            for output in research_graph.stream(initial_state):
                yield output

        # Fetch steps synchronously in a thread to keep FastAPI async loop fully open
        steps_generator = await loop.run_in_executor(None, get_steps)
        
        for step_output in steps_generator:
            node_name = list(step_output.keys())[0]
            current_state = step_output[node_name]
            
            # Hide api keys for security
            safe_state = {**current_state, "api_keys": {}}
            
            # Yield the update
            yield f"data: {json.dumps({'event': 'update', 'node': node_name, 'state': safe_state})}\n\n"
            
            # Pacing delay so the UI displays the agent thoughts and processes clearly
            await asyncio.sleep(1.2)
            
        # Yield final completed event
        yield f"data: {json.dumps({'event': 'complete'})}\n\n"
        
    except Exception as e:
        print(f"Error executing LangGraph: {e}")
        yield f"data: {json.dumps({'event': 'error', 'message': str(e)})}\n\n"

@app.post("/api/research")
async def research_endpoint(req: ResearchRequest):
    """
    POST Endpoint that triggers the research flow and returns a Server-Sent Events stream.
    """
    api_keys = {
        "tavily": req.tavily_key or "",
        "gemini": req.gemini_key or "",
        "openai": req.openai_key or "",
        "anthropic": req.anthropic_key or ""
    }
    
    return StreamingResponse(
        research_stream_generator(req.query, api_keys),
        media_type="text/event-stream"
    )

if __name__ == "__main__":
    import uvicorn
    # Default run
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
