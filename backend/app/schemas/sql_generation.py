from pydantic import BaseModel, Field


class SQLGenerationResult(BaseModel):
    """Structured output the LLM must produce when generating SQL."""

    sql_query: str = Field(..., description="A single read-only SELECT statement answering the question.")
    explanation: str = Field(..., description="A one or two sentence, plain-English explanation of what the query does.")
