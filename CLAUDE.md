# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A **LangGraph agent scaffold** — a reusable template for building conversational agents with OpenAI and in-memory checkpointing. The reference implementation lives in `agents/vanilla_agent/`. Dependencies are managed via `requirements.txt` at this directory level.

## Environment

Key runtime env vars (read from `.env`):

| Variable | Purpose |
|---|---|
| `OPENAI_API_KEY` | Required for `ChatOpenAI` |
| `LANGCHAIN_API_KEY` | LangSmith tracing (optional) |
| `LANGCHAIN_TRACING_V2` | Tracing toggle |
| `LANGCHAIN_PROJECT` | LangSmith project name |

Settings are loaded once via `common/settings.py:get_settings()` (LRU-cached singleton backed by `pydantic-settings`).

## Running the agent

```powershell
# Activate venv
.\.venv\Scripts\Activate.ps1

# Run the reference agent
python run_vanilla_agent.py
```

`run_vanilla_agent.py` sets `LANGCHAIN_TRACING_V2=true` and `LANGCHAIN_PROJECT=VanillaAgent`, builds the graph, and invokes it with a hardcoded test query (`"Qual é a minha profissão?"`). There are no automated tests.

## Architecture

### Graph flow (`agents/vanilla_agent/graph/builder.py`)

```
START → context → agent → (conditional) → vanilla_agent_tools → agent → END
```

- `StateGraph(State)` compiled with `MemorySaver` for checkpointing
- On build, writes a Mermaid diagram to `graph.mmd` next to the builder file
- `route_after_agent()` returns `"tools"` if the last `AIMessage` has `tool_calls`, else `"end"`

### Dual-mode agent node (`graph/nodes/vanilla_agent_node.py`)

The agent node runs in two distinct modes depending on message history:

- **ReAct step** (last message is not a `ToolMessage`): binds tools via `llm.bind_tools(TOOLS)`, decides whether to call a tool
- **Format step** (last message is a `ToolMessage`): uses `llm.with_structured_output(AgentOutput)` to produce the final typed response

Both modes fill `{user_name}` into the prompt via `.partial()` before invocation.

### Context node (`graph/nodes/context_node.py`)

Runs before the agent — no LLM call. Determines `user_name` from day-of-month parity (even → "Danilo", odd → "Marina") and returns `{"user_name": user_name}`.

### Prompt structure (`agents/vanilla_agent/prompts/vanilla_agent_prompt.py`)

Five XML-sectioned private strings joined into `vanilla_agent_prompt`:
1. `_prmpt_role_objectives` — `<role>` + `<objectives>`
2. `_prmpt_context` — `<context>` with named `<concept>` entries
3. `_prmpt_output_schema` — describes the expected Pydantic output fields
4. `_prmpt_oper_guidelines` — `<tasks_overview>` + `<task>` blocks with `<input>` entries
5. `_prmpt_constraints` — named `<constraint>` entries

The `ChatPromptTemplate` wraps this as a system message + `MessagesPlaceholder("messages")`.

### Schemas (`agents/vanilla_agent/schemas/vanilla_agent_schemas.py`)

- `State(MessagesState)` — extends LangGraph's `MessagesState` (messages handled by `add_messages` reducer); add domain fields here (e.g., `query: str`, `user_name: str`)
- `AgentOutput(BaseModel)` — the structured LLM response; `extra="ignore"` is set

### Tools (`agents/vanilla_agent/tools/vanilla_agent_tool.py`)

`@tool("get_profession")` decorated functions. Docstrings follow `Args / Returns / Notes / Raises` sections. Add concrete tool implementations here and register them in `TOOLS = [...]` in `builder.py`.

### Common utilities (`common/`)

- `settings.py` — `get_settings()` singleton; add new env vars to `Settings` class

## Extending the scaffold

When building a new agent from this template:

1. Copy `agents/vanilla_agent/` → `agents/<new_agent_name>/`; rename files and classes with the new prefix
2. **State** — add typed fields for domain data passed between nodes
3. **AgentOutput** — add fields the LLM must populate via structured output
4. **Prompt** — rewrite the five `_prmpt_*` sections; keep XML structure and `{user_name}` partial pattern
5. **Tools** — implement concrete tools; register them in `TOOLS` in `builder.py`
6. **context_node** — adapt the pre-processing logic or remove the node if not needed
7. **Graph** — add/rename nodes and edges; adjust `route_after_agent` for conditional routing
8. **Settings** — add new env vars to `Settings` in `common/settings.py`

## Invocation pattern (async)

```python
graph = build_notion_read_graph(cfg={"model": "gpt-4.1-mini"})
result = await graph.ainvoke(
    {"query": "...", "messages": []},
    config={"configurable": {"thread_id": "some-thread-id"}},
)
```
