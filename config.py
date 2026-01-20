from datetime import datetime
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Configuration settings for the pipeline"""

    # API Keys
    openai_api_key: str | None = Field(default=None, env="OPENAI_API_KEY")

    # Model settings
    model_name: str = "gpt-4o-mini"
    temperature: float = 0.3
    max_tokens: int = 500
    
    # Data paths (Input)
    input_data_path: str = "data"
    input_file_name: str = "upworthy-archive-confirmatory-packages-03.12.2020.csv"
    json_file_path: str = "data"
    json_file_name: str = "clickability_tests_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".json"

    # Data paths (Output)
    output_data_path: str = "results"
    output_file_name: str = "processing_results_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".json"
    evaluation_file_name: str = "evaluation_results_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".csv"
    
    # Processing settings
    processing_mode: str = "default"
    num_runs: int = 3
    min_variants_per_test: int = 3

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

# Global settings instance
settings = Settings()