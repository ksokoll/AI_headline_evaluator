#validator.py

from config import settings
from models import ClickabilityTest
from ulid import ULID
import logging

logger = logging.getLogger(__name__)

class Validator:
    """Preprocesses data and sets item_id for clickability tests"""

    def __init__(self):
        self.process_step = "1_validation"

    def validate(self, item: ClickabilityTest) -> ClickabilityTest | None:
        """Preprocess a single ClickabilityTest item by treating duplicate headlines 
        and checking variant count, as well as adding a unique id"""

        # Generate ID if not provided. The reason, why I provide a item Id before validation is,
        # that I want to be able to track items that are skipped during preprocessing and also log them as early as possible.
    
        if not item.test_id:
            try:
                item.test_id = str(ULID())
            except Exception as e:
                logger.error(
                "Error generating ULID. Aborting Pipeline.", 
                extra={
                    "process_step" : self.process_step,
                    "test_id": item.test_id, 
                    "variants_count": len(item.variants)
                },
                exc_info=True
                )
                raise RuntimeError("Failed to generate test_id") from e
            # I hand back a runtime error to the pipeline instead of Null, so the pipeline can differenciate the errors, since there
            # can be multiple sources of errors in this module.

        logger.info(
            "Variant validation started.", 
            extra={
                "process_step" : self.process_step,
                "test_id": item.test_id, 
                "variants_count": len(item.variants)
            }
        )

        # Deduplication of headlines
        unique_variants = []
        seen = set()

        for variant in item.variants:
            if variant.headline not in seen:
                unique_variants.append(variant)
                seen.add(variant.headline)
        # No error-handling here, Pydantic already handles empty & Null-strings


        duplicates_found = len(item.variants) - len(unique_variants)
        if duplicates_found > 0:
            logger.warning(
                "Duplicates removed during validation",
                extra={
                    "test_id": item.test_id,
                    "duplicates_count": duplicates_found,
                    "original_count": len(item.variants)
                }
            )
        
        # Skip the test if there are not enough unique variants
        if len(unique_variants) < settings.min_variants_per_test:
            logger.warning(
                "Failed: Insufficient unique variants.",
                extra={
                "process_step" : self.process_step,
                "test_id": item.test_id,
                "unique_variants": len(unique_variants),
                "required": settings.min_variants_per_test
                }
            )
            raise RuntimeError("Failed: Insufficient unique variants.")

        
        logger.info(
            "Validation completed successfully.",
            extra={
                "process_step" : self.process_step,
                "test_id": item.test_id, 
                   "unique_variants_count": len(unique_variants)
            }
        )
        
        result = ClickabilityTest(
        test_id=item.test_id,
        variants=unique_variants
        )
        return result