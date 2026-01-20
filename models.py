from pydantic import BaseModel, Field, field_validator
from datetime import datetime

class Variant(BaseModel):
    """Schema for a variant in an A/B test"""
    headline: str
    variant_id: int | None = None

    @field_validator('headline')
    def validate_headline(cls, v):
        if not v or not v.strip():
            raise ValueError('Headline cannot be empty or whitespace-only')
        return v.strip()

class ClickabilityTest(BaseModel):
    """Schema for a clickability test"""
    test_id: str | None = None
    variants: list[Variant]

class ClickabilityTestResult(BaseModel):
    test_id: str
    winner_list: list[int]

class InputData(BaseModel):
    """Schema for input data items"""
    id: int
    name: str
    value: float

class ProcessResult(BaseModel):
    """Result from a single processing step"""
    #process_timestamp: datetime
    process_result: str
    #status: str = "completed"

class ProcessResult(BaseModel):
    """Processing result."""
    answer: str

class PipelineResult(BaseModel):
    """Final result from the complete pipeline"""
    test_id: str
    predicted_winner: int
    vote_distribution: dict[int, int]

class ResultFormatterOutput(BaseModel):
    """Formats the final result for output"""
    vote_distribution: dict = {}
    winner: int | None = None
