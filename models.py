from pydantic import BaseModel, Field
from datetime import datetime

class InputData(BaseModel):
    """Schema for input data items"""
    id: int
    name: str
    value: float

class ProcessResult(BaseModel):
    """Result from a single processing step"""
    process_timestamp: datetime
    process_result: str
    status: str = "completed"

class PipelineResult(BaseModel):
    """Final result from the complete pipeline"""
    item_id: int
    item_name: str
    process_timestamp: datetime
    process_result: str
    status: str
