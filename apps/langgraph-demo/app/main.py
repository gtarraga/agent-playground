import os
from typing import TypedDict

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langfuse import Langfuse
from langfuse.callback import CallbackHandler


LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "http://langfuse-web.langfuse.svc.cluster.local:3000")
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_PROMPT_NAME = os.getenv("LANGFUSE_PROMPT_NAME", "langgraph-demo-system")
LANGFUSE_PROMPT_LABEL = os.getenv("LANGFUSE_PROMPT_LABEL", "production")

DEFAULT_SYSTEM_PROMPT = os.getenv(
    "DEFAULT_SYSTEM_PROMPT",
    "You are a terse assistant for testing LangGraph and Langfuse tracing. Answer clearly.",
)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "dummy")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://opencode.ai/zen/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "minimax-m2.5-free")


app = FastAPI(title="LangGraph Langfuse Demo")
langfuse = Langfuse(
    public_key=LANGFUSE_PUBLIC_KEY or None,
    secret_key=LANGFUSE_SECRET_KEY or None,
    host=LANGFUSE_HOST,
)


class ChatRequest(BaseModel):
    message: str = Field(..., examples=["Say hello in one sentence"])
    user_id: str = "local-user"
    session_id: str = "local-session"
    model: str | None = None
    base_url: str | None = None
    api_key: str | None = None
    prompt_name: str | None = None
    prompt_label: str | None = None


class ChatResponse(BaseModel):
    answer: str
    model: str
    base_url: str
    prompt_name: str


class GraphState(TypedDict):
    message: str
    answer: str
    system_prompt: str
    model: str
    base_url: str
    api_key: str


def load_system_prompt(prompt_name: str, prompt_label: str) -> str:
    try:
        prompt = langfuse.get_prompt(prompt_name, label=prompt_label)
        return prompt.compile()
    except Exception as exc:
        print(f"[langgraph-demo] prompt fallback name={prompt_name} label={prompt_label} error={exc}")
        return DEFAULT_SYSTEM_PROMPT


def call_model(state: GraphState) -> GraphState:
    llm = ChatOpenAI(
        model=state["model"],
        api_key=state["api_key"],
        base_url=state["base_url"],
        temperature=0.2,
    )
    result = llm.invoke(
        [
            SystemMessage(content=state["system_prompt"]),
            HumanMessage(content=state["message"]),
        ]
    )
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
button.onclick = async () => {
  button.disabled = true;
  output.textContent = 'Thinking...';
  const body = { message: document.getElementById('message').value };
  const baseUrl = document.getElementById('base_url').value.trim();
  const model = document.getElementById('model').value.trim();
  if (baseUrl) body.base_url = baseUrl;
  if (model) body.model = model;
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
        "prompt_name": LANGFUSE_PROMPT_NAME,
        "prompt_label": LANGFUSE_PROMPT_LABEL,
        "default_model": OPENAI_MODEL,
        "default_base_url": OPENAI_BASE_URL,
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    prompt_name = request.prompt_name or LANGFUSE_PROMPT_NAME
    prompt_label = request.prompt_label or LANGFUSE_PROMPT_LABEL
    model = request.model or OPENAI_MODEL
    base_url = request.base_url or OPENAI_BASE_URL
    api_key = request.api_key or OPENAI_API_KEY
    system_prompt = load_system_prompt(prompt_name, prompt_label)

    handler = CallbackHandler(
        public_key=LANGFUSE_PUBLIC_KEY or None,
        secret_key=LANGFUSE_SECRET_KEY or None,
        host=LANGFUSE_HOST,
        user_id=request.user_id,
        session_id=request.session_id,
        tags=["langgraph-demo"],
        metadata={"prompt_name": prompt_name, "prompt_label": prompt_label, "base_url": base_url},
    )

    result = graph.invoke(
        {
            "message": request.message,
            "answer": "",
            "system_prompt": system_prompt,
            "model": model,
            "base_url": base_url,
            "api_key": api_key,
        },
        config={"callbacks": [handler]},
    )
    langfuse.flush()

    return ChatResponse(
        answer=result["answer"],
        model=model,
        base_url=base_url,
        prompt_name=prompt_name,
    )
