# result_formatter.py
from models import ResultFormatterOutput, ClickabilityTestResult
import logging

logger = logging.getLogger(__name__)

class ResultFormatter:
    """Formats the final result for output"""

    def __init__(self):
        self.process_step = "3_result_formatter"

    def format_results(self, item = ClickabilityTestResult) -> ResultFormatterOutput:
        """Format the results into a vote distribution and determine the winner"""

        vote_distribution: dict[int, int] = {}
        for winner in item.winner_list:
            if winner in vote_distribution:
                vote_distribution[winner] += 1
            else:
                vote_distribution[winner] = 1

        overall_winner = max(vote_distribution, key=vote_distribution.get)
        # Error handling consideration: Since the processor and pydantic models guarantees that the winner_list is popupated correctly,
        # we do not need to apply a redundant error handling here.

        logger.info(
        "Result Formatter - process method finished.", 
        extra={
            "process_step" : self.process_step,
            "test_id": item.test_id,
            "winner": overall_winner
            }
        )

        return ResultFormatterOutput(
            vote_distribution=vote_distribution,
            winner=overall_winner
        )