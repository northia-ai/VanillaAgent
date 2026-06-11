from pydantic import BaseModel, Field
from langgraph.graph import MessagesState


class AgentOutput(BaseModel):
    """Structured LLM output — final formatted response."""
    model_config = {
        "extra": "ignore",
    }
    name: str = Field(description="The user's name")
    profession: str = Field(description="The user's profession")
    ai_response: str = Field(description="A natural language response to the user incorporating their name and profession")


class State(MessagesState):
    """Graph state — MessagesState provides messages: Annotated[list, add_messages]."""
    query: str
    user_name: str
