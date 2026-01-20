# main.py
from pipeline import Pipeline
from config import settings
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from models import ClickabilityTest
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Initialize FastAPI app
app = FastAPI(
    title="AI Pipeline API",
    description="API for rating headlines using an AI-powered pipeline.",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
pipeline = Pipeline()

# Dependency to get pipeline
def get_pipeline():
    return pipeline


# ==================== Routes ====================

@app.get("/")
def root():
    """Health check endpoint."""
    return {
        "message": "AI Pipeline API",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
def health_check():
    """Detailed health check."""
    return {
        "status": "healthy",
        "components": {

        }
    }

# Main entry point for processing queries.
# Im skipping logging here, as Azure Insights captures request logs automatically.
@app.post("/process")
async def process_query(
    query: ClickabilityTest,
    pipeline: Pipeline = Depends(get_pipeline)
):
    """
    Process a user query through the complete pipeline.
    
    Steps:
    1. Validate
    2. Rate Headline
    3. Format Results
    4. Return Response
    
    Returns complete result with all intermediate steps.
    """

# Process the query through pipeline
    result = pipeline.process(query)
    return result

# ==================== Startup/Shutdown ====================

@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    print("\n" + "="*50)
    print("🚀 API Server Starting...")
    print("="*50 + "\n")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    print("\n" + "="*50)
    print("🛑 API Server Shutting Down...")
    print("="*50 + "\n")
