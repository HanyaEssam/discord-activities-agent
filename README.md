# Discord Activities & Tutorials Guide Agent

An AI agent that helps developers build **Discord Activities** and follow the official **Discord developer tutorials**.
It answers from the official [Discord API Docs](https://github.com/discord/discord-api-docs) using RAG (Retrieval-Augmented Generation), and knows the current date and time.

Built with **LangGraph**, **Gemini** (free API), **bge-small** text embeddings, **CLIP** image embeddings and **Chroma**.

| Tool | What it does |
|---|---|
| `search_discord_docs(query)` | RAG over the Activities guides (`developers/activities/**/*.mdx`) and the Tutorials (`developers/tutorials/*.mdx`), plus the images they show |
| `get_time(timezone)` | Current date and time in any IANA timezone |
| `get_discord_status()` | Live Discord status from [discordstatus.com](https://discordstatus.com) (bonus 3) |

It also runs as a **Streamlit app** that shows, under every answer, a sequence diagram of what the agent did (bonus 2).

All the code, outputs and charts are in **[`discord_rag_agent.ipynb`](discord_rag_agent.ipynb)**, one section per deliverable. The app is [`app.py`](app.py).

---

## Contents
- [Architecture](#architecture)
- [Setup](#setup)
- [1. Chunking method](#1-chunking-method)
- [2. Chunk cleaning](#2-chunk-cleaning)
- [3. Embedding model](#3-embedding-model)
- [4. Vector DB and distance metric](#4-vector-db-and-distance-metric)
- [5. Sample questions and retrieved context](#5-sample-questions-and-retrieved-context)
- [6. The agent](#6-the-agent)
- [7. Agent traces](#7-agent-traces)
- [Problems found by testing, and how they were fixed](#problems-found-by-testing-and-how-they-were-fixed)
- [Limitations](#limitations)
- [Tech stack and why](#tech-stack-and-why)
- [Bonus 1: Images with CLIP](#bonus-1-images-with-clip)
- [Bonus 2: Streamlit app](#bonus-2-streamlit-app)
- [Bonus 3: Live Discord status tool](#bonus-3-live-discord-status-tool)

---

## Architecture

```
INDEXING (run once)
 18 .mdx pages ──► clean MDX ──► chunk (headings + 400-token cap) ──► embed (bge-small) ──► Chroma "discord_docs" (cosine)
 45 images ──► preprocess (SVG→pixels, crop...) ──► embed (CLIP image encoder) ──► Chroma "discord_images" (cosine)

AGENT (every question)
 user ──► Gemini ──┬── answer directly (greetings)
                   ├── search_discord_docs ──► Chroma ──► full sections + their images ranked by CLIP ──► Gemini ──► answer + links
                   ├── get_time ──► Gemini ──► answer
                   └── get_discord_status ──► discordstatus.com API ──► Gemini ──► answer
```

## Setup

```powershell
# 1. get the code and the docs
git clone <this repo>
cd <this repo>
git clone --depth 1 https://github.com/discord/discord-api-docs.git
#    (or download https://github.com/discord/discord-api-docs/archive/refs/heads/main.zip,
#     extract it here and rename the folder to discord-api-docs)

# 2. environment
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# 3. API key: copy .env.example to .env and add a free key from https://aistudio.google.com
```

Then open `discord_rag_agent.ipynb` in VS Code, select the `.venv` kernel and **Run All**. This builds the index in `data/`.

To start the app afterwards (it reuses that index):
```powershell
streamlit run app.py
```

### Repository structure
```
├── discord_rag_agent.ipynb     all the code, one section per deliverable
├── agent_core.py               the notebook's agent packaged for the app (reuses the index in data/)
├── app.py                      Streamlit app (bonus 2)
├── .streamlit/config.toml      app theme
├── README.md
├── requirements.txt
├── .env.example                template for the API key (the real .env is git-ignored)
├── graph.png                   picture of the agent graph (deliverable 6)
├── assets/chunk_tokens.png     chunk size histogram (deliverable 1)
├── assets/image_search.png     CLIP image search test (bonus 1)
├── assets/app*.png             screenshots of the app (bonus 2)
└── data/
    ├── chunks.jsonl            the 230 chunks with their metadata
    ├── sample_retrievals.md    full context returned for each sample question 
    └── agent_traces.md         full agent traces 
```

---

## 1. Chunking method

**Method: split on headings, then cap the size in tokens.**

1. **Split each page at its `#`, `##`, `###` headings** with LangChain's `MarkdownHeaderTextSplitter`, so one chunk = one section of the guide.
2. **Merge tiny sections** (under 80 characters, e.g. a heading with one line) into the next section.
3. **Split sections longer than 400 tokens** again with `RecursiveCharacterTextSplitter` (Markdown-aware separators, 40-token overlap). The size is measured with the **embedding model's own tokenizer**.
4. **Prefix every chunk with its heading path**, e.g. `[Configuring App Metadata for Linked Roles > Running your app > Configure your app]`.

**Why**
- **Headings:** the docs are written section by section, and each section answers one question ("URL Mapping", "Configure your app"). Splitting at headings keeps a whole idea in one chunk; fixed-size splitting would cut through the middle of steps and code blocks. The splitter also never splits inside a code block.
- **A 400-token cap:** bge-small reads at most **512 tokens**; anything longer is silently cut off before embedding. 400 tokens + the heading path (~30 tokens) stays safely under the limit.
- **Tokens, not characters:** the first version used a 1500-character cap. Testing showed 2 chunks reached **524 tokens**, because code and URLs split into many tokens (see [problem 1](#problems-found-by-testing-and-how-they-were-fixed)).
- **Overlap:** 40 tokens of overlap keeps a sentence that falls on a split boundary readable in both chunks.
- **Heading path:** a chunk like "paste it into your `.env`..." means nothing on its own; with its heading path the embedding (and the LLM) know which tutorial and step it belongs to.

**Result:** 18 pages → **230 chunks**; the longest is **422 tokens**, so no chunk is cut off by the 512-token model limit. 43 chunks reference images (kept for the multimodal bonus).

![Chunk size histogram](assets/chunk_tokens.png)

---

## 2. Chunk cleaning

The `.mdx` files are Markdown plus JSX components for the Mintlify website. Only the **prose** is cleaned: fenced code blocks and inline `code` are kept exactly as written, because for a developer the code often *is* the answer (SDK imports, `.env` files, commands).

| What | Becomes | Why |
|---|---|---|
| YAML frontmatter (`title:`, `description:`) | page metadata (`title`) | It describes the page, it isn't content; the title is still added to every chunk through the heading path |
| `import {LinkButton} from '/snippets/...'` | removed | Website build code, meaningless to a reader, and it pollutes the embedding |
| `<Card title="X" href="/y">` | `**X** (https://docs.discord.com/y)` | The title and link are real content; the tag is not |
| `<Accordion title="...">`, `<Step title="...">`, `<Tab ...>` | `**title**` | Same: keep the title, drop the tag |
| `<Info>`, `<Warning>`, `<Tip>` | `Note:`, `Warning:`, `Tip:` | Keeps the meaning of the call-out without the markup |
| Every other JSX/HTML tag (`<CardGroup>`, `</Card>`, `<br/>`...) | removed | Pure layout noise |
| `{/* MDX comments */}`, `---` rules, JSX indentation | removed | Noise |
| Relative links `](/developers/...)` | `](https://docs.discord.com/developers/...)` | The agent can cite clickable source links |
| `![alt](/images/x.png)` and JSX `<img src=... alt=...>` | `[Image: alt]` + the path in the chunk's `images` metadata | The alt text is searchable; the path links each image to its section for the CLIP bonus |

**Before → after** (Activities Overview page):

```
BEFORE                                                    AFTER
---                                                       [Activities Overview]
title: Activities Overview                                [Image: Building Discord Activities]
---                                                       Activities are web apps hosted in an iframe that use
![Building Discord Activities](/images/...hero.png)       the [Embedded App SDK](https://docs.discord.com/developers/
Activities are web apps hosted in an iframe that use      activities/overview#embedded-app-sdk) ...
the [Embedded App SDK](/developers/activities/...) ...    **Build Your First Discord Activity**
<CardGroup cols={3}>                                       (https://docs.discord.com/developers/activities/building-an-activity)
  <Card title="Build Your First Discord Activity"         Follow the guide to build your first Activity
        href="/developers/activities/building-an-activity">  using the Embedded App SDK.
    Follow the guide to build your first Activity ...
```

**Check:** after cleaning, **0** JSX tags and **0** snippet imports are left outside code blocks across all 18 pages.

---

## 3. Embedding model

**Chosen: [`BAAI/bge-small-en-v1.5`](https://huggingface.co/BAAI/bge-small-en-v1.5)** (384 dimensions, 512-token limit), run locally with `sentence-transformers`.

Three models were compared on **our own 230 chunks** with **10 test questions** whose answer page is known:

| Model | Dims | Max tokens | Chunks cut off | hit@3 | MRR | Time (s) |
|---|---|---|---|---|---|---|
| `all-MiniLM-L6-v2` | 384 | 256 | **91** | 0.9 | 0.861 | 7.9 |
| **`bge-small-en-v1.5`** | 384 | 512 | **0** | 0.9 | **0.920** | 22.1 |
| `bge-base-en-v1.5` | 768 | 512 | **0** | 0.9 | **0.920** | 47.9 |

- **hit@3:** share of questions where a chunk from the right page is in the top 3.
- **MRR:** mean of 1 / rank of the first right chunk (1.0 = always first).

**Why bge-small**
- **MiniLM is ruled out:** its 256-token limit would cut off **91 of 230 chunks** (40%), losing their ends, often the code examples.
- **bge-small ties bge-base** on both scores but is **about 2× faster** (22 s vs 48 s to embed everything) and half the size, so the bigger model brings nothing for this corpus.
- It is **free, local and unlimited**: no API key, no rate limits, works offline, and the docs never leave the machine.
- bge models expect an instruction prefix on **queries only** (`"Represent this sentence for searching relevant passages: "`), as their model card says; documents are embedded without it.
- The chunking step (deliverable 1) measures chunk sizes with bge's own tokenizer, so the 400-token cap is exact for the chosen model.

---

## 4. Vector DB and distance metric

**Chroma**, persisted on disk in `data/chroma`, with the **cosine** distance (`hnsw:space = cosine`).

```
230 chunks stored
collection settings: {'hnsw:space': 'cosine'}
```

**Why Chroma**
- Runs **inside Python** with `pip install`: no server or database to set up, unlike pgvector (needs PostgreSQL).
- **Saves to disk**, so the index is built once and reused (e.g. by the Streamlit app).
- **Stores metadata with each vector** (`url`, `section`, `title`, `images`) and can **filter by it**. This is used to rebuild full sections at search time. FAISS stores only vectors, so the metadata would have to be managed separately.
- At 230 chunks, speed is not a concern; convenience and metadata are.

**Why cosine**
- bge models are trained with cosine similarity, and for text embeddings only the **direction** of a vector carries meaning, not its length.
- Chroma's default is L2 (Euclidean). Our vectors are normalized, so cosine, dot product and L2 give the **same ranking**, but cosine is the easiest to read: `similarity = 1 - distance`, where 1 means the same meaning.

---

## 5. Sample questions and retrieved context

`retrieve(query, k=4)` returns the **top 4 sections** for a query. Two expansion rules make sure the LLM gets complete information (see [problems 2 and 3](#problems-found-by-testing-and-how-they-were-fixed)):
1. When any chunk of a section is found, the **whole section** is returned (all its chunks, in order).
2. When the section found is only a short intro (under 400 characters) for its subsections, its **subsections** are added too (up to 6000 characters).

The full context returned for every question is in **[`data/sample_retrievals.md`](data/sample_retrievals.md)**.

### Docs only: "My embedded web app inside Discord gets blocked by the browser's Content Security Policy whenever it tries to fetch data from my external backend API. Why is this happening and how do I fix it?"

| Rank | Similarity | Page | Section | Chunks |
|---|---|---|---|---|
| 1 | 0.774 | building-an-activity.mdx | Step 5 > Calling external resources from your activity | 1 |
| 2 | 0.763 | local-development.mdx | Run Your Application Locally > URL Mapping | 4 |
| 3 | 0.752 | networking.mdx | Security Considerations | 1 |
| 4 | 0.747 | networking.mdx | Using External Resources | 3 |

<details><summary>Context excerpt</summary>

```
Source: https://docs.discord.com/developers/activities/development-guides/local-development#url-mapping
[Local Development > Run Your Application Locally > URL Mapping]
Activities in Discord are "sandboxed" via a Discord proxy. ... Because your application is "sandboxed",
it will be unable to make network requests to external URLs. Let's say you want request `https://some-api.com`.
To enable reaching this url from inside your application, you will create a new url mapping, with the
`PREFIX` set to `/api` and `TARGET` set to `some-api.com`. ...

Source: https://docs.discord.com/developers/activities/development-guides/networking#using-external-resources
[Networking > Using External Resources]
... if your application has an npm module that attempts to make an http request to https://foo.library.com,
the request will fail with a `blocked:csp` error. ... we recommend using the `patchUrlMappings` API ...
```
</details>

**Reading:** all 4 sections are on topic: the proxy, URL mappings, the CSP exceptions and `patchUrlMappings`. Enough for a complete answer.

### Docs only: "What is the Gateway Close Event code for Invalid Shard, and can you reconnect?"

| Rank | Similarity | Page | Section | Chunks |
|---|---|---|---|---|
| 1 | 0.656 | local-development.mdx | Run Your Application Locally > Running Your Application Through A Network Tunnel | 2 |
| 2 | 0.645 | production-readiness.mdx | Static IP Addresses | 1 |
| 3 | 0.635 | production-readiness.mdx | Handling Rate Limits | 1 |
| 4 | 0.634 | hosting-on-cloudflare-workers.mdx | Code deep dive | 3 |

**Reading:** Gateway close codes are documented in `developers/events/gateway.mdx`, which is **outside** the Activities and Tutorials folders this assignment indexes. The vector DB still returns its 4 "closest" chunks, but they are unrelated and have the **lowest similarities of all questions**. This is the correct behaviour for the retriever; the agent has to recognise it and not guess (it does, see deliverable 7).

### Both tools, turn 1: "What are Linked Roles in Discord?"

| Rank | Similarity | Page | Section | Chunks |
|---|---|---|---|---|
| 1 | 0.892 | configuring-app-metadata-for-linked-roles.mdx | Configuring App Metadata for Linked Roles | 1 |
| 2 | 0.798 | configuring-app-metadata-for-linked-roles.mdx | Trying it out > Acquiring the role | 1 |
| 3 | 0.792 | configuring-app-metadata-for-linked-roles.mdx | Registering your metadata schema | 1 |
| 4 | 0.777 | configuring-app-metadata-for-linked-roles.mdx | Creating an app | 1 |

<details><summary>Context excerpt</summary>

```
Source: https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles
[Configuring App Metadata for Linked Roles]
Linked roles are a type of role in Discord that requires a user to connect to 3rd-party services and meet
defined criteria. ... Apps can define their own role connection metadata, which admins can use to configure
linked roles in servers where that app is installed. Apps must also set up an OAuth2 flow to allow users to
authenticate and grant the required `role_connections.write` scope.
```
</details>

**Reading:** the strongest match of all questions (0.892): the tutorial's own definition, and all 4 sections come from the Linked Roles tutorial.

### Both tools, turn 2: "Give me the .env variables needed for that tutorial..."

Turn 2 only makes sense after turn 1 ("that tutorial"), so the retriever is tested with the rewritten query **"Which .env variables are needed for the linked roles tutorial?"**:

| Rank | Similarity | Page | Section | Subsections added |
|---|---|---|---|---|
| 1 | 0.706 | configuring-app-metadata-for-linked-roles.mdx | Configuring App Metadata for Linked Roles | 0 |
| 2 | 0.703 | configuring-app-metadata-for-linked-roles.mdx | Trying it out > Creating the linked role | 0 |
| 3 | 0.697 | configuring-app-metadata-for-linked-roles.mdx | Running your app | **2** (*Remix the project*, *Configure your app*) |
| 4 | 0.684 | configuring-app-metadata-for-linked-roles.mdx | Registering your metadata schema | 0 |

<details><summary>Context excerpt (from the expanded "Configure your app" subsection)</summary>

```
Copy the randomly generated UUID, and paste it into your `.env` as `COOKIE_SECRET`.
Your `.env` should look something like this:
DISCORD_CLIENT_ID: <your OAuth2 client Id>
DISCORD_CLIENT_SECRET: <your OAuth2 client secret>
DISCORD_TOKEN: <your bot token>
DISCORD_REDIRECT_URI: https://<your-project-name>.glitch.me/discord-oauth-callback
COOKIE_SECRET: <random generated UUID>
```
</details>

**Check:** the returned context contains **5/5** variables, both for this query and for the query the agent wrote itself (`linked roles sample env environment variables`).

The **time-only** and **no-tool** questions are not supposed to search the docs, so they are tested with the agent in deliverable 7.

---

## 6. The agent

A LangGraph **ReAct agent**: the LLM reads the conversation and either answers or requests a tool; `ToolNode` runs the tool and returns the result to the LLM; this loops until the LLM answers.

![Agent graph](graph.png)

| Part | Choice | Why |
|---|---|---|
| Graph | `StateGraph(MessagesState)`, nodes `agent` and `tools`, `tools_condition` routing, edge `tools → agent` | The standard ReAct loop: the LLM decides **whether**, **what** and **how many times** to search (agentic RAG), instead of always retrieving |
| LLM | Gemini, free API (`gemini-3.8-flash` first; in the final run all answers came from `gemini-3.5-flash-lite` because the newer models were busy) | Strong tool calling, free tier, no local GPU needed (a 12 GB RAM laptop can't run a good local model) |
| Model fallback | `with_fallbacks` over `gemini-3.8-flash → 3.7-flash → 3.5-flash-lite → 3.1-flash-lite → 2.5-flash` | Free-tier models often return **503 (high demand)** or **429 (quota)**; the next model answers instead of the run failing. The traces record which model answered |
| Memory | `InMemorySaver` checkpointer, one `thread_id` per conversation | Turn 2 ("that tutorial") needs turn 1 |
| `search_discord_docs` | `retrieve()` from deliverable 5, `k=4` sections; adds a NOTE when the best similarity is below **0.65** | Lets the agent see when the docs don't cover a question. 0.65 sits between out-of-scope questions (~0.62) and on-topic ones (≥ 0.68) |
| `get_time` | `datetime.now(ZoneInfo(tz))`, default `Africa/Cairo` | LLMs don't know the current date |
| `get_discord_status` | Discord's public Statuspage API (bonus 3) | The docs say how Discord *should* work; this says whether it works *right now* |
| Tool errors | `ToolNode(..., handle_tool_errors=True)` | A bad argument (e.g. an unknown timezone) goes back to the LLM instead of crashing |

**System prompt rules** (each one added for a reason found by testing):
- Search the docs for every Activities/Tutorials question, answer **only** from the results, **cite the Source URLs**, never answer from memory.
- **Read code blocks**: they often contain the answer (e.g. the sample `.env` file).
- If the first search doesn't contain the answer, **search once more** with different keywords before saying it isn't covered.
- When a request has **several parts** (variables *and* a date header), answer every part.
- Use `get_time` for anything that depends on today's date; answer greetings without tools.

The tool **docstrings** are part of the design: the LLM reads them to decide when to call each tool, so `search_discord_docs` lists the topics it covers and asks for a **standalone** query (rewrite "that tutorial" → "linked roles tutorial").

---

## 7. Agent traces

All 6 sample questions (plus one question for each tool-based bonus), run through the agent. Every answer in this run came from `gemini-3.5-flash-lite` (the fallback chain skipped the busy models). Full answers: **[`data/agent_traces.md`](data/agent_traces.md)**.

| Type | Question | Tools called (arguments) | Final answer (summary) |
|---|---|---|---|
| Docs only | CSP blocks my backend API calls | `search_discord_docs("Content Security Policy CSP fetch external backend API")` | Activities are sandboxed behind Discord's proxy and a CSP; create a **URL Mapping** (prefix `/api` → target `some-api.com`, no protocol), follow the prefix/ordering rules, call the relative path, use **`patchUrlMappings`** for third-party libraries; cites the URL Mapping guide |
| Docs only | Gateway Close code for Invalid Shard | `search_discord_docs("gateway close event code invalid shard reconnect")`, then `search_discord_docs("gateway close event codes 4010 invalid shard")` | *"The documentation and tutorials for Discord Activities and the Embedded App SDK do not cover Gateway Close Event codes or shard reconnect details."*: searched twice, then **refused to guess**. It used a close code it knew only as an extra search word, never as the answer |
| Time only | What's today's date? | `get_time("Africa/Cairo")` | *"Today's date is Thursday, 10 December 2026."* |
| Both tools, turn 1 | What are Linked Roles? | `search_discord_docs("Linked Roles overview what are they")` | Roles that require connecting a 3rd-party account and meeting criteria; apps define role connection metadata; OAuth2 with `role_connections.write`; cites the tutorial |
| Both tools, turn 2 | `.env` variables for that tutorial, with a date header | `get_time("Africa/Cairo")` | All **5** variables under a `# Date: ...` comment, in a code block (below), with a source link |
| No tool | Hi, what can you help me with? | none | Lists what it can help with: Activities topics, the tutorials, live Discord status |
| Bonus 1: image | Show me what the URL Mappings settings look like | `search_discord_docs("URL Mappings Developer Portal")` | Shows the URL Mappings screenshot from the docs, then the configuration rules with examples ([details](#bonus-1-images-with-clip)) |
| Bonus 3: live status | Is Discord having any problems right now? | `get_discord_status()` | *"Discord is currently fully operational. All 32 monitored components are working normally with no active incidents or problems reported."* ([details](#bonus-3-live-discord-status-tool)) |

**Turn 2 answer:**
```env
# Date: Thursday, December 10, 2026
DISCORD_CLIENT_ID=<your OAuth2 client Id>
DISCORD_CLIENT_SECRET=<your OAuth2 client secret>
DISCORD_TOKEN=<your bot token>
DISCORD_REDIRECT_URI=https://<your-project-name>.glitch.me/discord-oauth-callback
COOKIE_SECRET=<random generated UUID>
```

**Why turn 2 calls only `get_time`:** turn 1's search for "linked roles" returned the "Running your app" section with its subsections, which already contain the `.env` example. That tool result is stored in the conversation memory, so in turn 2 the agent reused it and only needed the date. Proof, from the checkpointer:

```python
state = graph.get_state({"configurable": {"thread_id": "linked-roles"}})
print(["COOKIE_SECRET" in m.content for m in state.values["messages"] if m.type == "tool"])
# [True, False]  -> turn 1's search result contains the .env example; turn 2's get_time result doesn't
```

Across the two turns the agent used **both tools**, and the answer comes from the docs, not from the model's memory.

---

## Problems found by testing, and how they were fixed

| # | Problem | How it was found | Fix |
|---|---|---|---|
| 1 | **2 chunks were 524 tokens**, over bge's 512-token limit, so their ends would be silently cut off | The embedding comparison counted chunks over each model's limit: bge models showed 2 | Measure the chunk cap in **tokens** with the model's tokenizer (400), not in characters. Code and URLs split into many tokens, so 1500 characters could exceed 512 tokens |
| 2 | **The `.env` question found only 3 of 5 variables**: "Configure your app" was split into 2 chunks; part 1 ranked 4th, part 2 (with the full `.env` example) ranked **7th** | Retrieval test + a rank check over the top 10 | **Section expansion:** any chunk found brings back its whole section. Better than raising `k` to 7, which would also pull in unrelated chunks |
| 3 | **The agent answered that the variables "are not in the docs"** | Agent trace: its own query (`linked roles sample env environment variables`) found "Running your app", a **one-line parent section**, but not its subsection with the `.env` example | **Subsection expansion:** a section with under 400 characters of its own text brings its subsections. Also tested keyword search (BM25): it ranked the right chunk only 5th, so it was not added |
| 4 | **The agent gave up after one search** and skipped the date header | Same trace | System prompt: read code blocks, **search once more** before saying "not covered", answer **every part** of a request; the low-similarity warning became advice ("use the context only if it really answers") instead of an order |
| 5 | **Gemini calls hung or failed** with `503 UNAVAILABLE` ("high demand") | Running the agent | `with_fallbacks` over several free Gemini models, with a 60 s timeout and 1 retry each, so a busy model is skipped quickly |
| 6 | **3 images were never indexed** (the Community Invites `.webp` images) | Comparing the images found in chunks (42) with all `/images/` paths in the raw pages (45) | They use JSX `<img src alt>` instead of Markdown `![]()`, and the cleaner removed the tag; the cleaner now converts both forms |
| 7 | **CLIP similarity could not tell relevant images from random ones** | Questions unrelated to any picture scored 0.22–0.29, the same range as correct image matches (0.26–0.34) | No CLIP threshold: images are taken from the sections the **text search** returned, and CLIP only ranks them (see [Bonus 1](#bonus-1-images-with-clip)) |
| 8 | **Every source link gave a 404** | Clicking the links in the app | The repo's relative links were turned into `https://discord.com/developers/...`, but the docs are published on **`https://docs.discord.com/developers/...`** (the Developer Portal stays on `discord.com`). Fixed `SITE_URL` and rebuilt the index |

---

## Limitations

- **Scope:** only the Activities guides and Tutorials are indexed, as the assignment specifies. Questions about the rest of the API (e.g. Gateway close codes) are correctly answered with "not covered".
- **Similarity threshold:** 0.65 is calibrated on the sample questions. The gap between in-scope (≥ 0.68) and out-of-scope (~0.62) is small, so it is a hint to the LLM, not a hard filter.
- **Exact names:** dense embeddings capture meaning, not exact identifiers (`COOKIE_SECRET`, `patchUrlMappings`). Section expansion compensates here; hybrid search (embeddings + BM25) would be the next step for a larger corpus.
- **Free tier:** Gemini free models have per-minute limits and are sometimes overloaded; answers may come from different fallback models between runs.
- **Memory:** `InMemorySaver` keeps conversations only while the notebook runs.
- **Images:** CLIP cannot read small text, so Discord's dark settings screenshots look alike to it; image results depend on the text search finding the right section first.

---

## Tech stack and why

| Component | Used | Why |
|---|---|---|
| Notebook | Jupyter in VS Code | Each deliverable is a section with its code and outputs side by side |
| Loading/cleaning | Python `re` + `pyyaml` | The MDX patterns are regular; a regex cleaner that protects code blocks is simple and transparent |
| Chunking | LangChain `MarkdownHeaderTextSplitter` + `RecursiveCharacterTextSplitter.from_huggingface_tokenizer` | Heading-aware splitting that respects code blocks; token-accurate size cap |
| Embeddings | `BAAI/bge-small-en-v1.5` via `sentence-transformers` | Best score in our comparison, fits every chunk, fast, free, local |
| Vector DB | Chroma (cosine) | Embedded, persistent, stores and filters metadata |
| LLM | Gemini free API via `langchain-google-genai` | Good tool calling at no cost; fallbacks for availability |
| Agent | LangGraph (`StateGraph`, `ToolNode`, `tools_condition`, `InMemorySaver`) | The ReAct pattern from the lab, with conversation memory |
| Time | `datetime` + `zoneinfo` (+ `tzdata` on Windows) | Standard library, any IANA timezone |
| Image embeddings | CLIP `clip-ViT-B-32` via `sentence-transformers` | Images and text in one vector space; small enough for a CPU; free and local |
| App | Streamlit + custom CSS | A chat UI in pure Python; the CSS gives it its own identity and draws the sequence diagrams |
| Live status | `requests` + Discord's Statuspage API | Official, public, no key |
| Image preprocessing | Pillow + PyMuPDF | Pillow for GIF frames, transparency and cropping; PyMuPDF renders SVG with a plain `pip install` on Windows (no system libraries) |

---

## Bonus 1: Images with CLIP

The indexed pages show **45 images** (37 PNG, 3 WebP, 2 SVG, 2 GIF, 1 JPG): screenshots of the Developer Portal, diagrams and game screens. They are embedded with **CLIP** (`clip-ViT-B-32`) into a second Chroma collection, `discord_images` (cosine), and the agent can return them with its answers.

### Why CLIP
- CLIP was trained on 400 million image–caption pairs to put **images and text in the same vector space**: a screenshot of the URL Mapping settings and the sentence "configure a URL mapping" end up close together. A text question can therefore find an image by its **pixels**, not only by its caption.
- `ViT-B/32` is the small CLIP: 512-dimensional vectors, fast enough on a CPU, free and local, like bge-small.
- **A second collection**, because CLIP vectors (512-d, CLIP space) and bge vectors (384-d, bge space) are not comparable and cannot share one index.

### Finding the images
Each chunk's `images` metadata lists the images shown in it (from the cleaning step), so every image is linked to its page, section and URL. Images are written in two ways in the MDX, Markdown `![alt](/images/x.png)` and JSX `<img src="/images/x.webp" alt="..."/>`; the first version only handled Markdown and missed 3 images ([problem 6](#problems-found-by-testing-and-how-they-were-fixed)).

### Preprocessing

| Step | Why |
|---|---|
| **SVG → pixels** (PyMuPDF, 150 dpi) | CLIP needs pixels; both architecture diagrams are SVG vector files |
| **GIF → first frame** | CLIP takes one still image |
| **Transparent background → white** (alpha compositing) | Transparent pixels would otherwise become black |
| **Crop to content**: bounding box of the pixels that differ from the background colour, plus a 10 px margin | CLIP shrinks every image to 224×224. The OAuth SVG renders as a 1275×1650 page with the diagram in a thin strip; cropped to 1199×519, the diagram fills the image |
| Resize, center-crop, normalize | Done by CLIP's own processor |

### Results
8 text questions, each with a known right image:

![CLIP image search test](assets/image_search.png)

| Question | CLIP alone: rank | Text + CLIP: rank | Text + CLIP: top image |
|---|---|---|---|
| configure a URL mapping prefix and target in the developer portal | 2 | **1** | url-mapping-tutorial.png |
| sequence diagram of the OAuth2 flow between the client, iframe, server and API | 2 | **1** | oauth-flow-diagram.svg |
| OAuth consent dialog asking the user to authorize the app | – | – | invite-dialog.png |
| Discord invite that gives a role to a player | – | **1** | community-invite-role.webp |
| chess game victory screen shared in chat | 1 | **1** | chess-victory.png |
| terminal showing the ngrok forwarding address | 1 | **1** | cloudflare-ngrok.png |
| remix the project on Glitch | 1 | **1** | linked-roles-glitch.png |
| mobile phone orientation lock setting | – | **1** | default_orientation_lock_state.png |
| **Right image in the top 3** | **5/8 (62%)** | **7/8 (88%)** | |
| **Right image at rank 1** | 3/8 | **7/8** | |

**CLIP alone** works on visually distinct images (chess board, terminal, Glitch dialog, sequence diagrams; for the OAuth question it first picked the *other* sequence diagram in the docs). It fails on Discord's dark settings screenshots, which all look alike to it because it cannot read their small text.

**CLIP alone also cannot decide *whether* to show an image**: questions unrelated to any picture ("What's today's date?" 0.22, Invalid Shard 0.29, the `.env` question 0.29) scored in the same range as correct matches (0.26–0.34). Any threshold would attach random images or drop good ones.

### Final design: the text search chooses, CLIP ranks
1. The text search returns its 4 sections (as in deliverable 5).
2. The candidates are the images **shown in those sections** (1–4 images per question instead of 45).
3. CLIP ranks the candidates by similarity to the question, using the vectors stored in `discord_images`.
4. `search_discord_docs` adds the top 2 as Markdown images (`![alt](raw GitHub URL)`), **only when the text search is confident** (best similarity ≥ 0.65), so out-of-scope questions get no images.

This combines the strengths of both: the text search knows *which part of the docs* the question is about, CLIP knows *which picture* in that part matches best. The one remaining miss (consent dialog) is a text-search miss: it returned the invite dialog section of User Actions, so the right image was never a candidate.

### In the agent
**User:** *Show me what the URL Mappings settings look like in the Developer Portal.*
**Tools:** `search_discord_docs("URL Mappings Developer Portal")`
**Agent** (excerpt): *"Here is what configuring your URL mappings looks like in the Developer Portal:"*

![Configuring your URL Mapping](https://raw.githubusercontent.com/discord/discord-api-docs/main/images/activities/url-mapping-tutorial.png)

*...followed by the formatting rules and two example mappings (`/` → a cloudflared tunnel, `/api` → `some-api.com`), with 2 source links.*

---

## Bonus 2: Streamlit app

```powershell
streamlit run app.py
```

![The app: a live-status question and its sequence diagram](assets/app.png)

| An answer with an image from the docs (bonus 1) | An out-of-scope question: two searches, both "low match", then an honest answer |
|---|---|
| ![Glitch remix step with the screenshot from the tutorial](assets/app_image_answer.png) | ![Invalid Shard question with two searches](assets/app_out_of_scope.png) |

**What it does**
- A chat with the same agent as the notebook (same tools, prompt, memory and Gemini fallbacks). Each browser session is one conversation (`thread_id`); **New conversation** starts a fresh one.
- **A sequence diagram under every answer** shows how the answer was found: lifelines for *You, Agent, Docs, Clock, Status page*, a solid arrow for each tool call **with its arguments**, a dashed arrow for each result (e.g. "4 sections, 1 image"), and the final answer with the time it took and the Gemini model that answered. Lanes the agent didn't use fade out. This is deliverable 7 (agent traces) built into the interface.
- **Read in the docs** links to the exact sections used, and images from the docs appear inside answers (bonus 1).
- **Live Discord status** in the sidebar (bonus 3), refreshed every minute or on demand.
- Starter questions from the assignment on the empty screen.

**Why it looks the way it does**
- The sequence diagram borrows the visual language of the docs themselves (the OAuth2 and instance-validation sequence diagrams), and it is the app's one bold element: making the agent's reasoning visible is the point of the assignment.
- Cool mist background, navy ink, steel blue for the agent and amber for tool calls; green, amber and red only for status. Schibsted Grotesk for text, JetBrains Mono only for code and tool calls.
- It deliberately does **not** copy Discord's colours or logo: it is an unofficial project, and says so in the sidebar.
- Accessible: text contrast ≥ 4.5:1 (only the labels of unused lanes are deliberately faded), visible keyboard focus, the diagram animation (arrows drawn in order on the newest answer) is skipped when the system asks for reduced motion.

**How it is built**
- `agent_core.py` is the notebook's agent code packaged as a module. It **reuses the index built by the notebook** (`data/chunks.jsonl`, `data/chroma`), so the app starts without re-embedding anything.
- `app.py` loads the agent once per server (`st.cache_resource`), caches the status for 60 s (`st.cache_data`), and renders the diagram as HTML/CSS from the trace returned by `agent_core.ask()`.

---

## Bonus 3: Live Discord status tool

`get_discord_status()` calls Discord's official public status page, [discordstatus.com](https://discordstatus.com), through its Atlassian Statuspage API (`/api/v2/summary.json`, public, no key). It returns the overall status, the components that are not operational, active incidents with their latest update, and scheduled maintenance.

**Why this tool:** the docs explain how Discord *should* behave; they can't say whether the API, gateway or voice are down *right now*. A developer whose Activity suddenly fails needs both: "is it my code, or is Discord having an incident?"

**Design**
- The docstring tells the LLM it is **live data, not documentation**, and when to use it (questions about Discord being down, slow or having issues).
- Two addresses are tried (discordstatus.com, then the same page's statuspage.io address), with an 8 s timeout each. If both fail, the tool **returns a message** telling the agent to send the user to discordstatus.com, instead of raising an error.
- Components that are only groups are skipped, so the count is of real services.
- The app shows the same data in its sidebar.

**Trace**

| Question | Tools called | Answer |
|---|---|---|
| Is Discord having any problems right now? | `get_discord_status()` | *"Discord is currently fully operational. All 32 monitored components are working normally with no active incidents or problems reported."* (live data, 10 December 2026) |
| Is Discord's voice service working right now? (in the app) | `get_discord_status()` | All Systems Operational, all 32 components including voice, link to discordstatus.com (screenshot above) |
