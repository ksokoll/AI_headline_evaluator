from datetime import datetime, timezone
import random
from models import InputData, ProcessResult

class Processor:
    """Dummy processor that simulates a processing step"""
    
    def __init__(self):
        self.process_timestamp = datetime.now(timezone.utc)
        self.function_output = self._carry_out_function()
    
    def process(self, item: InputData) -> ProcessResult:
        """Process a single input item"""
        print(f"Processing item {item.id}: {item.name}")
        
        return ProcessResult(
            process_timestamp=self.process_timestamp,
            process_result=self.function_output,
            status="completed"
        )
    
    def _carry_out_function(self) -> str:
        """hand back dummy string"""
        return "process complete"
