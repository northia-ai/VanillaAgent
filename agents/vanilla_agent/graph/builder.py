# agents/vanilla_agent/graph/builder.py
from __future__ import annotations
from langgraph.graph import END, StateGraph, START
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import AIMessage

from agents.vanilla_agent.schemas.vanilla_agent_schemas import State

from agents.vanilla_agent.graph.nodes.context_node import context_node
from agents.vanilla_agent.graph.nodes.vanilla_agent_node import (
    get_agent_runnable,
    make_agent_node,
    TOOLS,
)


def route_after_agent(state) -> str:
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and last.tool_calls:
        return "tools"
    return "end"


def build_notion_read_graph(cfg: dict | None = None, deps: dict | None = None):
    cfg = cfg or {}

    # Agent Runnable (with_structured_output — for final formatted answer)
    agent_runnable = get_agent_runnable(cfg)
    agent_node = make_agent_node(agent_runnable, cfg)

    # Graph
    builder = StateGraph(State)

    # Nodes
    builder.add_node("context", context_node)
    builder.add_node("agent", agent_node) # type: ignore
    builder.add_node("vanilla_agent_tools", ToolNode(TOOLS))

    # Edges
    builder.add_edge(START, "context")
    builder.add_edge("context", "agent")
    builder.add_conditional_edges("agent", route_after_agent, {"tools": "vanilla_agent_tools", "end": END})
    builder.add_edge("vanilla_agent_tools", "agent")

    # Checkpointer
    checkpointer = MemorySaver()

    graph = builder.compile(checkpointer=checkpointer)

    # Display (Mermaid)
    try:
        with open("./agents/vanilla_agent/graph/graph.mmd", "w", encoding="utf-8") as f:
            f.write(graph.get_graph(xray=True).draw_mermaid())
    except Exception:
        pass

    return graph
