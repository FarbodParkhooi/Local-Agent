from pydantic import BaseModel, Field

class SessionSummary(BaseModel):
    summary: str = Field(max_length=500)
    files_touched: list[str]
    tools_used: list[str]
    unresolved: list[str]
    user_prefs: list[str]
