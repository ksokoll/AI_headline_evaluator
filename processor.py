# processor.py
from models import ClickabilityTest, ClickabilityTestResult
from openai import OpenAI
from config import settings
import logging

logger = logging.getLogger(__name__)

class Processor:
    """Generate answer based on input data using OpenAI API"""
    
    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.system_prompt = self._load_system_prompt()
        self.process_step = "2_processor"

    def _load_system_prompt(self) -> str:

        sys_prompt = """You are participating in a headline evaluation study. You will be presented with multiple headline variations for the same article content.
        Your task:
        Evaluate each headline as if you were browsing social media or a news website. Choose the ONE headline that would most likely make you click to read the full article.
        Guidelines:

        Consider which headline captures your attention most effectively
        Think about which headline makes you most curious about the article content
        Evaluate based on your immediate, instinctive reaction - not what you think "should" perform well
        You must select exactly one headline

        Response format:
        Respond with only the number of the headline you would click (e.g., "1", "2", "3", etc.). Do not provide explanations or justifications."""

        return sys_prompt
    
    def process(self, item: ClickabilityTest) -> ClickabilityTestResult:
        """Process a single input item"""

        logger.info(
        "Processor - process method started.", 
        extra={
            "process_step" : self.process_step,
            "test_id": item.test_id
            }
        )

        variants = item.variants

        user_prompt = "Here are the headline options:\n"
        for idx, variant in enumerate(variants, start=1):
            user_prompt += f"{idx}. {variant.headline}\n"
        user_prompt += "Please select the headline number you would click on:"
        
        winners = []

        logger.info(
        "Processor - starting LLM processing", 
        extra={
            "test_id": item.test_id
            }
        )

        for i in range(settings.num_runs):
            try:
                response = self.client.chat.completions.create(
                    model=settings.model_name,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=settings.temperature,
                    max_tokens=settings.max_tokens
                )
            except Exception as e:
                logger.error(
                "Error in LLM API response", 
                extra={
                    "process_step" : self.process_step,
                    "test_id": item.test_id
                },
                exc_info=True
                )
                raise RuntimeError("Error in LLM API response") from e
            try:
                raw_output = response.choices[0].message.content.strip()
                raw_output_parsed = int(raw_output)

                if not (1 <= raw_output_parsed <= len(variants)):
                    raise ValueError (f"Choice {raw_output_parsed} out of range")
                winners.append(int(raw_output_parsed))

                logger.debug(f"LLM response and parsing successful", extra={
                    "process_step" : self.process_step,
                    "test_id": item.test_id,
                    "run": i,
                    "choice": raw_output_parsed
                    }
                )

            except (ValueError, IndexError, AttributeError) as e:
                logger.error("Failed to parse LLM response", extra={
                "process_step" : self.process_step,
                "test_id": item.test_id
                }
                )
                raise RuntimeError("Error in parsing LLM response") from e
 
        logger.info("LLM processing finished.",
        extra={
            "process_step" : self.process_step,
            "test_id": item.test_id
            }
            )

        return ClickabilityTestResult(
            test_id=item.test_id,
            winner_list=winners
        )
