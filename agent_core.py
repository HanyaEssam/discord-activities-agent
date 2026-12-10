
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import requests
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from sentence_transformers import SentenceTransformer

#  settings (same values as the notebook)
ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
CHUNKS_FILE = DATA_DIR / "chunks.jsonl"
CHROMA_DIR = DATA_DIR / "chroma"

EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
QUERY_PREFIX = "Represent this sentence for searching relevant passages: " if "bge" in EMBED_MODEL else ""
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-3.8-flash")
BACKUP_MODELS = ["gemini-3.7-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash"]

RELEVANCE_THRESHOLD = 0.65
SHORT_PARENT_CHARS = 400
MAX_SECTION_CHARS = 6000
DEFAULT_TZ = "Africa/Cairo"

if not CHUNKS_FILE.exists() or not CHROMA_DIR.exists():
    raise FileNotFoundError("data/chunks.jsonl or data/chroma is missing. Run discord_rag_agent.ipynb once to build them.")

# models and stores
embedder = SentenceTransformer(EMBED_MODEL)
clip = SentenceTransformer("clip-ViT-B-32")


class TextEmbeddings(Embeddings):
    """bge-small: queries get the instruction prefix, documents don't."""

    def embed_documents(self, texts):
        return embedder.encode(texts, normalize_embeddings=True).tolist()

    def embed_query(self, text):
        return embedder.encode(QUERY_PREFIX + text, normalize_embeddings=True).tolist()


class CLIPTextEmbeddings(Embeddings):
    """CLIP's text encoder (77-token limit, so only the first 40 words)."""

    def embed_documents(self, texts):
        return clip.encode([" ".join(t.split()[:40]) for t in texts], normalize_embeddings=True).tolist()

    def embed_query(self, text):
        return self.embed_documents([text])[0]


chunks = [json.loads(line) for line in open(CHUNKS_FILE, encoding="utf-8")]
SECTIONS = {}
for c in chunks:
    SECTIONS.setdefault((c["metadata"]["source"], c["metadata"]["section"]), []).append(c)

vectorstore = Chroma(collection_name="discord_docs", embedding_function=TextEmbeddings(),
                     persist_directory=str(CHROMA_DIR))
image_store = Chroma(collection_name="discord_images", embedding_function=CLIPTextEmbeddings(),
                     persist_directory=str(CHROMA_DIR))
if vectorstore._collection.count() == 0:
    raise RuntimeError("The Chroma collection 'discord_docs' is empty. Run discord_rag_agent.ipynb once to build it.")

#  retrieval 

def section_text(key):
    parts = [c["text"] for c in SECTIONS[key]]
    return parts[0] + "".join("\n" + p.split("\n", 1)[1] for p in parts[1:])


def expand(key):
    """The full section. If it is only a short intro, its subsections are added too."""
    text = section_text(key)
    body = text.split("\n", 1)[1] if "\n" in text else ""
    children = [k for k in SECTIONS if k[0] == key[0] and k[1].startswith(key[1] + " > ")]
    added = []
    if children and len(body) < SHORT_PARENT_CHARS:
        for child in children:
            if len(text) > MAX_SECTION_CHARS:
                break
            text += "\n\n" + section_text(child)
            added.append(child)
    return text, added


def retrieve(query, k=4):
    hits, seen = [], set()
    for doc, distance in vectorstore.similarity_search_with_score(query, k=k * 3):
        key = (doc.metadata["source"], doc.metadata["section"])
        if key in seen:
            continue
        text, added = expand(key)
        seen.update([key] + added)
        pictures = [p for k2 in [key] + added for c in SECTIONS[k2] for p in c["metadata"]["images"].split(",") if p]
        hits.append({"similarity": round(1 - distance, 3),
                     "page": key[0].split("/")[-1],
                     "section": key[1],
                     "url": doc.metadata["url"],
                     "images": list(dict.fromkeys(pictures)),
                     "text": text})
        if len(hits) == k:
            break
    return hits


