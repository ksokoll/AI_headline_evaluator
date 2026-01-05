from processor import Processor
from models import PipelineResult, InputData

class Pipeline:
    """Orchestrates the processing pipeline"""
    
    def __init__(self):
        print("\nInitializing processing pipeline...\n")
        self.processor = Processor()
    
    def process(self, item: InputData) -> PipelineResult:
        """Process a single item through the pipeline"""
        print(f"\n--- Starting pipeline for item {item.id} ---\n")
        
        # Run processing step
        process_result = self.processor.process(item)
        
        print("Pipeline completed.\n")
        
        # Aggregate results
        return PipelineResult(
            item_id=item.id,
            item_name=item.name,
            process_timestamp=process_result.process_timestamp,
            process_result=process_result.process_result,
            status=process_result.status
        )
