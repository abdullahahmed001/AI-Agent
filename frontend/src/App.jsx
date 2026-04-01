import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request(path, token, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed with ${response.status}`);
  }
  return response.json();
}

function AuthView({ mode, setMode, form, setForm, onSubmit, loading, error }) {
  return (
    <main className="auth-shell">
      <section className="auth-card panel">
        <span className="eyebrow">Secure Access</span>
        <h1>Sign in to your agent workspace</h1>
        <p>Each user now has isolated sessions, chat history, and workflow runs.</p>
        {error ? <div className="alert">{error}</div> : null}
        <form className="stack" onSubmit={onSubmit}>
          <input
            className="text-input"
            placeholder="Username"
            value={form.username}
            onChange={(e) => setForm((current) => ({ ...current, username: e.target.value }))}
          />
          <input
            className="text-input"
            type="password"
            placeholder="Password"
            value={form.password}
            onChange={(e) => setForm((current) => ({ ...current, password: e.target.value }))}
          />
          <button type="submit" disabled={loading}>
            {loading ? "Working..." : mode === "login" ? "Sign In" : "Create Account"}
          </button>
        </form>
        <button className="link-button" onClick={() => setMode(mode === "login" ? "register" : "login")}>
          {mode === "login" ? "Need an account? Register" : "Already have an account? Sign in"}
        </button>
      </section>
    </main>
  );
}

function SessionList({ sessions, activeSessionId, onSelect, onCreate, user, onLogout }) {
  return (
    <aside className="sidebar panel">
      <div className="sidebar__top">
        <div>
          <span className="eyebrow">Sessions</span>
          <h2>{user}</h2>
        </div>
        <button onClick={onCreate}>New</button>
      </div>
      <div className="session-list">
        {sessions.map((session) => (
          <button
            key={session.id}
            className={`session-item ${session.id === activeSessionId ? "session-item--active" : ""}`}
            onClick={() => onSelect(session.id)}
          >
            <strong>{session.title}</strong>
            <span>{session.workflow_run_count} workflows</span>
          </button>
        ))}
      </div>
      <button className="secondary" onClick={onLogout}>Logout</button>
    </aside>
  );
}

function ChatPanel({ chatMessage, setChatMessage, chatHistory, onSubmit, loading }) {
  return (
    <section className="panel stack">
      <div className="panel-header">
        <div>
          <span className="eyebrow">Chat</span>
          <h2>Conversation</h2>
        </div>
      </div>
      <div className="chat-log">
        {chatHistory.length ? (
          chatHistory.map((message, index) => (
            <article key={`${message.role}-${index}`} className={`message message--${message.role}`}>
              <span className="message__role">{message.role}</span>
              <p>{message.content}</p>
            </article>
          ))
        ) : (
          <div className="empty-state">No messages yet.</div>
        )}
      </div>
      <form className="stack" onSubmit={onSubmit}>
        <textarea value={chatMessage} onChange={(e) => setChatMessage(e.target.value)} rows="4" />
        <button type="submit" disabled={loading}>{loading ? "Running..." : "Send Message"}</button>
      </form>
    </section>
  );
}

function WorkflowPanel({ goal, setGoal, workflowResult, onRun, onStream, loading, streamStages }) {
  return (
    <section className="panel stack">
      <div className="panel-header">
        <div>
          <span className="eyebrow">Workflow</span>
          <h2>Planner, researcher, executor</h2>
        </div>
      </div>
      <form className="stack" onSubmit={onRun}>
        <textarea value={goal} onChange={(e) => setGoal(e.target.value)} rows="5" />
        <div className="button-row">
          <button type="submit" disabled={loading === "workflow"}>
            {loading === "workflow" ? "Running..." : "Run Workflow"}
          </button>
          <button type="button" className="secondary" onClick={onStream} disabled={loading === "stream"}>
            {loading === "stream" ? "Streaming..." : "Stream Workflow"}
          </button>
        </div>
      </form>
      <div className="results-grid">
        <section className="result-card">
          <h3>Planner</h3>
          <pre className="output">{workflowResult?.plan || "Planner output will appear here."}</pre>
        </section>
        <section className="result-card">
          <h3>Researcher</h3>
          <pre className="output">{workflowResult?.research || "Researcher output will appear here."}</pre>
        </section>
        <section className="result-card">
          <h3>Executor</h3>
          <pre className="output">{workflowResult?.execution || "Executor output will appear here."}</pre>
        </section>
      </div>
      <section className="result-card">
        <h3>Live stage feed</h3>
        <pre className="output output--large">
          {streamStages.length
            ? streamStages.map((item) => `${item.stage.toUpperCase()}\n${item.content}`).join("\n\n")
            : "Streaming stage output will appear here."}
        </pre>
      </section>
    </section>
  );
}

function SavedRuns({ runs }) {
  return (
    <section className="panel stack">
      <div className="panel-header">
        <div>
          <span className="eyebrow">Workflow History</span>
          <h2>Saved runs</h2>
        </div>
      </div>
      <div className="runs-list">
        {runs.length ? runs.map((run) => (
          <article key={run.id} className="run-card">
            <strong>{run.goal}</strong>
            <span>{new Date(run.created_at).toLocaleString()}</span>
            <pre className="output">{run.rendered}</pre>
          </article>
        )) : <div className="empty-state">No workflow runs saved for this session.</div>}
      </div>
    </section>
  );
}

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem("agent_token") || "");
  const [user, setUser] = useState(() => localStorage.getItem("agent_user") || "");
  const [authMode, setAuthMode] = useState("login");
  const [authForm, setAuthForm] = useState({ username: "", password: "" });
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState("");
  const [chatHistory, setChatHistory] = useState([]);
  const [workflowRuns, setWorkflowRuns] = useState([]);
  const [chatMessage, setChatMessage] = useState("Help me outline positioning for a developer tools startup.");
  const [goal, setGoal] = useState("Create a launch plan for a new B2B AI analytics product.");
  const [workflowResult, setWorkflowResult] = useState(null);
  const [streamStages, setStreamStages] = useState([]);
  const [loading, setLoading] = useState("");
  const [error, setError] = useState("");

  async function loadSessions(preferredId, activeToken = token) {
    const data = await request("/sessions", activeToken);
    setSessions(data);
    const nextId = preferredId || activeSessionId || data[0]?.id || "";
    if (nextId) {
      await loadSessionDetail(nextId, activeToken);
    } else {
      setActiveSessionId("");
      setChatHistory([]);
      setWorkflowRuns([]);
    }
  }

  async function loadSessionDetail(sessionId, activeToken = token) {
    const detail = await request(`/sessions/${sessionId}`, activeToken);
    setActiveSessionId(detail.id);
    setChatHistory(detail.history);
    setWorkflowRuns(detail.workflow_runs);
  }

  useEffect(() => {
    if (!token) {
      return;
    }
    request("/auth/me", token)
      .then((profile) => {
        setUser(profile.username);
        return loadSessions(undefined, token);
      })
      .catch((err) => {
        setError(err.message);
        handleLogout();
      });
  }, [token]);

  function handleLogout() {
    localStorage.removeItem("agent_token");
    localStorage.removeItem("agent_user");
    setToken("");
    setUser("");
    setSessions([]);
    setActiveSessionId("");
    setChatHistory([]);
    setWorkflowRuns([]);
    setWorkflowResult(null);
    setStreamStages([]);
  }

  async function handleAuthSubmit(event) {
    event.preventDefault();
    setLoading("auth");
    setError("");
    try {
      const path = authMode === "login" ? "/auth/login" : "/auth/register";
      const result = await request(path, "", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(authForm),
      });
      localStorage.setItem("agent_token", result.access_token);
      localStorage.setItem("agent_user", result.username);
      setToken(result.access_token);
      setUser(result.username);
      setAuthForm({ username: "", password: "" });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading("");
    }
  }

  async function handleCreateSession() {
    setError("");
    try {
      const detail = await request("/sessions", token, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: "New Session" }),
      });
      await loadSessions(detail.id);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleSelectSession(sessionId) {
    setError("");
    try {
      await loadSessionDetail(sessionId);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleChatSubmit(event) {
    event.preventDefault();
    setLoading("chat");
    setError("");
    try {
      const result = await request("/chat", token, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: chatMessage, history: chatHistory, session_id: activeSessionId || null }),
      });
      setActiveSessionId(result.session_id);
      setChatHistory(result.history);
      setChatMessage("");
      await loadSessions(result.session_id);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading("");
    }
  }

  async function handleWorkflowSubmit(event) {
    event.preventDefault();
    setLoading("workflow");
    setError("");
    try {
      const result = await request("/workflow", token, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ goal, history: chatHistory, session_id: activeSessionId || null }),
      });
      setWorkflowResult(result);
      setActiveSessionId(result.session_id);
      await loadSessions(result.session_id);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading("");
    }
  }

  function handleStreamWorkflow() {
    setLoading("stream");
    setError("");
    setStreamStages([]);
    let resolvedSessionId = activeSessionId;
    const params = new URLSearchParams({ goal });
    if (activeSessionId) {
      params.set("session_id", activeSessionId);
    }
    params.set("access_token", token);
    const eventSource = new EventSource(`${API_BASE}/workflow/stream?${params.toString()}`);

    eventSource.addEventListener("stage", (event) => {
      const payload = JSON.parse(event.data);
      setStreamStages((current) => [...current, payload]);
    });

    eventSource.addEventListener("session", (event) => {
      const payload = JSON.parse(event.data);
      resolvedSessionId = payload.session_id;
      setActiveSessionId(payload.session_id);
    });

    eventSource.addEventListener("done", async () => {
      setLoading("");
      eventSource.close();
      try {
        await loadSessions(resolvedSessionId);
      } catch (err) {
        setError(err.message);
      }
    });

    eventSource.onerror = () => {
      setError("Streaming failed. Confirm the FastAPI server is running.");
      setLoading("");
      eventSource.close();
    };
  }

  if (!token) {
    return (
      <AuthView
        mode={authMode}
        setMode={setAuthMode}
        form={authForm}
        setForm={setAuthForm}
        onSubmit={handleAuthSubmit}
        loading={loading === "auth"}
        error={error}
      />
    );
  }

  return (
    <main className="app-shell">
      <SessionList
        sessions={sessions}
        activeSessionId={activeSessionId}
        onSelect={handleSelectSession}
        onCreate={handleCreateSession}
        user={user}
        onLogout={handleLogout}
      />
      <section className="workspace">
        <section className="hero panel">
          <span className="eyebrow">Authenticated Workspace</span>
          <h1>Private agent sessions scoped to {user}.</h1>
          <p>Each account now has isolated chat history and workflow runs.</p>
        </section>
        {error ? <div className="alert">{error}</div> : null}
        <div className="workspace-grid">
          <ChatPanel
            chatMessage={chatMessage}
            setChatMessage={setChatMessage}
            chatHistory={chatHistory}
            onSubmit={handleChatSubmit}
            loading={loading === "chat"}
          />
          <WorkflowPanel
            goal={goal}
            setGoal={setGoal}
            workflowResult={workflowResult}
            onRun={handleWorkflowSubmit}
            onStream={handleStreamWorkflow}
            loading={loading}
            streamStages={streamStages}
          />
        </div>
        <SavedRuns runs={workflowRuns} />
      </section>
    </main>
  );
}