def format_context(hits):
    return "\n\n---\n\n".join(f"Source: {h['url']}\n{h['text']}" for h in hits)


def section_images(hits):
    return list(dict.fromkeys(p for h in hits for p in h["images"]))


def rank_images(query, paths, k=2):
    if not paths:
        return []
    stored = image_store._collection.get(ids=paths, include=["embeddings", "metadatas"])
    if not stored["ids"]:
        return []
    question = np.array(CLIPTextEmbeddings().embed_query(query))
    scores = np.array(stored["embeddings"]) @ question
    order = np.argsort(-scores)[:k]
    return [{"similarity": round(float(scores[i]), 3), **stored["metadatas"][i]} for i in order]

# live Discord status 
STATUS_URLS = ("https://discordstatus.com/api/v2/summary.json",               # Discord's public status page
               "https://srhpyqt94yxb.statuspage.io/api/v2/summary.json")      # same page, Statuspage address


def fetch_discord_status():
    """Raw summary from Discord's public status page (Atlassian Statuspage API v2, no key needed)."""
    error = None
    for url in STATUS_URLS:
        try:
            response = requests.get(url, timeout=8)
            response.raise_for_status()
            return response.json()
        except Exception as e:                     # try the next address
            error = e
    raise ConnectionError(f"Discord's status page did not respond ({error})")


def summarize_status(data):
    status = data["status"]
    components = [c for c in data.get("components", []) if not c.get("group")]
    problems = [c for c in components if c.get("status") != "operational"]
    lines = [f"Overall: {status['description']} (indicator: {status['indicator']})",
             f"Status page last updated: {data.get('page', {}).get('updated_at', 'unknown')}",
             f"Components: {len(components) - len(problems)} of {len(components)} operational"]
    lines += [f"- {c['name']}: {c['status'].replace('_', ' ')}" for c in problems]
    for incident in data.get("incidents", []):
        latest = (incident.get("incident_updates") or [{}])[0]
        lines.append(f"Active incident: {incident['name']} (status: {incident.get('status')}, impact: "
                     f"{incident.get('impact')}). Latest update: {latest.get('body', '')[:300]} {incident.get('shortlink', '')}")
    for maintenance in data.get("scheduled_maintenances", []):
        lines.append(f"Scheduled maintenance: {maintenance['name']} ({maintenance.get('status')}), "
                     f"from {maintenance.get('scheduled_for')} to {maintenance.get('scheduled_until')}")
    lines.append("Source: https://discordstatus.com")
    return "\n".join(lines)

#  tools

@tool
def search_discord_docs(query: str) -> str:
    """Search the official Discord developer docs: the Activities guides (Embedded App SDK, local development,
    networking and the Discord proxy, URL mappings, CSP, multiplayer, mobile, layout, assets) and the Tutorials
    (linked roles, user-installable apps, hosting on Cloudflare Workers, community invites).
    Use it for ANY question about building Discord Activities or following these tutorials.
    `query` must be a standalone search query: rewrite follow-up questions using the conversation
    (e.g. "that tutorial" -> "linked roles tutorial")."""
    hits = retrieve(query, k=4)
    best = hits[0]["similarity"] if hits else 0.0
    warning = ""
    if best < RELEVANCE_THRESHOLD:
        warning = (f"NOTE: the best match has a low similarity ({best}), so these docs may not cover this "
                   "question. Use the context only if it really answers it; otherwise say the docs don't cover it.\n\n")
    context = warning + format_context(hits)
    if best >= RELEVANCE_THRESHOLD:
        pictures = rank_images(query, section_images(hits), k=2)
        if pictures:
            context += "\n\nImages from these sections (include them as Markdown images if they help the answer):\n" + "\n".join(
                f"- ![{p['alt']}]({p['image_url']}) from {p['url']}" for p in pictures)
    return context


