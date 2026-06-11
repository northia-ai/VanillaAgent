import os
import asyncio

# load_dotenv must run before any LangChain import
from dotenv import load_dotenv
load_dotenv()
os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
os.environ.setdefault("LANGCHAIN_PROJECT", "VanillaAgent")

from langchain_core.messages import HumanMessage
from agents.vanilla_agent.graph.builder import build_notion_read_graph


async def main() -> None:
    graph = build_notion_read_graph()

    result = await graph.ainvoke(
        {
            "messages": [HumanMessage(content="Qual é a minha profissão?")],
            "query": "",
        },
        config={"configurable": {"thread_id": "vanilla-agent-test-1"}},
    )

    user_name = result.get("user_name", "?")
    last_message = result["messages"][-1].content

    print(f"user_name : {user_name}")
    print(f"response  : {last_message}")


if __name__ == "__main__":
    asyncio.run(main())
