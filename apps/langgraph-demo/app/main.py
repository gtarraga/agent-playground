import os
from typing import Any, TypedDict

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langfuse import Langfuse, get_client
from langfuse.langchain import CallbackHandler
from langfuse._client.client import LangfuseResourceManager


LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "http://langfuse-web.langfuse.svc.cluster.local:3000")
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_PROMPT_NAME = os.getenv("LANGFUSE_PROMPT_NAME", "langgraph-demo-system")
LANGFUSE_PROMPT_LABEL = os.getenv("LANGFUSE_PROMPT_LABEL", "production")
LANGFUSE_RELEASE = os.getenv("LANGFUSE_RELEASE", "")

DEFAULT_SYSTEM_PROMPT = os.getenv(
    "DEFAULT_SYSTEM_PROMPT",
    "You are a terse assistant for testing LangGraph and Langfuse tracing. Answer clearly.",
)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "dummy")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://opencode.ai/zen/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "minimax-m2.5-free")


app = FastAPI(title="LangGraph Langfuse Demo")


class ChatRequest(BaseModel):
    message: str = Field(..., examples=["Say hello in one sentence"])
    user_id: str = "local-user"
    session_id: str = "local-session"
    model: str | None = None
    base_url: str | None = None
    api_key: str | None = None
    prompt_name: str | None = None
    prompt_label: str | None = None
    environment: str = "default"
    trace_name: str = "langgraph-demo-chat"
    tags: str = "langgraph-demo"
    release: str | None = None
    version: str | None = None
    langfuse_host: str | None = None
    langfuse_public_key: str | None = None
    langfuse_secret_key: str | None = None


class ChatResponse(BaseModel):
    answer: str
    model: str
    base_url: str
    prompt_name: str
    prompt_label: str
    environment: str
    trace_name: str
    tags: list[str]


class GraphState(TypedDict):
    message: str
    answer: str
    system_prompt: str
    model: str
    base_url: str
    api_key: str
    langfuse_prompt: Any | None


def normalize_environment(environment: str) -> str:
    normalized = environment.strip().lower() or "default"
    allowed = set("abcdefghijklmnopqrstuvwxyz0123456789-_")
    if normalized.startswith("langfuse") or any(char not in allowed for char in normalized):
        raise ValueError("Langfuse environment must be lowercase alphanumeric with hyphens/underscores and not start with 'langfuse'")
    return normalized


def parse_tags(tags: str) -> list[str]:
    parsed = [tag.strip() for tag in tags.split(",") if tag.strip()]
    return parsed or ["langgraph-demo"]


def load_system_prompt(prompt_name: str, prompt_label: str, public_key: str | None = None) -> tuple[str, Any | None]:
    try:
        client = get_client(public_key=public_key) if public_key else get_client()
        prompt = client.get_prompt(prompt_name, label=prompt_label)
        return prompt.compile(), prompt
    except Exception as exc:
        print(f"[langgraph-demo] prompt fallback name={prompt_name} label={prompt_label} error={exc}")
        return DEFAULT_SYSTEM_PROMPT, None


def call_model(state: GraphState) -> GraphState:
    llm = ChatOpenAI(
        model=state["model"],
        api_key=state["api_key"],
        base_url=state["base_url"],
        temperature=0.2,
    )
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", state["system_prompt"]),
            ("human", "{message}"),
        ]
    )
    if state["langfuse_prompt"] is not None:
        prompt.metadata = {"langfuse_prompt": state["langfuse_prompt"]}

    result = (prompt | llm).invoke({"message": state["message"]})
    return {**state, "answer": result.content}


graph_builder = StateGraph(GraphState)
graph_builder.add_node("call_model", call_model)
graph_builder.add_edge(START, "call_model")
graph_builder.add_edge("call_model", END)
graph = graph_builder.compile()


