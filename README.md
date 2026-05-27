# 🧬 Aegis Research Portal: Autonomous Multi-Agent Compiler

[![LangGraph](https://img.shields.io/badge/Orchestrator-LangGraph-purple?style=flat-square&logo=python)](https://github.com/langchain-ai/langgraph)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/Frontend-React%20%26%20Vite-blue?style=flat-square&logo=react)](https://react.dev)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?style=flat-square&logo=streamlit)](https://streamlit.io)
[![Tavily](https://img.shields.io/badge/Search%20Engine-Tavily%20API-3b82f6?style=flat-square)](https://tavily.com)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)

An autonomous multi-agent deep research assistant powered by **LangGraph StateGraph**. Aegis deconstructs complex user inquiries, crawls real-time web databases via Tavily, extracts semantically structured JSON key findings via Claude/Gemini, and compiles highly-cited academic research documentation with precise inline source references.

It offers both a **modular FastAPI backend with a real-time Vite React visualization client** and a **standalone Streamlit console playground** with high-fidelity simulations.

---

## 🎨 System Architecture

Aegis is architected on top of a stateful directed acyclic graph (StateGraph). Below is the system flow mapping the interaction between the orchestrator router, web crawlers, LLM analyzers, and the shared thread memory:

![Aegis Research Portal Architecture](assets/architecture.png)

### LangGraph Workflow & State Routing
The execution flows sequentially from the **Orchestrator Node** which acts as the central router, deciding what state fields are missing and directing control dynamically to the specific worker nodes. Control is always returned to the Orchestrator after each node execution to ensure safe transitions.

```mermaid
graph TD
    %% Define Styles
    classDef orchestrator fill:#a855f7,stroke:#c084fc,stroke-width:2px,color:#fff;
    classDef search fill:#3b82f6,stroke:#93c5fd,stroke-width:2px,color:#fff;
    classDef summarizer fill:#10b981,stroke:#6ee7b7,stroke-width:2px,color:#fff;
    classDef writer fill:#f59e0b,stroke:#fde047,stroke-width:2px,color:#fff;
    classDef state fill:#1e293b,stroke:#475569,stroke-width:2px,color:#94a3b8;
    classDef completed fill:#16a34a,stroke:#4ade80,stroke-width:2px,color:#fff;

    %% Graph Nodes
    Start([START]) --> Orch
    Orch[1. Orchestrator Node]:::orchestrator
    
    %% Conditional Edges
    Orch -->|No Search Results| SearchAgent[2. Search Agent Node]:::search
    Orch -->|Has Search / No Summary| SumAgent[3. Summarizer Agent Node]:::summarizer
    Orch -->|Has Summary / No Report| WritAgent[4. Writer Agent Node]:::writer
    Orch -->|Full Compile Done| EndNode([END / COMPLETE]):::completed

    %% State loops back
    SearchAgent -->|Update Search Results| Orch
    SumAgent -->|Update Structured JSON| Orch
    WritAgent -->|Update Cited Report| Orch

    %% Subgraph Shared State
    subgraph ResearchState [ResearchState Shared Memory]
        Q[query: str]
        H[status_history: List]
        SR[search_results: List]
        SD[summary_data: JSON]
        FR[final_report: Markdown]
    end
    
    ResearchState:::state
```

---

## ⚙️ Agent Pipeline Breakdown

Aegis partitions duties across **four distinct computational nodes**:

### 1. The Orchestrator
- **Role**: State Evaluator & Dynamic Router.
- **Logic**: Inspects the `ResearchState` dictionary on every graph loop.
  - If `search_results` is empty $\rightarrow$ routes to **Search Agent**.
  - If `search_results` exists but `summary_data` is empty $\rightarrow$ routes to **Summarizer Agent**.
  - If `summary_data` exists but `final_report` is empty $\rightarrow$ routes to **Writer Agent**.
  - If all elements are populated $\rightarrow$ routes to `END` and compiles the output.

### 2. Search Agent
- **Role**: Intelligent Web Crawler & Content Filter.
- **Logic**: Queries the **Tavily Search API** with an advanced search depth to pull up to 12 raw pages. The custom agent wrapper filters out thin content, login blocks, and JavaScript-disabled cookie walls, refining the index down to **8+ high-fidelity cited references** containing rich content snippets and full source URLs.
- **Fallback**: Automatically loads structured mock schemas if keys are absent.

### 3. Summarizer Agent
- **Role**: Structured Fact Extractor & Key Concept Builder.
- **Logic**: Parses raw text segments and invokes Claude 3.5 Sonnet / Gemini 1.5 Flash using structured system instructions. It eliminates filler text and returns a strict **JSON document** outlining:
  - `core_concepts`: Technical definitions of the query's subject.
  - `key_findings`: Real-time advancements, empirical evidence, or statistical details.
  - `technological_stack`: Operational technologies or structures composing the core topic.
  - `challenges_or_limitations`: Roadblocks or scalability hurdles.
  - `relevant_sources`: An index array matching facts to crawled references.

### 4. Writer Agent
- **Role**: Technical Synthesizer & Academic Publisher.
- **Logic**: Synthesizes the structured JSON facts and crawled reference details into a beautiful **Markdown Thesis**. It dynamically embeds inline, clickable academic brackets `[1]`, `[2]` linking assertions to source URLs. The thesis finishes with an interactive **References** ledger listing markdown links for each verified web source.

---

## 🛡️ Technical Highlights

- **StateGraph Architecture**: Operates on a stateful multi-agent system. State updates are strictly trackable and reproducible.
- **Server-Sent Events (SSE) Streaming**: The FastAPI backend yields live event chunks (`event: update`) via a `StreamingResponse` as agents transitions across nodes, displaying real-time terminal logs and node states on the client.
- **Premium Dark Aesthetics**: Styled with curated dark-blue colors, neon glowing border highlights, interactive glassmorphic cards, custom badge capsules, and an auto-scrolling terminal console.
- **Dual Client Support**:
  1. **Streamlit UI**: A Python-native portal that invokes the graph in real-time, displaying active card states, terminal consoles, and interactive PDF download hooks.
  2. **Vite React UI**: A fast, fully interactive dashboard displaying live streaming progress grids and beautiful styling cards.

---

## 🚀 Installation & Quickstart

### Prerequisites
- Python 3.10 or higher
- Node.js 18.x or higher (only for React frontend)

### Environment Configuration
Create a `.env` file in the root directory (or individual `backend` and `frontend` dirs) with the following keys:

```ini
# Core LLM API Keys (Free Tier Gemini available via Google AI Studio)
GEMINI_API_KEY=your_gemini_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here

# Premium Keys (Optional)
ANTHROPIC_API_KEY=your_anthropic_key_here
OPENAI_API_KEY=your_openai_key_here
```

---

### Method A: Streamlit Portal Deployment (Python-Only)
This is the easiest and fastest way to launch the full pipeline on a unified, high-fidelity playground console.

1. **Create and Activate a Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Launch the Portal**:
   ```bash
   streamlit run streamlit_app.py
   ```
   Open your browser at `http://localhost:8501`.

---

### Method B: FastAPI Backend + React Vite Frontend (Decoupled Stack)
For custom application deployment with live streaming API support.

#### 1. Start the FastAPI Backend Server:
```bash
# In one terminal window:
source venv/bin/activate
pip install -r backend/requirements.txt

# Run the FastAPI server via uvicorn
python -m backend.main
```
The backend API documentation will be available at `http://localhost:8000/docs` and runs on port `8000`.

#### 2. Start the Vite React Frontend Client:
```bash
# In a second terminal window:
cd frontend
npm install
npm run dev
```
Open your browser at `http://localhost:5173`.

---

## 🔬 Project Directory Structure

```text
ai_re/
├── assets/
│   └── architecture.png        # High-Fidelity 3D Isometric Architecture Diagram
├── backend/
│   ├── agent_logic.py          # Core Agent Definitions (Search, Summarizer, Writer)
│   ├── main.py                 # FastAPI Web Server & SSE Streaming Generator
│   ├── requirements.txt        # Python Packages Configuration
│   └── research_graph.py       # LangGraph StateGraph & Conditional Routing
├── frontend/
│   ├── src/
│   │   ├── App.jsx             # React Live Dashboard & Visualization Client
│   │   ├── index.css           # Premium Custom HSL Style Tokens
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── .gitignore                  # Production Git Ignore Configuration
├── streamlit_app.py            # Standalone Aegis Python Portal Console
└── README.md                   # System Documentation
```

---

## 🏆 Development Team & Contributors

Developed with ❤️ by **Amogh Singh** ([124073356+amoghsingh22uec015@users.noreply.github.com](mailto:124073356+amoghsingh22uec015@users.noreply.github.com)) using the **Antigravity Multi-Agent Research Framework**.

Feel free to fork, open pull requests, and contribute to extending the core agent logic! If you enjoy using Aegis, please star the repository!
