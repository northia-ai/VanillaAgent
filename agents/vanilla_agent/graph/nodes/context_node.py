from datetime import datetime
from langchain_core.runnables import RunnableConfig


async def context_node(state, config: RunnableConfig) -> dict:
    """Determines the active user based on the current day (even=Danilo, odd=Marina)."""
    day = datetime.now().day
    user_name = "Danilo" if day % 2 == 0 else "Marina"
    return {"user_name": user_name}