@app.get("/", response_class=HTMLResponse)
def index():
    return """
<!doctype html>
<html>
<head>
  <title>LangGraph Demo</title>
  <style>
    body { font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, sans-serif; max-width: 860px; margin: 48px auto; padding: 0 20px; background: #0b1020; color: #e5e7eb; }
    h1 { margin-bottom: 8px; }
    p { color: #9ca3af; }
    label { display: block; margin: 16px 0 6px; color: #cbd5e1; }
    input, textarea { width: 100%; box-sizing: border-box; border: 1px solid #334155; border-radius: 10px; background: #111827; color: #e5e7eb; padding: 12px; font: inherit; }
    textarea { min-height: 120px; }
    button { margin-top: 16px; border: 0; border-radius: 10px; padding: 12px 18px; background: #8b5cf6; color: white; font-weight: 700; cursor: pointer; }
    button:disabled { opacity: 0.6; cursor: wait; }
    pre { white-space: pre-wrap; background: #020617; border: 1px solid #334155; border-radius: 10px; padding: 16px; min-height: 120px; }
    .row { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
  </style>
</head>
<body>
  <h1>LangGraph Demo</h1>
  <p>Send message through LangGraph. Prompt sourced from Langfuse. Trace sent to Langfuse.</p>

  <label>Langfuse Host</label>
  <input id="langfuse_host" placeholder="default from env, e.g. http://langfuse-web.langfuse.svc.cluster.local:3000" />

  <div class="row">
    <div>
      <label>Langfuse Public Key</label>
      <input id="langfuse_public_key" placeholder="default from env, e.g. pk-lf-..." />
    </div>
    <div>
      <label>Langfuse Secret Key</label>
      <input id="langfuse_secret_key" placeholder="default from env, e.g. sk-lf-..." />
    </div>
  </div>

  <label>Langfuse Environment</label>
  <input id="environment" value="default" placeholder="default, dev, staging" />

  <div class="row">
    <div>
      <label>User ID</label>
      <input id="user_id" value="local-user" />
    </div>
    <div>
      <label>Session ID</label>
      <input id="session_id" value="local-session" />
    </div>
  </div>

  <div class="row">
    <div>
      <label>Trace Name</label>
      <input id="trace_name" value="langgraph-demo-chat" />
    </div>
    <div>
      <label>Tags (comma-separated)</label>
      <input id="tags" value="langgraph-demo" />
    </div>
  </div>

  <div class="row">
    <div>
      <label>Prompt Name</label>
      <input id="prompt_name" placeholder="default from env" />
    </div>
    <div>
      <label>Prompt Label</label>
      <input id="prompt_label" placeholder="default from env, e.g. production/dev/latest" />
    </div>
  </div>

  <div class="row">
    <div>
      <label>Release</label>
      <input id="release" placeholder="optional, e.g. git sha or deploy id" />
    </div>
    <div>
      <label>Version</label>
      <input id="version" placeholder="optional app version metadata" />
    </div>
  </div>

  <label>Message</label>
  <textarea id="message">Say hello in one sentence.</textarea>

  <div class="row">
    <div>
      <label>Base URL</label>
      <input id="base_url" placeholder="default from env" />
    </div>
    <div>
      <label>Model</label>
      <input id="model" placeholder="default from env" />
    </div>
  </div>

  <button id="send">Send</button>

  <h2>Response</h2>
  <pre id="output">Idle.</pre>

<script>
const button = document.getElementById('send');
const output = document.getElementById('output');
(async () => {
  try {
    const res = await fetch('/config');
    if (!res.ok) return;
    const cfg = await res.json();
    if (cfg.langfuse_host) document.getElementById('langfuse_host').value = cfg.langfuse_host;
    if (cfg.langfuse_public_key) document.getElementById('langfuse_public_key').value = cfg.langfuse_public_key;
    if (cfg.langfuse_secret_key) document.getElementById('langfuse_secret_key').value = cfg.langfuse_secret_key;
  } catch (_) {}
})();
button.onclick = async () => {
  button.disabled = true;
  output.textContent = 'Thinking...';
  const body = {
    message: document.getElementById('message').value,
    environment: document.getElementById('environment').value.trim().toLowerCase() || 'default',
    user_id: document.getElementById('user_id').value.trim() || 'local-user',
    session_id: document.getElementById('session_id').value.trim() || 'local-session',
    trace_name: document.getElementById('trace_name').value.trim() || 'langgraph-demo-chat',
    tags: document.getElementById('tags').value.trim() || 'langgraph-demo'
  };
  const baseUrl = document.getElementById('base_url').value.trim();
  const model = document.getElementById('model').value.trim();
  const promptName = document.getElementById('prompt_name').value.trim();
  const promptLabel = document.getElementById('prompt_label').value.trim();
  const release = document.getElementById('release').value.trim();
  const version = document.getElementById('version').value.trim();
  const langfuseHost = document.getElementById('langfuse_host').value.trim();
  const langfusePublicKey = document.getElementById('langfuse_public_key').value.trim();
  const langfuseSecretKey = document.getElementById('langfuse_secret_key').value.trim();
  if (baseUrl) body.base_url = baseUrl;
  if (model) body.model = model;
  if (promptName) body.prompt_name = promptName;
  if (promptLabel) body.prompt_label = promptLabel;
  if (release) body.release = release;
  if (version) body.version = version;
  if (langfuseHost) body.langfuse_host = langfuseHost;
  if (langfusePublicKey) body.langfuse_public_key = langfusePublicKey;
  if (langfuseSecretKey) body.langfuse_secret_key = langfuseSecretKey;
  try {
    const res = await fetch('/chat', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
    const text = await res.text();
    output.textContent = res.ok ? JSON.stringify(JSON.parse(text), null, 2) : text;
  } catch (err) {
    output.textContent = String(err);
  } finally {
    button.disabled = false;
  }
};
</script>
</body>
</html>
    """


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/config")
def config():
    return {
        "langfuse_host": LANGFUSE_HOST,
        "langfuse_public_key": LANGFUSE_PUBLIC_KEY,
        "langfuse_secret_key": LANGFUSE_SECRET_KEY,
        "prompt_name": LANGFUSE_PROMPT_NAME,
        "prompt_label": LANGFUSE_PROMPT_LABEL,
        "default_model": OPENAI_MODEL,
        "default_base_url": OPENAI_BASE_URL,
        "default_release": LANGFUSE_RELEASE,
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    prompt_name = request.prompt_name or LANGFUSE_PROMPT_NAME
    prompt_label = request.prompt_label or LANGFUSE_PROMPT_LABEL
    model = request.model or OPENAI_MODEL
    base_url = request.base_url or OPENAI_BASE_URL
    api_key = request.api_key or OPENAI_API_KEY
    langfuse_host = request.langfuse_host or LANGFUSE_HOST
    langfuse_public_key = request.langfuse_public_key or LANGFUSE_PUBLIC_KEY
    langfuse_secret_key = request.langfuse_secret_key or LANGFUSE_SECRET_KEY
    try:
        environment = normalize_environment(request.environment)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    tags = parse_tags(request.tags)
    release = request.release or LANGFUSE_RELEASE or None
    # Langfuse Python SDK keys clients by public key, not environment. Reset before each demo request
    # so requested environment takes effect. Fine for this demo; avoid in concurrent production apps.
    LangfuseResourceManager.reset()
    client = Langfuse(
        public_key=langfuse_public_key or None,
        secret_key=langfuse_secret_key or None,
        base_url=langfuse_host,
        environment=environment,
        release=release,
    )
    system_prompt, langfuse_prompt = load_system_prompt(
        prompt_name,
        prompt_label,
        langfuse_public_key or None,
    )

    handler = CallbackHandler(public_key=langfuse_public_key or None)

    result = graph.invoke(
        {
            "message": request.message,
            "answer": "",
            "system_prompt": system_prompt,
            "model": model,
            "base_url": base_url,
            "api_key": api_key,
            "langfuse_prompt": langfuse_prompt,
        },
        config={
            "callbacks": [handler],
            "metadata": {
                "langfuse_user_id": request.user_id,
                "langfuse_session_id": request.session_id,
                "langfuse_trace_name": request.trace_name,
                "langfuse_tags": tags,
                "prompt_name": prompt_name,
                "prompt_label": prompt_label,
                "base_url": base_url,
                "release": release,
                "version": request.version,
                "environment": environment,
            },
        },
    )
    client.flush()

    return ChatResponse(
        answer=result["answer"],
        model=model,
        base_url=base_url,
        prompt_name=prompt_name,
        prompt_label=prompt_label,
        environment=environment,
        trace_name=request.trace_name,
        tags=tags,
    )
