# Pipeline Template - Barebones

A minimal, production-ready pipeline template using OOP and Pydantic validation.

## Structure

```
📁 pipeline_template/
  📁 data/
    📄 input.jsonl          # Sample input data
  📄 config.py              # Configuration settings
  📄 data_loader.py         # Loads and validates input data
  📄 models.py              # Pydantic data models
  📄 processor.py           # Processing logic (dummy implementation)
  📄 pipeline.py            # Pipeline orchestrator
  📄 main.py                # Entry point
  📄 README.md              # This file
```

## Components

### DataLoader
- Reads JSONL files from configured path
- Validates data against Pydantic schemas
- Returns list of validated objects

### Processor
- Dummy processing module
- Demonstrates timestamp tracking and employee assignment
- Extensible for actual business logic

### Pipeline
- Orchestrates the processing flow
- Coordinates between components
- Aggregates results

### Models (Pydantic)
- `InputData`: Schema for input items
- `ProcessResult`: Output from processor
- `PipelineResult`: Final pipeline output

## Usage

```bash
python main.py
```

## Extending the Template

### Adding a New Processor

1. Create new processor class in separate file:
```python
from models import InputData, ProcessResult
from datetime import datetime, timezone

class NewProcessor:
    def __init__(self):
        self.timestamp = datetime.now(timezone.utc)
    
    def process(self, item: InputData) -> ProcessResult:
        # Your logic here
        return ProcessResult(...)
```

2. Add to pipeline:
```python
class Pipeline:
    def __init__(self):
        self.processor1 = Processor()
        self.processor2 = NewProcessor()
    
    def process(self, item: InputData):
        result1 = self.processor1.process(item)
        result2 = self.processor2.process(item)
        # Aggregate results
```

### Modifying Input Schema

Edit `models.py`:
```python
class InputData(BaseModel):
    id: int
    name: str
    your_field: str
    another_field: float
```

Update `data/input.jsonl` accordingly.

## Features

✅ Pydantic validation  
✅ Type hints throughout  
✅ Modular architecture  
✅ Easy to extend  
✅ Production-ready patterns  

## Requirements

```
pydantic>=2.0
```