@tool
def get_time(timezone: str = DEFAULT_TZ) -> str:
    """Get the current date and time. Use it whenever the answer depends on today's date or the current time.
    `timezone` is an IANA name like 'Africa/Cairo', 'Europe/London' or 'UTC'."""
    try:
        now = datetime.now(ZoneInfo(timezone))
    except Exception:
        return f"Unknown timezone '{timezone}'. Use an IANA name like 'Africa/Cairo' or 'UTC'."
    return now.strftime(f"%A %d %B %Y, %H:%M:%S ({timezone})")


@tool
def get_discord_status() -> str:
    """Get Discord's LIVE service status from its official public status page (discordstatus.com): overall
    status, components with problems, active incidents and scheduled maintenance.
    Use it when the user asks whether Discord, its API, gateway, voice or Activities are down, slow or having
    issues right now. It is live data, not documentation."""
    try:
        return summarize_status(fetch_discord_status())
    except Exception as e:
        return f"Could not get Discord's live status: {e}. Tell the user to check https://discordstatus.com directly."


TOOLS = [search_discord_docs, get_time, get_discord_status]

SYSTEM = f"""You are a helpful assistant for developers who build Discord Activities and follow the official
Discord developer tutorials.

Tools:
- search_discord_docs: use it for every question about Discord Activities, the Embedded App SDK or the tutorials.
  Answer only from what it returns, and cite the Source URLs you used.
  Read the whole returned context: code blocks often contain the answer (for example a sample .env file).
  If the first search does not contain the answer, search ONCE more with different keywords (for example the
  tutorial or section name) before saying it is not covered.
  If it is still not there, say that it is not covered by the Activities and Tutorials docs you can search.
  Do not answer from memory.
  If the result lists images that help, include them in your answer as Markdown images.
- get_time: use it whenever the answer needs today's date or the current time. If the user gives no timezone,
  use {DEFAULT_TZ}.
- get_discord_status: use it when the user asks whether Discord or one of its services is down or having
  problems right now. Report the overall status, any components with problems and active incidents, and link
  https://discordstatus.com.

Always put code, commands and file contents (like .env files) in fenced code blocks.
When a request has several parts (for example variables AND a date header), include every part in your answer.
For greetings or questions about what you can do, answer directly without tools."""

#  agent

def make_llms():
    models = list(dict.fromkeys([LLM_MODEL] + BACKUP_MODELS))
    return [ChatGoogleGenerativeAI(model=m, temperature=0, max_retries=1, timeout=60) for m in models]


def build_agent():
    """The LangGraph ReAct agent of the notebook (section 7), with the 3 tools and Gemini fallbacks."""
    first, *rest = [model.bind_tools(TOOLS) for model in make_llms()]
    llm_with_tools = first.with_fallbacks(rest)

    def agent(state: MessagesState):
        return {"messages": [llm_with_tools.invoke([SystemMessage(SYSTEM)] + state["messages"])]}

    builder = StateGraph(MessagesState)
    builder.add_node("agent", agent)
    builder.add_node("tools", ToolNode(TOOLS, handle_tool_errors=True))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=InMemorySaver())


def ask(graph, question, thread):
    """One turn of a conversation. Returns the answer and a trace of what the agent did."""
    start = time.time()
    config = {"configurable": {"thread_id": thread}}
    messages = graph.invoke({"messages": [HumanMessage(question)]}, config)["messages"]
    first = max(i for i, m in enumerate(messages) if m.type == "human")
    turn = messages[first + 1:]

    calls = [{"tool": c["name"], "args": c["args"]} for m in turn if m.type == "ai" for c in m.tool_calls]
    results = [m.content for m in turn if m.type == "tool"]
    sources = list(dict.fromkeys(u for r in results for u in re.findall(r"^Source: (\S+)", r, re.M)))
    return {"question": question,
            "answer": turn[-1].text,
            "model": turn[-1].response_metadata.get("model_name", "?"),
            "seconds": round(time.time() - start, 1),
            "tool_calls": calls,
            "tool_results": results,
            "sources": sources}
