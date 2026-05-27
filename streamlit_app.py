import os
import json
import time
import asyncio
import streamlit as st
from dotenv import load_dotenv

# Load local environment variables if available
load_dotenv()

# Import the compiled graph
try:
    from backend.research_graph import research_graph
except ImportError:
    # If package imports are strict about paths, adjust sys.path
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from backend.research_graph import research_graph

# Configure Streamlit page parameters
st.set_page_config(
    page_title="Aegis Research Portal",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inject modern, premium dark CSS styles (glowing borders, customized console, specific badge pill styling)
st.markdown("""
<style>
    /* Premium Theme Configuration */
    :root {
        --color-bg: #0b0f19;
        --color-card: #151c2e;
        --color-accent: #3b82f6;
        --color-orchestrator: #a855f7;
        --color-search: #3b82f6;
        --color-summarizer: #10b981;
        --color-writer: #f59e0b;
        --color-text: #f1f5f9;
        --color-text-dim: #94a3b8;
        --border-glow: rgba(59, 130, 246, 0.15);
    }
    
    /* Header Banner Styling */
    .header-banner {
        background: linear-gradient(135deg, #1e1b4b 0%, #0f172a 100%);
        border: 1px solid rgba(168, 85, 247, 0.2);
        border-radius: 16px;
        padding: 28px 24px;
        margin-bottom: 24px;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3), 0 0 15px 1px rgba(168, 85, 247, 0.1);
    }
    .header-banner h1 {
        font-family: 'Outfit', 'Inter', sans-serif;
        font-size: 2.2rem;
        background: linear-gradient(to right, #c084fc, #6366f1);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0 0 10px 0;
        font-weight: 700;
    }
    .header-banner p {
        color: #94a3b8;
        font-size: 1rem;
        line-height: 1.6;
        margin: 0 0 16px 0;
    }
    
    /* Badge styling */
    .skills-container {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
    }
    .skill-badge {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 99px;
        padding: 4px 14px;
        font-size: 0.8rem;
        color: #e2e8f0;
        font-weight: 500;
        transition: all 0.2s ease;
    }
    .skill-badge:hover {
        background: rgba(99, 102, 241, 0.1);
        border-color: rgba(99, 102, 241, 0.3);
        box-shadow: 0 0 8px rgba(99, 102, 241, 0.25);
    }
    
    /* Premium Agent Node Visualizer */
    .node-container {
        background: #111827;
        border: 1px solid #374151;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 16px;
        transition: all 0.3s ease;
    }
    .node-active-orchestrator {
        border-color: #a855f7;
        box-shadow: 0 0 15px rgba(168, 85, 247, 0.2);
    }
    .node-active-search {
        border-color: #3b82f6;
        box-shadow: 0 0 15px rgba(59, 130, 246, 0.2);
    }
    .node-active-summarizer {
        border-color: #10b981;
        box-shadow: 0 0 15px rgba(16, 185, 129, 0.2);
    }
    .node-active-writer {
        border-color: #f59e0b;
        box-shadow: 0 0 15px rgba(245, 158, 11, 0.2);
    }
    
    /* Terminal Console logs styling */
    .terminal-container {
        background-color: #05070f;
        border: 1px solid #1e293b;
        border-radius: 12px;
        padding: 16px;
        font-family: 'Fira Code', 'Courier New', Courier, monospace;
        height: 380px;
        overflow-y: auto;
        box-shadow: inset 0 2px 8px rgba(0,0,0,0.8);
    }
    .terminal-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        border-bottom: 1px solid #1e293b;
        padding-bottom: 8px;
        margin-bottom: 12px;
        color: #64748b;
        font-size: 0.8rem;
    }
    .terminal-log-row {
        margin-bottom: 10px;
        font-size: 0.85rem;
        line-height: 1.5;
        border-left: 2px solid transparent;
        padding-left: 8px;
    }
    .log-badge-orchestrator { border-color: #a855f7; color: #d8b4fe; }
    .log-badge-search { border-color: #3b82f6; color: #93c5fd; }
    .log-badge-summarizer { border-color: #10b981; color: #6ee7b7; }
    .log-badge-writer { border-color: #f59e0b; color: #fde047; }
    
    /* Citation styling */
    .citation-ref {
        background: rgba(59, 130, 246, 0.1);
        border: 1px solid rgba(59, 130, 246, 0.25);
        color: #60a5fa;
        padding: 1px 5px;
        border-radius: 4px;
        font-size: 0.8rem;
        font-weight: bold;
        box-shadow: 0 0 6px rgba(59, 130, 246, 0.15);
    }
</style>
""", unsafe_allow_html=True)

# Helper function to format logs beautifully in Streamlit
def format_log_row(log):
    timestamp_str = time.strftime('%H:%M:%S', time.localtime(log.get("timestamp", time.time())))
    agent = log.get("agent", "System")
    message = log.get("message", "")
    
    agent_class = "log-badge-orchestrator"
    if "Search" in agent:
        agent_class = "log-badge-search"
    elif "Summarizer" in agent:
        agent_class = "log-badge-summarizer"
    elif "Writer" in agent:
        agent_class = "log-badge-writer"
        
    return f"""
    <div class="terminal-log-row {agent_class}">
        <span style="color: #64748b; font-weight: 500;">[{timestamp_str}]</span> 
        <strong style="text-transform: uppercase; font-size: 0.8rem;">{agent}:</strong> 
        <span style="color: #e2e8f0;">{message}</span>
    </div>
    """

# Sidebar: API Credentials & Configuration Options
st.sidebar.markdown("### 🔑 API Credentials Configuration")
st.sidebar.markdown(
    "Configure your keys to enable real-time search & live LLM generations.\n\n"
    "💡 **Free Tier Setup**: Enter your **Tavily** and **Gemini** keys (leaving Claude blank) to run a 100% free live pipeline!\n\n"
    "If left blank, the app will deploy a high-fidelity simulated playground."
)

tavily_key = st.sidebar.text_input(
    "Tavily API Key (Search - Free Tier)",
    value=os.environ.get("TAVILY_API_KEY", ""),
    type="password",
    help="Enter your tvly-... key (1,000 free searches/mo available at tavily.com)"
)

gemini_key = st.sidebar.text_input(
    "Gemini API Key (LLM Synthesis - Free Tier)",
    value=os.environ.get("GEMINI_API_KEY", ""),
    type="password",
    help="Enter your AIzaSy... key (Generous free tier with 15 RPM / 1M TPM available at Google AI Studio)"
)

anthropic_key = st.sidebar.text_input(
    "Anthropic Claude Key (Paid Premium Option)",
    value=os.environ.get("ANTHROPIC_API_KEY", ""),
    type="password",
    help="Enter your sk-ant-... key for paid Claude-3.5-Sonnet execution"
)

# Display status of current execution mode
has_keys = tavily_key or anthropic_key or gemini_key
if has_keys:
    if gemini_key and not anthropic_key:
        st.sidebar.success("⚡ Live API Active (Free Gemini Tier)")
    elif anthropic_key:
        st.sidebar.success("⚡ Live API Active (Claude Premium)")
    else:
        st.sidebar.success("⚡ Live API Active")
else:
    st.sidebar.info("🎮 Playground Simulation Active")

# Main Header Area
st.markdown("""
<div class="header-banner">
    <h1>Aegis Research Portal</h1>
    <p>
        An autonomous multi-agent research compiler powered by <strong>LangGraph</strong>. 
        Deconstruct complex queries, crawl real-time web databases via Tavily, extract semantically structured 
        JSON via Claude, and compile highly-cited academic research documentation dynamically.
    </p>
    <div class="skills-container">
        <span class="skill-badge" title="Stateful agentic graph builder">LangGraph StateGraph</span>
        <span class="skill-badge" title="3-agent modular orchestration pipeline">Search ➔ Summarizer ➔ Writer</span>
        <span class="skill-badge" title="Anthropic Claude API models">Claude LLM API</span>
        <span class="skill-badge" title="Tavily API search crawler tool">Tavily Search Wrapper</span>
        <span class="skill-badge" title="Inline citations referencing source URLs">RAG & URL Citations</span>
    </div>
</div>
""", unsafe_allow_html=True)

# Query input console panel
st.markdown("### 🔎 Agent Query Interface")
query_input = st.text_input(
    "Enter a technical topic or deep research question:",
    placeholder="e.g., Recent breakthroughs in room-temperature superconductivity",
)

# Preset options helper
presets = [
    "Recent breakthroughs in room-temperature superconductivity",
    "Best practices for multi-agent system state management",
    "The impact of quantum computing on modern RSA encryption",
    "Comparative analysis of PyTorch 2.0 vs JAX for deep learning"
]

st.markdown("<span style='font-size:0.85rem; color:#94a3b8; font-weight:500;'>⚡ Quick Preset Inquiries:</span>", unsafe_allow_html=True)
cols = st.columns(len(presets))
selected_preset = None
for idx, preset in enumerate(presets):
    if cols[idx].button(preset.split("in ")[-1].split("for ")[-1], key=f"preset_{idx}"):
        selected_preset = preset

# Calculate active query to run
query_to_run = selected_preset or query_input

# State variables initializations
if "status_history" not in st.session_state:
    st.session_state.status_history = []
if "search_results" not in st.session_state:
    st.session_state.search_results = None
if "summary_data" not in st.session_state:
    st.session_state.summary_data = None
if "final_report" not in st.session_state:
    st.session_state.final_report = None
if "current_node" not in st.session_state:
    st.session_state.current_node = "idle"

# Trigger button
run_btn = st.button("🚀 Deploy Multi-Agent Compile", type="primary", use_container_width=True, disabled=not query_to_run)

# Execution grid
dashboard_placeholder = st.empty()

if run_btn and query_to_run:
    # 1. Reset state for new run
    st.session_state.status_history = []
    st.session_state.search_results = None
    st.session_state.summary_data = None
    st.session_state.final_report = None
    st.session_state.current_node = "orchestrator"
    
    # 2. Configure keys
    api_keys = {
        "tavily": tavily_key,
        "anthropic": anthropic_key,
        "gemini": gemini_key,
        "openai": ""
    }
    
    initial_state = {
        "query": query_to_run,
        "api_keys": api_keys,
        "status_history": [],
        "search_results": None,
        "summary_data": None,
        "final_report": None,
        "current_step": "orchestrator"
    }

    # Start visualization layout
    with dashboard_placeholder.container():
        left_col, right_col = st.columns([1, 1])
        
        with left_col:
            st.markdown("#### ⚙️ Pipeline Orchesration Engine")
            
            # Nodes status cards
            orchestrator_card = st.empty()
            search_card = st.empty()
            summarizer_card = st.empty()
            writer_card = st.empty()
            
            st.markdown("#### 📟 Live Orchestration Log")
            terminal_placeholder = st.empty()
            
        with right_col:
            st.markdown("#### 📄 Compiled Citations report")
            report_placeholder = st.empty()

    # Define simple cards updating routine
    def draw_node_cards(active_node, state):
        def make_html_card(node_num, name, desc, color_class, is_active):
            active_class = f"node-active-{color_class}" if is_active else ""
            status_dot = "🟢 ACTIVE" if is_active else "⚪ IDLE"
            border_color = "rgba(255,255,255,0.1)"
            
            if is_active:
                if color_class == "orchestrator": border_color = "#a855f7"
                elif color_class == "search": border_color = "#3b82f6"
                elif color_class == "summarizer": border_color = "#10b981"
                elif color_class == "writer": border_color = "#f59e0b"
                
            return f"""
            <div class="node-container {active_class}" style="border-color: {border_color};">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <strong style="color:var(--color-text); font-size:1.05rem;">{node_num}. {name}</strong>
                    <span style="font-size:0.75rem; font-weight:700; color:{border_color if is_active else '#64748b'}">{status_dot}</span>
                </div>
                <div style="color:var(--color-text-dim); font-size:0.85rem; margin-top:6px;">{desc}</div>
            </div>
            """
            
        with left_col:
            orchestrator_card.markdown(make_html_card(
                "1", "Orchestrator Node", 
                "LangGraph router node that assesses state values and determines optimal conditional edges.", 
                "orchestrator", active_node == "orchestrator"
            ), unsafe_allow_html=True)
            
            search_card.markdown(make_html_card(
                "2", "Search Agent Node", 
                f"Tavily API wrapper retrieving 8+ rich sources. Current state: {len(state.get('search_results') or [])} sources indexed.", 
                "search", active_node == "search_agent"
            ), unsafe_allow_html=True)
            
            summarizer_card.markdown(make_html_card(
                "3", "Summarizer Agent Node", 
                "Parses search raw text, performs semantic extraction, and structures output in JSON schema.", 
                "summarizer", active_node == "summarizer_agent"
            ), unsafe_allow_html=True)
            
            writer_card.markdown(make_html_card(
                "4", "Writer Agent Node", 
                "Generates detailed cited academic reports and formatted markdown with interactive reference sheets.", 
                "writer", active_node == "writer_agent"
            ), unsafe_allow_html=True)

    # Initial drawing
    draw_node_cards("orchestrator", initial_state)
    
    # Run the graph and stream states
    try:
        # We invoke the graph's stream function
        # For seamless Streamlit UI updates, we fetch steps and update our states
        for step_output in research_graph.stream(initial_state):
            node_name = list(step_output.keys())[0]
            current_state = step_output[node_name]
            
            # Store updates in session state
            st.session_state.current_node = node_name
            st.session_state.status_history = current_state.get("status_history", [])
            st.session_state.search_results = current_state.get("search_results")
            st.session_state.summary_data = current_state.get("summary_data")
            st.session_state.final_report = current_state.get("final_report")
            
            # Redraw UI Components
            draw_node_cards(node_name, current_state)
            
            # Render Terminal Console Rows
            terminal_html = '<div class="terminal-container">'
            terminal_html += '<div class="terminal-header"><span>AEGIS LOG TERMINAL v1.0.0</span><span>ONLINE</span></div>'
            for log in st.session_state.status_history:
                terminal_html += format_log_row(log)
            terminal_html += '</div>'
            terminal_placeholder.markdown(terminal_html, unsafe_allow_html=True)
            
            # Update Report Output
            if st.session_state.final_report:
                report_placeholder.markdown(st.session_state.final_report)
            elif node_name == "search_agent":
                report_placeholder.info("🔍 Search completed! Discovered sources are loaded. Awaiting Summarization...")
            elif node_name == "summarizer_agent":
                report_placeholder.info("🧬 Core facts extracted successfully into JSON. Synthesizing citations and compiling report...")
            else:
                report_placeholder.warning("⏳ LangGraph agents processing. Research thesis compiling...")
                
            # Pace the stream transitions so the visual states are clear to the user
            time.sleep(1.0)
            
        # Draw final complete state
        draw_node_cards("complete", current_state)
        
        # Display completion banner and download action hooks
        with right_col:
            st.success("🏆 Thesis compiled successfully by Aegis Research Pipeline!")
            
            # Action controls
            report_text = st.session_state.final_report
            if report_text:
                st.download_button(
                    label="📥 Download Report as Markdown",
                    data=report_text,
                    file_name=f"{query_to_run.lower().replace(' ', '_')}_report.md",
                    mime="text/markdown",
                    use_container_width=True
                )
                
    except Exception as e:
        st.error(f"Execution Error during LangGraph run: {e}")
        st.session_state.current_node = "idle"

# Static display if not running but results exist in session
elif st.session_state.final_report:
    with dashboard_placeholder.container():
        left_col, right_col = st.columns([1, 1])
        
        with left_col:
            st.markdown("#### ⚙️ Pipeline Orchestration Engine")
            # Render inactive complete cards
            def make_html_card(node_num, name, desc, status_text):
                return f"""
                <div class="node-container" style="border-color: rgba(255,255,255,0.08);">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <strong style="color:var(--color-text); font-size:1.05rem;">{node_num}. {name}</strong>
                        <span style="font-size:0.75rem; font-weight:700; color:#10b981">✓ COMPLETE</span>
                    </div>
                    <div style="color:var(--color-text-dim); font-size:0.85rem; margin-top:6px;">{desc}</div>
                </div>
                """
            st.markdown(make_html_card("1", "Orchestrator Node", "LangGraph router node that assessed state values and determined optimal routing.", "✓ COMPLETE"), unsafe_allow_html=True)
            st.markdown(make_html_card("2", "Search Agent Node", f"Tavily API wrapper retrieved 8+ rich sources. {len(st.session_state.search_results or [])} sources indexed.", "✓ COMPLETE"), unsafe_allow_html=True)
            st.markdown(make_html_card("3", "Summarizer Agent Node", "Parsed search raw text, performed semantic extraction, and structured in JSON schema.", "✓ COMPLETE"), unsafe_allow_html=True)
            st.markdown(make_html_card("4", "Writer Agent Node", "Generated detailed cited academic reports and formatted markdown.", "✓ COMPLETE"), unsafe_allow_html=True)
            
            st.markdown("#### 📟 Live Orchestration Log")
            terminal_html = '<div class="terminal-container">'
            terminal_html += '<div class="terminal-header"><span>AEGIS LOG TERMINAL v1.0.0</span><span>ONLINE</span></div>'
            for log in st.session_state.status_history:
                terminal_html += format_log_row(log)
            terminal_html += '</div>'
            st.markdown(terminal_html, unsafe_allow_html=True)
            
        with right_col:
            st.markdown("#### 📄 Compiled Citations Report")
            st.markdown(st.session_state.final_report)
            st.success("🏆 Thesis compiled successfully by Aegis Research Pipeline!")
            st.download_button(
                label="📥 Download Report as Markdown",
                data=st.session_state.final_report,
                file_name="research_report.md",
                mime="text/markdown",
                use_container_width=True
            )
else:
    # Beautiful welcome workspace placeholder
    st.info("💡 Enter a query above or click a quick preset to launch the multi-agent LangGraph compiler playground!")
