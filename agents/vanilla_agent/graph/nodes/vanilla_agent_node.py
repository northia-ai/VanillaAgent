# agents/vanilla_agent/graph/nodes/vanilla_agent_node.py
from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict
import logging

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import BaseMessage, ToolMessage, AIMessage

from common.settings import get_settings
from agents.vanilla_agent.prompts.vanilla_agent_prompt import agent_prompt
from agents.vanilla_agent.schemas.vanilla_agent_schemas import AgentOutput
from agents.vanilla_agent.tools.vanilla_agent_tool import get_profession


_s = get_settings()

logger = logging.getLogger(__name__)

TOOLS = [get_profession]

_AGENT_PROMPT_TMPL = ChatPromptTemplate.from_messages(
    [
        ("system", agent_prompt),
        MessagesPlaceholder(variable_name="messages"),
    ]
)

# ============================================================================
# CONTEXT CLASSIFIER AGENT
# ============================================================================


def get_agent_runnable(cfg: dict):
    """Returns an LLM with structured output — used in the final formatting step."""
    model_name = cfg.get("model", "gpt-4o-mini")
    timeout = cfg.get("timeout", 60)

    llm = ChatOpenAI(model=model_name, timeout=timeout, api_key=_s.OPENAI_API_KEY) # type: ignore

    return llm.with_structured_output(
        AgentOutput,
        method="function_calling",
    )


def make_agent_node(
    agent_runnable: Any,
    cfg: dict | None = None,
) -> Callable[[Any, RunnableConfig], Awaitable[Dict[str, Any]]]:
    """
    Dual-mode node:
      - ReAct step  : uses bind_tools to decide whether to call a tool.
      - Format step : uses agent_runnable (with_structured_output) once a tool
                      result is available, producing the final AgentOutput.
    """
    _cfg = cfg or {}
    model_name = _cfg.get("model", "gpt-4o-mini")
    timeout = _cfg.get("timeout", 60)

    _react_llm = ChatOpenAI(
        model=model_name, timeout=timeout, api_key=_s.OPENAI_API_KEY # type: ignore
    ).bind_tools(TOOLS)

    async def context_classifier_node(state: Any, config: RunnableConfig) -> Dict[str, Any]:

        messages: list = state.get("messages", [])
        last = messages[-1] if messages else None

        user_name: str = state.get("user_name", "")
        prompt = _AGENT_PROMPT_TMPL.partial(user_name=user_name)

        try:
            if isinstance(last, ToolMessage):
                # ── Format step: tool result received → structured final answer ──
                chain = prompt | agent_runnable
                formatted: AgentOutput = await chain.ainvoke(state)

                return {"messages": [AIMessage(content=str(formatted.model_dump()))]}
            else:
                # ── ReAct step: decide whether a tool call is needed ──
                chain = prompt | _react_llm
                ai_msg: BaseMessage = await chain.ainvoke(state)

                return {"messages": [ai_msg]}

        except Exception as exc:
            logger.error("Agent node error: %s", exc, exc_info=True)
            return {"messages": state.get("messages", [])}

    return context_classifier_node
