import html
import json
import uuid
from datetime import datetime

import streamlit as st

st.set_page_config(page_title="Lifeline: Discord Activities guide", page_icon=":material/timeline:", layout="centered")

#  look
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;500;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --mist: #EDF1F4;      /* page */
  --sheet: #FFFFFF;     /* message surface */
  --ink: #17233A;       /* text */
  --muted: #44546A;     /* secondary text (6:1 on the page colour) */
  --rule: #C7D1DC;      /* lifelines, borders */
  --agent: #2E6E8E;     /* the agent */
  --call: #C77700;      /* tool calls */
  --call-text: #8F5500; /* tool-call text (4.5:1 on white) */
  --ok: #2F8F5B;
  --warn: #C77700;
  --down: #C2413A;
}

html, body, .stApp, [data-testid="stMarkdownContainer"], [data-testid="stChatInput"] textarea,
.stButton button, [data-testid="stSidebar"] {
  font-family: "Schibsted Grotesk", system-ui, sans-serif !important;
}
code, pre, .seq .call { font-family: "JetBrains Mono", ui-monospace, monospace !important; }

.stApp { background: var(--mist); color: var(--ink); }

/* readable whatever Streamlit theme is active (light, dark or "system"): every surface and text colour is set here */
[data-testid="stHeader"] { background: var(--mist); }
[data-testid="stHeader"] * { color: var(--ink); }
[data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: var(--mist) !important; }
[data-testid="stMarkdownContainer"] :is(p, li, h1, h2, h3, h4, h5, strong, em, td, th, blockquote),
[data-testid="stSidebar"] :is(p, li, strong, label), .stSpinner * { color: var(--ink) !important; }
[data-testid="stMarkdownContainer"] a { color: var(--agent) !important; }
[data-testid="stMarkdownContainer"] :not(pre) > code { background: #E3E9EF; color: var(--ink); }
[data-testid="stMarkdownContainer"] table { border-color: var(--rule); }
[data-testid="stChatInput"] { background: var(--sheet) !important; border: 1px solid var(--rule) !important; }
[data-testid="stChatInput"] > div { background: var(--sheet) !important; }
[data-testid="stChatInput"] textarea { color: var(--ink) !important; -webkit-text-fill-color: var(--ink); }
[data-testid="stChatInput"] textarea::placeholder { color: var(--muted) !important; -webkit-text-fill-color: var(--muted); }
[data-testid^="stChatMessageAvatar"] { background: var(--sheet) !important; border: 1px solid var(--rule); }
[data-testid^="stChatMessageAvatar"], [data-testid^="stChatMessageAvatar"] * { color: var(--ink) !important; fill: var(--ink); }

/* keep the conversation fully visible while the app works on a new question */
[data-stale="true"], .stale-element { opacity: 1 !important; transition: none !important; }
[data-testid="stSidebar"] { background: var(--sheet); border-right: 1px solid var(--rule); }
.block-container { padding-top: 2.5rem; max-width: 780px; }

/* header */
.masthead h1 { font-size: 2.1rem; line-height: 1.1; font-weight: 700; letter-spacing: -0.02em; margin: 0 0 .35rem; color: var(--ink); }
.masthead p { color: var(--muted); font-size: 1rem; line-height: 1.5; max-width: 60ch; margin: 0; }

/* chat messages */
[data-testid="stChatMessage"] { background: transparent; padding: .25rem 0; }
[data-testid="stChatMessage"]:has(.seq) [data-testid="stChatMessageContent"] {
  background: var(--sheet); border: 1px solid var(--rule); border-radius: 10px; padding: 1rem 1.15rem .6rem;
}
[data-testid="stChatMessageContent"] img { max-width: 100%; max-height: 380px; width: auto; border: 1px solid var(--rule); border-radius: 6px; }

/* the sequence diagram: one lifeline per participant, one arrow per message */
.seq { position: relative; display: grid; grid-template-columns: repeat(5, 1fr); row-gap: 2px;
       margin: .9rem 0 .4rem; padding: 0 0 .5rem; font-size: .78rem; color: var(--muted);
       background:
         linear-gradient(var(--rule), var(--rule)) 10% 1.6rem / 1px calc(100% - 1.6rem) no-repeat,
         linear-gradient(var(--rule), var(--rule)) 30% 1.6rem / 1px calc(100% - 1.6rem) no-repeat,
         linear-gradient(var(--rule), var(--rule)) 50% 1.6rem / 1px calc(100% - 1.6rem) no-repeat,
         linear-gradient(var(--rule), var(--rule)) 70% 1.6rem / 1px calc(100% - 1.6rem) no-repeat,
         linear-gradient(var(--rule), var(--rule)) 90% 1.6rem / 1px calc(100% - 1.6rem) no-repeat; }
.seq .lane { text-align: center; font-weight: 500; color: var(--ink); padding-bottom: .35rem; }
.seq .lane.idle { color: #A9B6C4; }
.seq .msg { position: relative; padding: .15rem 0 .45rem; text-align: center; overflow-wrap: anywhere; line-height: 1.3; }
.seq .msg::before { content: ""; position: absolute; left: 0; right: 0; bottom: .2rem; border-top: 1.5px solid var(--agent); }
.seq .msg::after { content: ""; position: absolute; bottom: calc(.2rem - 4px); right: -1px;
                   border: 4.5px solid transparent; border-left: 7px solid var(--agent); border-right: 0; }
.seq .msg.back::before { border-top-style: dashed; }
.seq .msg.back::after { right: auto; left: -1px; border-left: 0; border-right: 7px solid var(--agent); }
.seq .msg.tool::before { border-top-color: var(--call); }
.seq .msg.tool::after { border-left-color: var(--call); }
.seq .msg.tool.back::after { border-right-color: var(--call); }
.seq .call { color: var(--call-text); font-size: .74rem; white-space: nowrap; }
.seq .args { color: var(--call-text); font-size: .72rem; font-family: "JetBrains Mono", ui-monospace, monospace; display: block; }
.seq .note { color: var(--muted); }

/* one orchestrated moment: the newest diagram draws its arrows in order */
@media (prefers-reduced-motion: no-preference) {
  .seq.live .msg { opacity: 0; animation: arrive .35s ease-out forwards; }
  @keyframes arrive { from { opacity: 0; clip-path: inset(0 100% 0 0); } to { opacity: 1; clip-path: inset(0 0 0 0); } }
}

/* sources */
.sources { font-size: .85rem; color: var(--muted); margin: .2rem 0 .3rem; line-height: 1.6; }
.sources a { color: var(--agent); text-decoration: underline; text-underline-offset: 2px; }

/* sidebar: live status */
.status { border-left: 3px solid var(--state); padding: .1rem 0 .1rem .75rem; margin: .4rem 0 .6rem; }
.status .headline { font-weight: 700; font-size: 1.02rem; color: var(--ink); }
.status .detail { font-size: .85rem; color: var(--muted); line-height: 1.5; }
.status .problem { font-size: .85rem; color: var(--ink); }
.wordmark { font-weight: 700; font-size: 1.5rem; letter-spacing: -0.02em; color: var(--ink); margin-bottom: .1rem; }
.scope { color: var(--muted); font-size: .88rem; line-height: 1.5; }
.fineprint { color: var(--muted); font-size: .78rem; line-height: 1.5; margin-top: 1.5rem; }

/* starter questions */
.stButton button { border: 1px solid var(--rule); background: var(--sheet); color: var(--ink);
                   justify-content: flex-start; border-radius: 8px; min-height: 3.2rem; padding: .55rem .9rem; }
.stButton button > div { justify-content: flex-start; }
.stButton button p, .stButton button [data-testid="stMarkdownContainer"] { white-space: normal; text-align: left; line-height: 1.35; width: 100%; color: var(--ink) !important; }
.stButton button:hover p { color: var(--agent) !important; }
[data-testid="stSidebar"] .stButton button { justify-content: center; min-height: 2.4rem; }
[data-testid="stSidebar"] .stButton button > div { justify-content: center; }
[data-testid="stSidebar"] .stButton button p, [data-testid="stSidebar"] .stButton button [data-testid="stMarkdownContainer"] { text-align: center; }
.starters { margin-top: 1.4rem; color: var(--muted); font-size: .9rem; }
.stButton button:hover { border-color: var(--agent); color: var(--agent); }
.stButton button:focus-visible { outline: 2px solid var(--agent); outline-offset: 2px; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


#  agent (loaded once per server)
@st.cache_resource(show_spinner="Loading the docs index and the models...")
def load_agent():
    import agent_core
    return agent_core, agent_core.build_agent()


try:
    core, graph = load_agent()
except FileNotFoundError as e:
    st.error(f"{e}")
    st.stop()


@st.cache_data(ttl=60, show_spinner=False)
def live_status():
    try:
        return core.fetch_discord_status(), None
    except Exception as e:
        return None, str(e)


#  the sequence diagram
LANES = ["You", "Agent", "Docs", "Clock", "Status page"]
TOOL_LANE = {"search_discord_docs": 2, "get_time": 3, "get_discord_status": 4}


def arrow(a, b, label, kind=""):
    """An arrow from lane a to lane b (0-based), drawn between the two lifelines."""
    left, right = min(a, b), max(a, b)
    span = right - left + 1
    back = " back" if b < a else ""
    half = f"calc(100% / {2 * span})"                    # from lifeline centre to lifeline centre
    return (f'<div class="msg {kind}{back}" style="grid-column:{left + 1} / {right + 2};'
            f'margin-left:{half};margin-right:{half}">{label}</div>')


def result_note(tool_name, result):
    if tool_name == "search_discord_docs":
        n = result.count("Source: ") - result.count("Source: https://discordstatus.com")
        pics = result.count("](https://raw.githubusercontent.com")
        note = f"{n} section{'s' if n != 1 else ''}" + (f", {pics} image{'s' if pics != 1 else ''}" if pics else "")
        return note + (", low match" if result.startswith("NOTE:") else "")
    if tool_name == "get_discord_status":
        return result.splitlines()[0].replace("Overall: ", "").split(" (indicator")[0][:48]
    return result[:40]


def sequence_html(trace, live=False):
    used = {TOOL_LANE.get(c["tool"]) for c in trace["tool_calls"]}
    lanes = "".join(f'<div class="lane{"" if i < 2 or i in used else " idle"}">{name}</div>'
                    for i, name in enumerate(LANES))
    rows = [arrow(0, 1, "question")]
    for call, result in zip(trace["tool_calls"], trace["tool_results"] + [""] * len(trace["tool_calls"])):
        lane = TOOL_LANE.get(call["tool"], 2)
        args = ", ".join(json.dumps(v, ensure_ascii=False) for v in call["args"].values())
        args_html = f'<span class="args">{html.escape(args[:70])}</span>' if args else ""
        rows.append(arrow(1, lane, f'<span class="call">{html.escape(call["tool"])}</span>{args_html}', "tool"))
        rows.append(arrow(lane, 1, f'<span class="note">{html.escape(result_note(call["tool"], result))}</span>', "tool"))
    rows.append(arrow(1, 0, f"answer in {trace['seconds']} s by {html.escape(trace['model'])}"))
    delays = "".join(f".seq.live .msg:nth-of-type({i + 6}) {{ animation-delay: {i * 0.18:.2f}s; }}" for i in range(len(rows)))
    return f'<style>{delays}</style><div class="seq{" live" if live else ""}">{lanes}{"".join(rows)}</div>'


def show_answer(trace, live=False):
    st.markdown(trace["answer"])
    st.markdown(sequence_html(trace, live), unsafe_allow_html=True)
    docs = [u for u in trace["sources"] if "discordstatus.com" not in u]
    if docs:
        links = " &nbsp; ".join(f'<a href="{html.escape(u)}" target="_blank">{html.escape(u.rstrip("/").split("/")[-1].replace("#", " › ").replace("-", " "))}</a>'
                                for u in docs[:4])
        st.markdown(f'<div class="sources">Read in the docs: {links}</div>', unsafe_allow_html=True)


#  sidebar
STATE_COLOR = {"none": "var(--ok)", "minor": "var(--warn)", "maintenance": "var(--warn)",
               "major": "var(--down)", "critical": "var(--down)"}

with st.sidebar:
    st.markdown('<div class="wordmark">Lifeline</div>'
                '<div class="scope">Answers from the Discord Activities guides and developer tutorials, '
                'with live Discord status.</div>', unsafe_allow_html=True)
    st.divider()

    st.markdown("**Discord right now**")
    data, error = live_status()
    if data:
        components = [c for c in data.get("components", []) if not c.get("group")]
        problems = [c for c in components if c.get("status") != "operational"]
        problem_lines = "".join(f'<div class="problem">{html.escape(c["name"])}: {c["status"].replace("_", " ")}</div>'
                                for c in problems[:5])
        incidents = "".join(f'<div class="problem">{html.escape(i["name"])}</div>' for i in data.get("incidents", [])[:3])
        st.markdown(
            f'<div class="status" style="--state:{STATE_COLOR.get(data["status"]["indicator"], "var(--muted)")}">'
            f'<div class="headline">{html.escape(data["status"]["description"])}</div>'
            f'<div class="detail">{len(components) - len(problems)} of {len(components)} services operational</div>'
            f'{problem_lines}{incidents}'
            f'<div class="detail">Checked at {datetime.now().strftime("%H:%M")} from '
            f'<a href="https://discordstatus.com" target="_blank">discordstatus.com</a></div></div>',
            unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="status" style="--state:var(--muted)"><div class="headline">Status unavailable</div>'
                    f'<div class="detail">The status page did not respond. Check '
                    f'<a href="https://discordstatus.com" target="_blank">discordstatus.com</a>.</div></div>',
                    unsafe_allow_html=True)
    if st.button("Check status again", use_container_width=True):
        live_status.clear()
        st.rerun()

    st.divider()
    if st.button("New conversation", use_container_width=True, type="primary"):
        st.session_state.thread = str(uuid.uuid4())
        st.session_state.turns = []
        st.rerun()

    st.markdown('<div class="fineprint">Each answer shows how it was found: who asked whom, with which arguments. '
                'Unofficial university project, not affiliated with Discord. Docs from the public '
                '<a href="https://github.com/discord/discord-api-docs" target="_blank">discord-api-docs</a> repository.</div>',
                unsafe_allow_html=True)

# conversation
if "thread" not in st.session_state:
    st.session_state.thread = str(uuid.uuid4())
    st.session_state.turns = []

intro = ('<p>Questions about building Activities, the Embedded App SDK and the developer tutorials are answered '
         'from the official docs, with links to the page each answer came from.</p>') if not st.session_state.turns else ""
st.markdown(f'<div class="masthead"><h1>Ask the Discord Activities docs</h1>{intro}</div>', unsafe_allow_html=True)

STARTERS = [
    "Why does the Content Security Policy block my Activity's calls to my backend API?",
    "What are Linked Roles in Discord?",
    "Show me what the URL Mappings settings look like in the Developer Portal.",
    "Is Discord having any problems right now?",
]

pending = st.session_state.pop("pending", None)

if not st.session_state.turns and not pending:
    st.markdown('<div class="starters">Try one of these</div>', unsafe_allow_html=True)
    left, right = st.columns(2)
    for i, starter in enumerate(STARTERS):
        if (left if i % 2 == 0 else right).button(starter, key=f"starter{i}", use_container_width=True):
            st.session_state.pending = starter
            st.rerun()

for turn in st.session_state.turns:
    with st.chat_message("user", avatar=":material/person:"):
        st.markdown(turn["question"])
    with st.chat_message("assistant", avatar=":material/timeline:"):
        show_answer(turn)

question = st.chat_input("Ask about Activities, the tutorials, or Discord's status")
question = question or pending

if question:
    with st.chat_message("user", avatar=":material/person:"):
        st.markdown(question)
    with st.chat_message("assistant", avatar=":material/timeline:"):
        with st.spinner("Reading the docs..."):
            try:
                trace = core.ask(graph, question, st.session_state.thread)
            except Exception as e:
                st.error(f"Gemini didn't answer: {e}. All fallback models may be busy; ask again in a minute.")
                st.stop()
        show_answer(trace, live=True)
    st.session_state.turns.append(trace)
