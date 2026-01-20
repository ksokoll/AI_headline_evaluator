#pipeline.py
from validator import Validator
from processor import Processor
from result_formatter import ResultFormatter
from models import PipelineResult, ClickabilityTest

import logging

logger = logging.getLogger(__name__)

class Pipeline:
    """Orchestrates the processing pipeline"""
    
    def __init__(self):
        self.processor = Processor()
        self.result_formatter = ResultFormatter()
        self.validator = Validator()
        self.process_step = "0_Pipeline"
    
    def process(self, item: ClickabilityTest) -> PipelineResult:
        """Process a single item through the pipeline"""
        # No logging yet, as I do not have a item_id at this point.
        # It will be generated in the validation step.

        # Validate Input data and get item_id

        validated_clickability_test = self.validator.validate(item)

        logger.info("Pipeline started", extra={
            "test_id": validated_clickability_test.test_id
        })
        
        # Run processing step
        process_result = self.processor.process(validated_clickability_test)

        # 2 Format results
        formatted_result = self.result_formatter.format_results(process_result)

        logger.info("Pipeline processing completed", extra={
        "process_step" : self.process_step,
        "test_id": item.test_id,
        "predicted_winner": formatted_result.winner
        })
        
        # Aggregate results
        return PipelineResult(
            test_id=item.test_id,
            vote_distribution=formatted_result.vote_distribution,
            predicted_winner=formatted_result.winner
        )
