import { useState, useEffect, useRef } from 'react';
import { 
  Search, 
  Brain, 
  Cpu, 
  FileText, 
  Sparkles, 
  Terminal, 
  ArrowRight, 
  ChevronDown, 
  ChevronUp, 
  Download, 
  Copy, 
  ExternalLink, 
  ShieldAlert, 
  Key, 
  RefreshCw 
} from 'lucide-react';

function App() {
  // Query and Execution State
  const [query, setQuery] = useState('');
  const [isRunning, setIsRunning] = useState(false);
  const [activeNode, setActiveNode] = useState('idle'); // idle, orchestrator, search_agent, summarizer_agent, writer_agent, complete
  const [error, setError] = useState(null);
  
  // Keys Config State
  const [showConfig, setShowConfig] = useState(false);
  const [tavilyKey, setTavilyKey] = useState('');
  const [geminiKey, setGeminiKey] = useState('');
  const [anthropicKey, setAnthropicKey] = useState('');
  const [openaiKey] = useState(''); // Reserve for OpenAI if needed

  // Combined state returned from the backend LangGraph
  const [currentState, setCurrentState] = useState({
    query: '',
    status_history: [],
    search_results: null,
    summary_data: null,
    final_report: null,
    current_step: ''
  });

  const timelineEndRef = useRef(null);

  // Auto scroll console timeline to the bottom when new logs arrive
  useEffect(() => {
    if (timelineEndRef.current) {
      timelineEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [currentState?.status_history]);

  // Check if API keys are configured to determine mode
  const hasKeys = tavilyKey || geminiKey || openaiKey || anthropicKey;

  // Preset query handler
  const handlePresetClick = (presetText) => {
    if (isRunning) return;
    setQuery(presetText);
  };

  // Run the Multi-Agent Research System
  const triggerResearch = async (e) => {
    if (e) e.preventDefault();
    if (!query.trim()) return;

    setIsRunning(true);
    setError(null);
    setActiveNode('orchestrator');
    
    // Reset previous execution stats
    setCurrentState({
      query: query,
      status_history: [],
      search_results: null,
      summary_data: null,
      final_report: null,
      current_step: 'orchestrator'
    });

    try {
      // POST request with body to stream SSE
      const response = await fetch('http://localhost:8000/api/research', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: query,
          tavily_key: tavilyKey,
          gemini_key: geminiKey,
          openai_key: openaiKey,
          anthropic_key: anthropicKey
        }),
      });

      if (!response.ok) {
        throw new Error(`Server connection failed: ${response.statusText}`);
      }

      // Read SSE stream
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        buffer = lines.pop() || ''; // Keep partial line in buffer

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const jsonStr = line.slice(6).trim();
            if (!jsonStr) continue;

            try {
              const parsed = JSON.parse(jsonStr);
              
              if (parsed.event === 'start') {
                setCurrentState(parsed.state);
                setActiveNode('orchestrator');
              } else if (parsed.event === 'update') {
                setCurrentState(parsed.state);
                setActiveNode(parsed.node);
              } else if (parsed.event === 'complete') {
                setIsRunning(false);
                setActiveNode('complete');
              } else if (parsed.event === 'error') {
                setError(parsed.message);
                setIsRunning(false);
              }
            } catch (err) {
              console.error('SSE JSON parse error:', err);
            }
          }
        }
      }
    } catch (err) {
      console.error('Workflow error:', err);
      setError(err.message || 'An unexpected error occurred during execution.');
      setIsRunning(false);
      setActiveNode('idle');
    }
  };

  // Helper function to format timestamps nicely
  const formatTime = (timestamp) => {
    if (!timestamp) return '';
    const date = new Date(timestamp * 1000);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  };

  // Markdown Custom Parser & Visualizer
  const renderMarkdown = (md) => {
    if (!md) return { __html: '' };
    
    let html = md;
    
    // HTML Escaping to prevent injection bugs
    html = html
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
      
    // Citations styling - convert [1], [2] to interactive glow marks
    html = html.replace(/\[(\d+)\]/g, '<span class="citation-ref" title="Source link below">[$1]</span>');
    
    // Headers formatting
    html = html.replace(/^# (.*?)$/gm, '<h1>$1</h1>');
    html = html.replace(/^## (.*?)$/gm, '<h2>$1</h2>');
    html = html.replace(/^### (.*?)$/gm, '<h3>$1</h3>');
    
    // HR breaklines
    html = html.replace(/^---$/gm, '<hr />');
    
    // Bullet points
    html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    html = html.replace(/^\- (.*?)$/gm, '<li>$1</li>');
    html = html.replace(/(<li>.*?<\/li>)+/gs, (match) => `<ul>${match}</ul>`);
    
    // Block quotes
    html = html.replace(/^> (.*?)$/gm, '<blockquote><p>$1</p></blockquote>');
    
    // Inline code blocks
    html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
    
    // Multi-line code pre-formatting
    html = html.replace(/```(\w*)\n([\s\S]*?)```/g, '<pre><code class="language-$1">$2</code></pre>');
    
    // Basic paragraphs wrapping
    html = html.replace(/\n\n([^<].*?)\n\n/g, '\n\n<p>$1</p>\n\n');
    
    // Remaining newlines to linebreaks
    html = html.replace(/\n/g, '<br />');
    
    return { __html: html };
  };

  // Action hook - Download Report as Markdown file
  const downloadReportFile = () => {
    if (!currentState?.final_report) return;
    const element = document.createElement('a');
    const file = new Blob([currentState.final_report], { type: 'text/markdown' });
    element.href = URL.createObjectURL(file);
    element.download = `${query.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-research-report.md`;
    document.body.appendChild(element);
    element.click();
    document.body.removeChild(element);
  };

  // Action hook - Copy report string to user clipboard
  const copyReportContent = () => {
    if (!currentState?.final_report) return;
    navigator.clipboard.writeText(currentState.final_report);
    alert('Full research report copied to clipboard in markdown format!');
  };

  return (
    <>
      {/* 1. Header Hero Panel */}
      <header className="panel header-banner">
        <div>
          <h1>Aegis Research Portal</h1>
          <p>
            An autonomous multi-agent research compiler powered by 
            <strong> LangGraph</strong>. Deconstruct queries, crawl raw web indices, 
            synthesize structured models, and compile scholarly documentation dynamically.
          </p>
        </div>

        {/* Dynamic Skills used badge display */}
        <div className="skills-container">
          <span className="skill-badge" title="LangGraph state graph engine">LangGraph</span>
          <span className="skill-badge" title="Cooperative 3-agent orchestration architecture">Multi-Agent Systems</span>
          <span className="skill-badge" title="Tavily, Gemini, and OpenAI integrations">LLM APIs</span>
          <span className="skill-badge" title="Stateful loops and conditional router nodes">Agentic AI</span>
          <span className="skill-badge" title="Citing verified live web resources">RAG</span>
        </div>
      </header>

      {/* 2. Configuration card panel */}
      <section className="panel config-card">
        <div className="config-header" onClick={() => setShowConfig(!showConfig)}>
          <h3 style={{ margin: 0, fontSize: '1rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Key size={18} className="text-orchestrator" style={{ color: 'var(--color-orchestrator)' }} />
            API Credentials Configuration
          </h3>
          <button className="config-toggle-btn">
            {showConfig ? 'Collapse Options' : 'Configure Custom APIs'}
            {showConfig ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>
        </div>

        {showConfig && (
          <div className="config-grid">
            <div className="input-group">
              <label htmlFor="tavily-key">Tavily API Key (Search Agent)</label>
              <input 
                id="tavily-key"
                type="password" 
                className="input-field" 
                placeholder="tvly-..."
                value={tavilyKey}
                onChange={(e) => setTavilyKey(e.target.value)}
              />
            </div>
            <div className="input-group">
              <label htmlFor="gemini-key">Gemini API Key (LLM Synthesis)</label>
              <input 
                id="gemini-key"
                type="password" 
                className="input-field" 
                placeholder="AIzaSy..."
                value={geminiKey}
                onChange={(e) => setGeminiKey(e.target.value)}
              />
            </div>
            <div className="input-group">
              <label htmlFor="anthropic-key">Anthropic Claude Key (Structured Agent)</label>
              <input 
                id="anthropic-key"
                type="password" 
                className="input-field" 
                placeholder="sk-ant-..."
                value={anthropicKey}
                onChange={(e) => setAnthropicKey(e.target.value)}
              />
            </div>
            <div className="input-group">
              <label htmlFor="mode-key">Execution Fallbacks</label>
              <div className="input-field" style={{ background: 'rgba(255,255,255,0.02)', borderStyle: 'dashed', cursor: 'default' }}>
                {hasKeys ? 'Custom Web Integrations' : 'Simulation Engine Active'}
              </div>
            </div>
          </div>
        )}

        {!hasKeys && (
          <div className="demo-banner">
            <Sparkles size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
            <div>
              <strong>Zero-Config Playground Mode:</strong> No external keys are entered. 
              The system will deploy a highly-responsive high-fidelity mock graph showing the exact 
              nodes, transitions, and state logging details!
            </div>
          </div>
        )}
      </section>

      {/* 3. Query search console box */}
      <section className="panel">
        <form onSubmit={triggerResearch} className="query-box">
          <div className="search-input-wrapper">
            <input 
              type="text" 
              className="search-input" 
              placeholder="What complex topic would you like researched? (e.g., Room-temperature superconductivity)"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              disabled={isRunning}
            />
            <button 
              type="submit" 
              className="search-btn" 
              disabled={isRunning || !query.trim()}
            >
              {isRunning ? (
                <>
                  <RefreshCw size={18} className="animate-spin" style={{ animation: 'spin 1s linear infinite' }} />
                  Compiling...
                </>
              ) : (
                <>
                  <Search size={18} />
                  Research
                </>
              )}
            </button>
          </div>

          <div className="presets-container">
            <span className="presets-label">Popular Research Queries:</span>
            <div className="presets-list">
              <button 
                type="button"
                className="preset-chip"
                onClick={() => handlePresetClick('Best practices for multi-agent system state management')}
                disabled={isRunning}
              >
                Multi-Agent State Management
              </button>
              <button 
                type="button"
                className="preset-chip"
                onClick={() => handlePresetClick('The impact of quantum computing on modern RSA encryption')}
                disabled={isRunning}
              >
                Quantum Cryptography Impacts
              </button>
              <button 
                type="button"
                className="preset-chip"
                onClick={() => handlePresetClick('Recent breakthroughs in room-temperature superconductivity')}
                disabled={isRunning}
              >
                Superconductivity Advancements
              </button>
              <button 
                type="button"
                className="preset-chip"
                onClick={() => handlePresetClick('Comparative analysis of PyTorch 2.0 vs JAX for deep learning')}
                disabled={isRunning}
              >
                PyTorch vs JAX
              </button>
            </div>
          </div>
        </form>
      </section>

      {/* 4. Split Dashboard Grid */}
      <div className="app-grid">
        {/* Left Column: Visual Node Graph & Terminal History Log */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          
          {/* A. Graph Visualizer panel */}
          <div className="panel" style={{ position: 'relative' }}>
            <h3 style={{ fontSize: '1.1rem', margin: 0, marginBottom: '20px' }}>LangGraph StateGraph Nodes</h3>
            
            <div className="graph-container">
              {/* Dynamic Connecting Lines Layer */}
              <svg className="graph-svg-layer">
                {/* Orchestrator to Search line */}
                <line x1="50%" y1="75" x2="50%" y2="145" className="graph-line" />
                {activeNode === 'search_agent' && (
                  <line x1="50%" y1="75" x2="50%" y2="145" className="graph-line-active" style={{ stroke: 'var(--color-search)' }} />
                )}

                {/* Search to Summarizer line */}
                <line x1="50%" y1="210" x2="50%" y2="280" className="graph-line" />
                {activeNode === 'summarizer_agent' && (
                  <line x1="50%" y1="210" x2="50%" y2="280" className="graph-line-active" style={{ stroke: 'var(--color-summarizer)' }} />
                )}

                {/* Summarizer to Writer line */}
                <line x1="50%" y1="345" x2="50%" y2="415" className="graph-line" />
                {activeNode === 'writer_agent' && (
                  <line x1="50%" y1="345" x2="50%" y2="415" className="graph-line-active" style={{ stroke: 'var(--color-writer)' }} />
                )}
              </svg>

              <div className="nodes-grid">
                
                {/* 1. Orchestrator Node */}
                <div 
                  className={`node-card ${activeNode === 'orchestrator' ? 'node-card-active' : ''}`}
                  style={{ 
                    '--agent-color': 'var(--color-orchestrator)',
                    '--agent-bg': 'var(--color-orchestrator-bg)'
                  }}
                >
                  <div className="node-icon-wrapper">
                    <Brain size={22} />
                  </div>
                  <div className="node-details">
                    <span className="node-name">1. Orchestrator Node</span>
                    <span className="node-status-text">
                      {activeNode === 'orchestrator' ? 'Evaluating state graph routes...' : 'Awaiting start'}
                    </span>
                  </div>
                </div>

                {/* 2. Search Agent Node */}
                <div 
                  className={`node-card ${activeNode === 'search_agent' ? 'node-card-active' : ''}`}
                  style={{ 
                    '--agent-color': 'var(--color-search)',
                    '--agent-bg': 'var(--color-search-bg)'
                  }}
                >
                  <div className="node-icon-wrapper">
                    <Search size={20} />
                  </div>
                  <div className="node-details">
                    <span className="node-name">2. Search Agent</span>
                    <span className="node-status-text">
                      {activeNode === 'search_agent' ? 'Web scraping search index...' : 
                       currentState?.search_results ? `${currentState.search_results.length} sources indexed` : 'Idle'}
                    </span>
                  </div>
                </div>

                {/* 3. Summarizer Agent Node */}
                <div 
                  className={`node-card ${activeNode === 'summarizer_agent' ? 'node-card-active' : ''}`}
                  style={{ 
                    '--agent-color': 'var(--color-summarizer)',
                    '--agent-bg': 'var(--color-summarizer-bg)'
                  }}
                >
                  <div className="node-icon-wrapper">
                    <Cpu size={20} />
                  </div>
                  <div className="node-details">
                    <span className="node-name">3. Summarizer Agent</span>
                    <span className="node-status-text">
                      {activeNode === 'summarizer_agent' ? 'Semantic JSON extraction...' : 
                       currentState?.summary_data ? 'Facts compiled in structured JSON' : 'Idle'}
                    </span>
                  </div>
                </div>

                {/* 4. Writer Agent Node */}
                <div 
                  className={`node-card ${activeNode === 'writer_agent' ? 'node-card-active' : ''}`}
                  style={{ 
                    '--agent-color': 'var(--color-writer)',
                    '--agent-bg': 'var(--color-writer-bg)'
                  }}
                >
                  <div className="node-icon-wrapper">
                    <FileText size={20} />
                  </div>
                  <div className="node-details">
                    <span className="node-name">4. Writer Agent</span>
                    <span className="node-status-text">
                      {activeNode === 'writer_agent' ? 'Compiling thesis & adding citations...' : 
                       currentState?.final_report ? 'Report compilation finished' : 'Idle'}
                    </span>
                  </div>
                </div>

              </div>
            </div>
          </div>

          {/* B. Terminal Logs Panel */}
          <div className="panel timeline-panel">
            <div className="timeline-header">
              <h3>
                <Terminal size={18} className="text-orchestrator" style={{ color: 'var(--color-orchestrator)' }} />
                Orchestration Console Log
              </h3>
              <span className="timeline-count">{currentState?.status_history?.length || 0} Events</span>
            </div>

            <div className="timeline-body">
              {currentState?.status_history?.length === 0 ? (
                <div className="timeline-empty">
                  <Terminal size={32} style={{ opacity: 0.3 }} />
                  <span>Awaiting execution logs. Input a search query above.</span>
                </div>
              ) : (
                currentState.status_history.map((log, i) => (
                  <div className="log-entry" key={i}>
                    <div className="log-meta">
                      <span className="log-time">[{formatTime(log.timestamp)}]</span>
                      <span className={`log-badge log-badge-${log.agent.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`}>
                        {log.agent}
                      </span>
                    </div>
                    <div className="log-message">{log.message}</div>
                  </div>
                ))
              )}
              {isRunning && (
                <div className="log-entry" style={{ border: 'none' }}>
                  <div className="log-message" style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--color-text-dim)' }}>
                    <RefreshCw size={14} className="animate-spin" style={{ animation: 'spin 1s linear infinite' }} />
                    Agent orchestrating state updates...
                  </div>
                </div>
              )}
              <div ref={timelineEndRef} />
            </div>
          </div>

        </div>

        {/* Right Column: Research Report Output Viewer */}
        <div className="panel report-panel">
          {error && (
            <div style={{ background: 'rgba(239, 68, 68, 0.08)', border: '1px solid rgba(239, 68, 68, 0.25)', borderRadius: '12px', padding: '16px', color: '#f87171', display: 'flex', gap: '12px', alignItems: 'flex-start' }}>
              <ShieldAlert size={20} style={{ flexShrink: 0, marginTop: '2px' }} />
              <div>
                <strong style={{ display: 'block', marginBottom: '4px', color: '#fca5a5' }}>Execution Error</strong>
                {error}
              </div>
            </div>
          )}

          {!currentState?.final_report ? (
            <div className="empty-state-welcome">
              <div className="welcome-icon-box">
                <Sparkles size={28} />
              </div>
              <h3>Scholarly Compiler Engine</h3>
              <p>
                Enter a technical search query to deploy the specialized LangGraph agents. 
                Once the writer agent completes compilation, the fully cross-referenced Markdown thesis will render here.
              </p>
            </div>
          ) : (
            <>
              {/* Report Output Header and Actions */}
              <div className="report-header">
                <div>
                  <h3 style={{ margin: 0, fontSize: '1.25rem' }}>Compiled Research Report</h3>
                  <span style={{ fontSize: '0.8rem', color: 'var(--color-text-dim)' }}>
                    Facts synthesized from {currentState.search_results?.length || 0} sources
                  </span>
                </div>
                <div className="report-actions">
                  <button className="btn-secondary" onClick={copyReportContent}>
                    <Copy size={15} />
                    Copy MD
                  </button>
                  <button className="btn-secondary" onClick={downloadReportFile}>
                    <Download size={15} />
                    Download File
                  </button>
                </div>
              </div>

              {/* Renders beautiful customized markdown */}
              <div className="report-body">
                <div 
                  className="markdown-content" 
                  dangerouslySetInnerHTML={renderMarkdown(currentState.final_report)} 
                />
              </div>
            </>
          )}
        </div>
      </div>

      {/* 5. Footer and copyright details */}
      <footer className="footer-section">
        <span>Aegis Research Portal · Powered by Google Deepmind Antigravity</span>
        <span>LangGraph · Multi-Agent Systems · LLM APIs · Agentic AI · RAG</span>
      </footer>
    </>
  );
}

export default App;
