from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    conversation_id: str | None = Field(
        default=None, max_length=36, description="Leave out to start a new conversation"
    )
