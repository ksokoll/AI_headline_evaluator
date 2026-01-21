# AI Headline Predictor: Development Log

Phases: 3 major phases  
Total: ~50 hours estimated work

## From Research Pipeline to Production API: LLM-Powered A/B Test Prediction

**Author:** Kevin Sokoll  
**Tech Stack:** FastAPI, Pydantic, OpenAI GPT-4o-mini, ULID, Docker, Azure App Service, Azure Container Registry  
**Final Performance:** 85.11% accuracy on 47 real A/B tests, 100% LLM consensus on clear winners

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Phase 1: Research Pipeline & Validation (Jan 12-15)](#phase-1)
3. [Phase 2: Production API Development (Jan 18-19)](#phase-2)
4. [Phase 3: Error Handling & Cloud Deployment (Jan 19-20)](#phase-3)
5. [Lessons Learned](#lessons-learned)
6. [Technical Deep Dives](#technical-deep-dives)
7. [Conclusion](#conclusion)
8. [FAQ](#FAQ)

---

## Executive Summary {#executive-summary}

This is the story of validating whether LLMs can predict human clickability preferences, then building a production API around that capability. Not a research notebook. A **deployed REST API** on Azure handling real-time predictions with proper error handling and request tracking.

**The Question:**  
Can an LLM trained on internet data predict which headline people will click in an A/B test? If yes, could this replace expensive real traffic testing for initial validation?

**The Answer:**  
Yes, with 85.11% accuracy. But more importantly: the LLM shows genuine understanding of clickability mechanics, not just pattern matching. Vote distributions correlate with CTR gaps.  unanimous votes for clear winners, split votes for statistical near-ties.

**The Journey:**  
What started as a batch-processing research pipeline became a lesson in:
- Systematic data quality validation (duplicate detection, variant count checks)
- Architecture transformation (batch processing → single-request REST API)
- Production error handling (fail-fast vs. partial success trade-offs)
- Cloud deployment troubleshooting (port mapping, ACR authentication, environment variables)

**The Result:**  
A public API at `headline-predictor-ksokoll.azurewebsites.net` that processes predictions in 4-5 seconds with comprehensive logging, ULID-based request tracking, and proper HTTP semantics.

Let's dive into how it actually happened.  data quality issues, architectural pivots, and all.

---

## Phase 1: Research Pipeline & Validation (Jan 12-15) {#phase-1}

### Day 1: Baseline Implementation (Jan 12)

Every ML project starts with a hypothesis to validate. Mine: **LLMs internalize clickability patterns from training data and can simulate human click decisions.**

**Business Requirements:**
- Predict A/B test winners without real traffic
- Handle 4-6 headline variations per test
- Quantify uncertainty (vote distributions, not just predictions)
- Scale to evaluation of thousands of tests

**Technical Constraints:**
- No fine-tuning budget (use prompt engineering)
- Must work with historical A/B test data (Upworthy dataset)
- Response consistency critical (need repeated measures)

**Architectural Decisions.  Iteration 1:**

The first critical choice: **Batch Processing Architecture**

```python
# Why batch processing for research?

# Data structure: CSV with test_id grouping
# Goal: Process all 6,191 tests, evaluate accuracy
# No real-time requirement (offline analysis)

for test_id, variants in grouped_tests:
    for run in range(num_runs):
        llm_choice = call_openai_api(variants)
        votes.append(llm_choice)
    winner = max(votes, key=votes.count)
    results.append({"test_id": test_id, "winner": winner})
```

**Rationale:**  
Research prioritizes throughput over latency. Batch processing allows:
- Parallel execution planning
- Progress tracking across thousands of tests
- Result caching between iterations
- Cost optimization (batch API pricing)

**Pipeline v1.0 (Research):**

```
DATA LOADER
    ↓
GROUPING (by test_id)
    ↓
FOR EACH TEST:
    ├── WORKER (LLM API Call)
    │   ├── num_runs iterations
    │   └── Temperature 0.7 (controlled randomness)
    ├── VOTE AGGREGATOR
    │   ├── Count votes per headline
    │   └── Determine winner
    └── RESULTS OUTPUT (JSON)
```

**First Smoke Test:**

```python
# Test ID: 546dd17e26714c82cc00001c (Death Penalty Headlines)
# Variants: 6 headlines about execution costs

Result:
- LLM selected headline #3: "I Was Already Against The Death Penalty..."
- Actual winner: Headline #3 (CTR: 0.87%)
-  Match!
```

**Key Insight:**  
Even single-shot predictions showed promise. But one success proves nothing, I need systematic evaluation.

---

### Day 2-3: Data Quality Crisis (Jan 13-14)

Before scaling to thousands of tests, I built an evaluation pipeline to measure accuracy systematically.

**The Standard Definition:**

Merge LLM predictions with actual A/B test results:

```python
# evaluation.py

def evaluate_predictions(predictions_file, test_data_file):
    # Load predictions (LLM output)
    predictions = load_json(predictions_file)
    
    # Load ground truth (actual CTR data)
    test_data = load_csv(test_data_file)
    
    # Calculate actual winners (highest CTR per test)
    actual_winners = test_data.groupby('test_id').apply(
        lambda x: x.loc[x['ctr'].idxmax(), 'variant_id']
    )
    
    # Compare predicted vs actual
    accuracy = (predictions['winner'] == actual_winners).mean()
    
    return accuracy, detailed_results
```

**First Evaluation Run (53 tests):**

Result: **Accuracy: 75.5%**

But then I looked closer at the data...

**Data Quality Issues Discovered:**

1. **Single-Variant "Tests":**
   ```
   Test ID: xyz123
   Variants: 1
   
   This isn't an A/B test :(
   ```
   **Fix:** Filter `min_variants >= 2`

2. **Duplicate Headlines:**
   ```
   Test ID: 546e620026714cd2dd000091
   Variant 1: "Identical Headline" (CTR: 0.5%)
   Variant 2: "Identical Headline" (CTR: 0.8%)
   
   Data corruption: Same headline, different CTRs?
   ```
   **Fix:** Detect and remove duplicates

3. **Empty Impressions:**
   ```
   Variant 3: CTR = 0.0% (0 clicks / 0 impressions)
   
   Never shown to users.  not a real variant
   ```
   **Fix:** Filter variants with impressions > 0

**Data Cleaning Pipeline:**

```python
def preprocess_tests(df):
    # Remove single-variant tests
    df = df.groupby('test_id').filter(lambda x: len(x) >= 2)
    
    # Detect duplicate headlines per test
    duplicates = df.groupby('test_id').apply(
        lambda x: x['headline'].duplicated().any()
    )
    
    # Remove tests with duplicates
    clean_tests = df[~df['test_id'].isin(duplicates[duplicates].index)]
    
    return clean_tests

# Before: 53 tests
# After: 47 clean tests
```

**Re-evaluation (47 clean tests):**

Result: **Accuracy: 80.0%** (20/25 on subset)

**Key Learning:**  
Data quality issues hide in aggregate metrics. Manual inspection of failures reveals systematic problems.

---

### Day 4-5: The CTR Gap Discovery (Jan 14-15)

With clean data, I ran the **full evaluation** (47 tests, 3 runs each).

**Final Results:**

```
Total Tests: 47
Correct Predictions: 40
Accuracy: 85.11%
Errors: 7
```

But accuracy alone doesn't tell the full story. I dug into why the model failed.

**CTR Gap Analysis:**

```python
# Calculate CTR difference between winner and runner-up
def calculate_ctr_gap(test_data):
    sorted_ctrs = test_data.sort_values('ctr', ascending=False)
    winner_ctr = sorted_ctrs.iloc[0]['ctr']
    second_ctr = sorted_ctrs.iloc[1]['ctr']
    return winner_ctr.  second_ctr

# Analyze gap distribution by correctness
correct_gaps = gaps[predictions == actuals]
incorrect_gaps = gaps[predictions != actuals]
```

**Results:**

| Metric | Correct Predictions | Incorrect Predictions |
|--------|--------------------|-----------------------|
| Mean CTR Gap | 0.3463 (34.6 pp) | 0.1149 (11.5 pp) |
| Median CTR Gap | 0.2133 (21.3 pp) | 0.0599 (6.0 pp) |
| Gap Ratio | **3.0x larger** | Baseline |

**All 7 errors occurred at CTR gaps < 0.4%**
- 5 errors at gaps < 0.1% (statistical near-ties)
- 2 errors at gaps 0.1-0.4% (weak signals)

**The Insight:**

LLM failures aren't random. They correlate with test difficulty. When humans barely prefer one headline over another (0.06% CTR difference), the LLM also struggles.

**Vote Distribution Validation:**

```
Test with 0.5% gap:
Vote distribution: {1: 3} (unanimous)
Result:  Correct

Test with 0.06% gap:
Vote distribution: {1: 2, 2: 1} (split)
Result: ✗ Incorrect (but shows uncertainty!)
```

**Key Finding:**  
The model internalizes not just which headline wins but how decisively. Vote distributions quantify confidence.

**Established Threshold:** CTR gap ~0.4% is the "difficulty boundary"
- Above 0.4%: LLM predicts reliably
- Below 0.1%: Statistical coin flip (LLM and humans struggle)

---

## Phase 2: Production API Development (Jan 18-19) {#phase-2}

### Day 6: Architecture Redesign (Jan 18)

Research validated the approach. Now the question: **How do we productionize this?**

**The Problem:**

Batch processing doesn't translate to an API:
```python
# Research code
for test in tests:  # Loops through CSV
    result = process(test)

# API requirements
@app.post("/process")
def predict(test):  # Single request
    return process(test)
```

**Architectural Transformation Required:**

| Component | Batch Version | API Version |
|-----------|---------------|-------------|
| Input | CSV files | JSON request body |
| Processing | Loop all tests | Single test |
| Output | JSON file | HTTP response |
| ID Generation | Optional | Required (tracking) |
| Error Handling | Log and continue | Abort and return 500 |

**Architecture v2.0 (Production API):**

```
HTTP REQUEST (JSON)
    ↓
FASTAPI ENDPOINT
    ↓
VALIDATOR
    ├── Generate ULID
    ├── Remove duplicates
    └── Check min variants
    ↓
PROCESSOR
    ├── Construct prompt
    ├── Call LLM (num_runs times)
    └── Parse responses
    ↓
RESULT FORMATTER
    ├── Aggregate votes
    └── Determine winner
    ↓
HTTP RESPONSE (JSON)
```

**Key Design Decisions:**

**1. ULID Instead of UUID**

```python
# UUID (standard)
test_id = "a3c8f9d2-4b7e-4a1c-9f2d-8e6b3d5c1a7f"
# Random, unsortable, no timestamp

# ULID (chosen)
test_id = "01KF97YQWFPS0YW95SQBAK3AQQ"
# Sortable, timestamped, globally unique
```

**Rationale:**  
Production debugging requires tracing requests chronologically. ULIDs sort alphabetically = chronologically. Used by GitHub, Stripe for the same reason.

**2. Pydantic for Validation**

```python
# Why Pydantic instead of manual validation?

class Variant(BaseModel):
    headline: str
    
    @field_validator('headline')
    def validate_headline(cls, v):
        if not v or not v.strip():
            raise ValueError('Headline cannot be empty')
        return v.strip()

# Automatic benefits:
#.  FastAPI integration (auto API docs)
#.  Type safety (IDE autocomplete)
#.  Runtime validation (fail fast)
#.  HTTP 422 responses (field-level errors)
```

**3. Stateless Service Components**

```python
# Singleton pattern
class Pipeline:
    def __init__(self):
        self.processor = Processor()  # Created once at startup
        self.validator = Validator()
        self.formatter = ResultFormatter()

# Why?
#.  Reuse OpenAI client (connection pooling)
#.  No per-request initialization overhead
#.  Components are stateless (no request data stored)
```

---

### Day 7: Component Implementation (Jan 19)

**Validator Module:**

```python
class Validator:
    def validate(self, item: ClickabilityTest). > ClickabilityTest:
        # Generate ID first (enables logging from start)
        if not item.test_id:
            item.test_id = str(ULID())
        
        logger.info("Validation started", extra={
            "test_id": item.test_id,
            "variants_count": len(item.variants)
        })
        
        # Deduplication (preserve order)
        unique_variants = []
        seen = set()
        for variant in item.variants:
            if variant.headline not in seen:
                unique_variants.append(variant)
                seen.add(variant.headline)
        
        duplicates_found = len(item.variants).  len(unique_variants)
        if duplicates_found > 0:
            logger.warning("Duplicates removed", extra={
                "duplicates_count": duplicates_found
            })
        
        # Minimum variant check
        if len(unique_variants) < settings.min_variants_per_test:
            logger.warning("Validation failed: insufficient variants")
            raise RuntimeError("Insufficient unique variants")
        
        logger.info("Validation completed successfully")
        return ClickabilityTest(test_id=item.test_id, variants=unique_variants)
```

**Design Patterns Applied:**
- **Early ID generation:** Enables logging before validation completes
- **Structured logging:** `extra={}` fields queryable in Azure Insights
- **Fail-fast validation:** RuntimeError aborts request immediately
- **Trust chain:** No defensive null checks (Pydantic guarantees non-null)

**Processor Module:**

```python
class Processor:
    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.system_prompt = self._load_system_prompt()
    
    def process(self, item: ClickabilityTest). > ClickabilityTestResult:
        # Construct user prompt
        user_prompt = "Here are the headline options:\n"
        for idx, variant in enumerate(item.variants, start=1):
            user_prompt += f"{idx}. {variant.headline}\n"
        user_prompt += "Please select the headline number you would click on:"
        
        winners = []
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
                
                # Parse response (manual, not Pydantic)
                raw = response.choices[0].message.content.strip()
                choice = int(raw)
                
                # Validate range
                if not (1 <= choice <= len(item.variants)):
                    raise ValueError(f"Choice {choice} out of range")
                
                winners.append(choice)
                logger.debug("LLM run successful", extra={"run": i, "choice": choice})
                
            except Exception as e:
                logger.error("LLM processing failed", exc_info=True)
                raise RuntimeError("Error in LLM API response") from e
        
        return ClickabilityTestResult(test_id=item.test_id, winner_list=winners)
```

**Why Manual Parsing Over Pydantic JSON Mode?**

Considered:
```python
# Option A: Pydantic JSON mode
response_format={"type": "json_object"}
prompt: "Respond with JSON: {\"choice\": <number>}"
parsed = LLMResponse(**json.loads(response.content))

# Option B: Manual parsing (chosen)
choice = int(response.content.strip())
```

**Decision:** Manual parsing

**Rationale:**
- Response is trivial (single integer)
- Pydantic JSON mode adds LLM output complexity (must generate valid JSON)
- Can fail if LLM returns `{choice: 3}` instead of `{"choice": 3}`
- Three-line parsing clearer than forcing structured output

**When Pydantic JSON Would Make Sense:**
- Complex responses: `{"choice": 3, "confidence": 0.8, "reasoning": "..."}`
- Multiple fields to validate
- Reusable response schemas

---

## Phase 3: Error Handling & Cloud Deployment (Jan 19-20) {#phase-3}

### Day 8: Production Error Handling (Jan 19)

Research code assumes happy paths. Production code assumes **everything fails**.

**Error Handling Strategy: Separation of Responsibility**

```
Module Level (Validator, Processor, Formatter):
├── Own their errors
├── Throw meaningful exceptions
└── Log with context

Pipeline Level:
├── Orchestrates only
├── No try/except (lets exceptions propagate)
└── Logs workflow milestones

FastAPI Level:
├── Catches all exceptions
├── Converts to HTTP responses
└── Returns 500 with error detail
```

**The Strict Mode Decision:**

**Question:** What happens when an LLM run fails to parse?

**Option A: Partial Success (Considered)**
```python
for i in range(num_runs):
    try:
        choice = parse_llm_response(response)
        winners.append(choice)
    except:
        logger.warning("Run failed, skipping")
        continue  # Keep processing

# After loop
if len(winners) < min_successful_runs:
    raise RuntimeError("Insufficient successful runs")
```

**Option B: Strict Mode (Chosen)**
```python
for i in range(num_runs):
    try:
        choice = parse_llm_response(response)
        winners.append(choice)
    except:
        logger.error("Parsing failed")
        raise RuntimeError("Error parsing LLM response")
        # Immediately abort entire request
```

**Decision:** Strict Mode

**Rationale:**
- Guarantees data quality: `winner_list` always has exactly `num_runs` entries or fails
- Simpler validation logic: No threshold checks downstream
- Appropriate for MVP scope: Full success or full failure, no degraded states
- Clear semantics: All runs must succeed or request fails

**Trade-off Acknowledged:**
- Lower availability (single failure kills request)
- But higher data integrity (no ambiguous partial results)

**Logging Strategy:**

```python
# Process step taxonomy
validator.process_step = "1_validation"
processor.process_step = "2_processor"
formatter.process_step = "3_result_formatter"
pipeline.process_step = "0_pipeline"

# All logs include process_step + test_id
logger.info("Step completed", extra={
    "process_step": "1_validation",
    "test_id": "01KF97YQ..."
})
```

**Why This Matters:**

In Azure Application Insights:
```sql
-- Query all validation errors
traces
| where customDimensions.process_step == "1_validation"
| where severityLevel == "Error"

-- Query specific request
traces
| where customDimensions.test_id == "01KF97YQ..."
| order by timestamp asc
```

**Structured logging enables:**
- Hierarchical filtering (all errors in processor step)
- Request tracing (follow single test_id through pipeline)
- Performance analysis (duration per step)

---

### Day 9: Docker & Azure Deployment (Jan 20)

**Deployment Path:**

```
Local Development
    ↓
GitHub Repository
    ↓
Docker Containerization
    ↓
Azure Container Registry (ACR)
    ↓
Azure App Service
    ↓
Production URL (Public)
```

**Dockerfile Design:**

```dockerfile
FROM python:3.13-slim

WORKDIR /app

# System dependencies (minimal)
RUN apt-get update && apt-get install. y curl && \
    rm. rf /var/lib/apt/lists/*

# Python dependencies (layer caching)
COPY requirements.txt .
RUN pip install. -no-cache-dir. r requirements.txt

# Application code (changes frequently)
COPY . .

# Health check (Azure uses this)
HEALTHCHECK. -interval=30s. -timeout=10s. -start-period=5s. -retries=3 \
    CMD curl. f http://localhost:8000/health || exit 1

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Why This Configuration?**

1. **Base Image:** `python:3.13-slim`
  .  Matches local development (consistency)
  .  ~450MB vs. ~1GB for full image (size optimization)

2. **Layer Caching Strategy:**
   ```
   COPY requirements.txt  ← Changes rarely
   RUN pip install        ← Cached until requirements change
   COPY .                 ← Changes frequently
   ```
   Rebuilds only re-install dependencies if `requirements.txt` changes.

3. **Health Check:**
  .  Azure App Service calls `/health` every 30 seconds
  .  3 consecutive failures → container restart
  .  Enables auto-healing in production

**Local Docker Test:**

```bash
# Build
docker build. t headline-predictor .

# Run
docker run. d. p 8000:8000. -env-file .env. -name headline-api headline-predictor

# Test
curl http://localhost:8000/
```

**Critical Issue Encountered:**

```bash
$ curl http://localhost:8000/
curl: (7) Failed to connect to localhost port 8000

$ docker ps
PORTS: 8000/tcp  # ← Missing 0.0.0.0:8000->8000/tcp
```

**Root Cause:** Forgot `-p 8000:8000` flag (port mapping)

**Fix:**
```bash
docker stop headline-api
docker rm headline-api
docker run. d. p 8000:8000. -env-file .env. -name headline-api headline-predictor
```

**Lesson:** Always verify port mapping in `docker ps` output.

---

**Azure Deployment Steps:**

**1. Create Resource Group:**
```bash
az group create \
 . -name headline-predictor-rg \
 . -location westeurope
```

**2. Create Azure Container Registry:**
```bash
az acr create \
 . -resource-group headline-predictor-rg \
 . -name headlinepredictor \
 . -sku Basic

# Enable admin credentials
az acr update. -name headlinepredictor. -admin-enabled true
```

**3. Push Image to ACR:**
```bash
az acr login. -name headlinepredictor
docker tag headline-predictor headlinepredictor.azurecr.io/headline-predictor:latest
docker push headlinepredictor.azurecr.io/headline-predictor:latest
```

**4. Create App Service:**
```bash
# Create plan
az appservice plan create \
 . -name headline-predictor-plan \
 . -resource-group headline-predictor-rg \
 . -is-linux \
 . -sku B1

# Create web app
az webapp create \
 . -resource-group headline-predictor-rg \
 . -plan headline-predictor-plan \
 . -name headline-predictor-ksokoll \
 . -deployment-container-image-name headlinepredictor.azurecr.io/headline-predictor:latest
```

**5. Configure Environment Variables:**
```bash
az webapp config appsettings set \
 . -resource-group headline-predictor-rg \
 . -name headline-predictor-ksokoll \
 . -settings OPENAI_API_KEY="sk-proj-..."
```

**Production Troubleshooting:**

**Issue 1: ACR Authentication Failed**
```
Error: Cannot access ACR 'headlinepredictor' because admin credentials are disabled
```

**Fix:**
```bash
az acr update. -name headlinepredictor. -admin-enabled true
az acr credential show. -name headlinepredictor
# Configure credentials in Azure Portal
```

**Issue 2: Container Not Starting**
```
Container logs: Error loading OPENAI_API_KEY
```

**Fix:** Environment variables in App Service Settings (not .env file in container)

**Production Validation:**

```bash
# Health check
curl https://headline-predictor-ksokoll.azurewebsites.net/
# → {"message": "AI Pipeline API", "status": "running", "version": "1.0.0"}

# Full prediction test
curl. X POST https://headline-predictor-ksokoll.azurewebsites.net/process \
 . H "Content-Type: application/json" \
 . d '{
  "variants": [
    {"headline": "First Option"},
    {"headline": "Second Option"}
  ]
}'

# → {
#   "test_id": "01KF97YQWFPS0YW95SQBAK3AQQ",
#   "predicted_winner": 2,
#   "vote_distribution": {"2": 3}
# }
```

**DEPLOYMENT SUCCESSFUL**

---

## Lessons Learned {#lessons-learned}

### 1. Data Quality Checks Before EDA Pay Off

Hidden issues in aggregate metrics:
- Single-variant "tests" (not real A/B tests)
- Duplicate headlines with different CTRs (data corruption)
- Variants with zero impressions (never shown)

**Lesson:** Manual inspection of errors reveals systematic data problems that aggregate accuracy hides.

---

### 2. Feature Grouping Improves Comprehension

CTR gap analysis revealed pattern:
- All errors at gaps < 0.4%
- Correct predictions had 3x larger gaps
- Vote distributions correlate with test difficulty

**Lesson:** Analyzing errors by categories (gap ranges) surfaces insights invisible in overall accuracy.

---

### 3. Architecture Transformation Requires Full Redesign

Batch processing ≠ REST API:
- CSV loops → Single request processing
- File I/O → JSON request/response
- Optional IDs → Required tracking (ULID)
- Log and continue → Fail fast

**Lesson:** Production systems require rethinking component boundaries, not just refactoring code.

---

### 4. Stateless Services Are Easier to Reason About

One thing I learned pretty quickly: keeping components stateless makes everything simpler. The Processor, Validator, and Formatter get created once when the server starts up, then handle all requests without storing anything request-specific in `self`.

This means:
- Each call is completely independent
- No weird state cleanup logic needed
- Error handling stays straightforward (nothing to reset)
- You can scale horizontally without worrying about shared state

The pattern is basically: stateless service objects that do stateful request processing. Sounds contradictory but works really well in practice.

---

### 5. Error Handling Philosophy Actually Matters

I spent way too long thinking about error handling strategies. Should the system keep going if one LLM run fails? Or abort the whole request?

Went with strict mode (abort everything) because:
- **Pro:** You always get complete data or nothing.  no weird partial results
- **Pro:** Validation logic stays simple (no threshold checks)
- **Con:** One failure kills the entire request (lower availability)

In hindsight, this was the right call for an MVP. If this were handling millions of requests, I'd probably reconsider and allow some failures. But for a portfolio project? Data quality beats availability.

---

### 6. Logging Is a Product Feature, Not an Afterthought

Structured logging saved me so many times during debugging. Every log includes:
- Request tracking via ULID across all modules
- Workflow filtering with the `process_step` taxonomy thing
- Timestamps for performance analysis

The key insight: production debugging is basically impossible without good logs. You can't attach a debugger to a running container in Azure. Logs are your only window.

Should have invested in this earlier honestly. Added it in day 7 and immediately wished I'd done it from the start.

---

### 7. Sometimes Manual Parsing Just Works Better

I had to decide whether to use Pydantic's JSON mode for parsing LLM responses. The LLM returns a simple string like "3" and I need to convert it to an integer.

I could have forced the LLM to return JSON: `{"choice": 3}` and validated with Pydantic. But that felt like over-engineering for a single integer. Three lines of code vs. adding complexity to the prompt and hoping the LLM generates valid JSON every time?

Therefore, I went with manual parsing. Sometimes the pragmatic solution beats the architecturally pure one.

---

### 8. Docker Is Worth It (Eventually)

Docker was kind of a pain to learn initially. Debugging containers, understanding port mapping (forgot the `-p` flag, spent 20 minutes wondering why nothing worked), optimizing image sizes, figuring out layer caching...

But the payoff is real: "works in container" actually means "works in production." No more "works on my machine" excuses.

Main lessons:
- Use slim base images (saved ~500MB)
- Layer caching matters (dependencies before code)
- Port mapping issues will get you (always check `docker ps`)

---

### 9. Environment Config for Local + Cloud

I had to make the same code work locally (`.env` file) and in Azure (system environment variables).

Solution was simple:
```python
env_file_required = False
```

Pydantic tries to load `.env` if it exists, otherwise falls back to system vars. Same code, zero changes between environments. This should probably be the default behavior honestly.

---

## Technical Deep Dives {#technical-deep-dives}

### Deep Dive 1: ULID vs. UUID for Request Tracking

UUID are standard, i tried out ULIDs as they are  a bit smaller and contain a timestamp.

Here is a production log with UUIDs:

```
[ERROR] Request a3c8f9d2... failed
[ERROR] Request 8e6b3d5c... failed
[ERROR] Request 4b7e4a1c... failed

Question: Which one failed first?
Answer: No idea from the IDs alone
```

ULIDs look a bit better:

```python
ULID()  # 01KF97YQWFPS0YW95SQBAK3AQQ
```

The first 10 characters are a timestamp which makes them sortable chronologically instead of alphabetically.

Same debugging scenario:
```
[ERROR] Request 01KF97YQWF... failed
[ERROR] Request 01KF97YQXR... failed
[ERROR] Request 01KF97YQZN... failed

Sort alphabetically and you get chronological order. Simple.
```

Implementation is straightforward:
```python
from ulid import ULID

if not item.test_id:
    item.test_id = str(ULID())
```

---

### Deep Dive 2: Pydantic @field_validator vs. Manual Checks

How to validate empty headlines? Two options:

**Option A: Do it in business logic**
```python
for variant in item.variants:
    if not variant.headline or not variant.headline.strip():
        logger.warning("Empty headline")
        continue  # skip it
```

Problems with this:
- Validation happens after request parsing (late)
- Fails silently (just logs, doesnt reject)
- User gets no feedback about which field was wrong

**Option B: Pydantic model validator**
```python
class Variant(BaseModel):
    headline: str
    
    @field_validator('headline')
    def validate_headline(cls, v):
        if not v or not v.strip():
            raise ValueError('Headline cannot be empty')
        return v.strip()
```

This is way better because:
- Validates immediately when parsing the request (fail fast)
- FastAPI automatically returns HTTP 422 with detailed errors
- Business logic can trust the data (no defensive checks needed)

User experience:
```http
POST /process
{"variants": [{"headline": ""}]}

Response: 422 Unprocessable Entity
{
  "detail": [{
    "loc": ["body", "variants", 0, "headline"],
    "msg": "Headline cannot be empty",
    "type": "value_error"
  }]
}
```

The philosophy is "validate once, at the entry point".  Pydantic handles it at the API boundary, everything downstream just trusts it.

Exception: business rules like minimum variant count or duplicate detection still need manual validation because theyre context-dependent.

---

### Deep Dive 3: Strict Mode vs. Partial Success

This was probably the biggest architectural decision. What happens when an LLM run fails?

Scenario:
```
Run 1: "3" → valid
Run 2: "five" → parsing fails
Run 3: "2" → valid
```

**Option A: Keep going (partial success)**

```python
winners = []
for i in range(num_runs):
    try:
        choice = parse_response(response)
        winners.append(choice)
    except:
        continue  # skip failed run

if len(winners) < min_successful_runs:
    raise RuntimeError("Not enough successful runs")

return ClickabilityTestResult(winner_list=winners)
```

This means `winner_list` length varies and thedownstream code has to handle variable lengths. Vote distributions become messy.  is `{1: 1}` from 1 run or did the others fail?

**Option B: Strict mode (all or nothing)**

```python
for i in range(num_runs):
    try:
        choice = parse_response(response)
        winners.append(choice)
    except:
        raise RuntimeError("Parsing failed")
        # abort everything
```

Any failure kills the whole request. But you are guaranteed: `winner_list` has exactly 3 entries or the request failed.

I went with strict mode because of simpler code for the portfolio project, avoiding partial results and because parsing results are rare anyway.

In a real high-volume production system you would probably want partial success with retry logic and all that which would be overkill right now.

---

## Conclusion {#conclusion}

Weird, this project ended up being more about production engineering than machine learning :D But it was definately a nice lesson.

The ML part, so getting an LLM to predict headlines actually, worked pretty well from the start. 85% accuracy on real A/B tests, vote distributions that correlate with test difficulty. Amazing!

The hard parts were more the cleaning (duplicate headlines, single variant tests), but also transforming the whole tool from batch to REST API.
Also the error handling and getting the logging right (choosing the correct logging level, meaningful error messages, deciding for an architecture, where to set logs to not make it too complicated..)

**Final numbers:**
- Accuracy: 85.11% (40/47 tests)
- Response time: 4-5 seconds for 3 LLM runs
- Deployment: public Azure endpoint, always-on

**What worked:**
- Stateless service components (makes scaling easier)
- ULID for request tracking (chronological debugging)
- Pydantic validation at entry point (fail fast)
- Strict mode error handling (simpler code)

**What I would d do differently:**
- Add logging from day 1 instead of day 7
- Maybe consider partial success mode for higher availability

The system actually works in production, which was the goal. Not just a demo that looks good in screenshots :)

If you're building something similar, hope this helps avoid some of the pitfalls. Data quality issues especially, always inspect your errors manually, aggregate metrics seem to hide problems.

Thanks for reading!

---

## Repository & Contact

**Code:** [github.com/ksokoll/AI_headline_evaluator](https://github.com/ksokoll/AI_headline_evaluator)  
**Author:** Kevin Sokoll ([@ksokoll](https://github.com/ksokoll))  
**Live API:** `https://headline-predictor-ksokoll.azurewebsites.net`  
**Docs:** `https://headline-predictor-ksokoll.azurewebsites.net/docs`

Questions or feedback? Open an issue on GitHub or reach out on [LinkedIn](https://www.linkedin.com/in/kevin-sokoll-51a492179/).

---

**Built for production, not perfection.**

## FAQ
1. When would I give up the strict mode in result aggregation step and why?
   
   Answer: I would give up strict mode once the system moves from MVP or internal tooling into a high-availability or user-facing environment, where partial results are better than no result at all, but maybe using success thresholds rather than ditching stricness altogether.
2. How would you operationalize confidence? Right now it is missing
   
   Answer: Using the confidence score reported back by the model would not be sufficient, I would rather check vote count (for example 3:0 vutes = confident, 2:1 vote = medium), and then transcend that into a numeric value.
3. How would you add a second LLM that disagrees?
   
   Answer: This kind of check is quite popular. Best would be to include a second agent with a purposefully different trole and incentives. If they disagree, this can be a signal. They could be run independetly, and the results then compared, which would give also hints sabout confidence.
4. What happens if the model drifts, for example when the model gets updated or changed?
   
   Answer: That will happen for sure, for that some kind of stat-serialization is necessary, to compare current results vs historical results. Also possible would be canarian technique, meaning a pre-set of reference prompts "benchmark" and then obeserving week over week if the benchmark gets worse.
5. How would you cap cost per request?
    
   Answer: Use cheap models (as they are strong enough for this use case), build up on confidence (more iterations only when confidence is low or medium)

---

## Repository & Contact

**Code:** [github.com/ksokoll/AI_headline_evaluator](https://github.com/ksokoll/AI_headline_evaluator)  
**Author:** Kevin Sokoll ([@ksokoll](https://github.com/ksokoll))  

**Questions? Feedback?**  
Open an issue on GitHub or reach out via [LinkedIn](https://www.linkedin.com/in/kevin-sokoll-51a492179/).

---

**Built for production, not perfection.**

---

# END OF PROJECT LOG

**Detailed Timeline:**

```
(Day 1)
├── Research Pipeline v1.0
│   ├── Batch processing architecture
│   ├── CSV data loading
│   └── First successful prediction (death penalty headlines)

(Days 2-3)
├── Data Quality Crisis
│   ├── Single-variant test detection
│   ├── Duplicate headline discovery
│   ├── Data cleaning pipeline implementation
│   └── Dataset reduction: 53 → 47 clean tests

(Days 4-5)
├── Full Evaluation & Analysis
│   ├── Final accuracy: 85.11% (40/47)
│   ├── CTR gap discovery (3.0x difference)
│   ├── Error pattern analysis (all errors < 0.4% gap)
│   └── Vote distribution correlation validation

(Day 6)
├── Production Architecture Redesign
│   ├── Batch → REST API transformation
│   ├── ULID decision (vs. UUID)
│   ├── Pydantic validation strategy
│   └── Stateless component design

(Day 7)
├── Component Implementation
│   ├── Validator (ULID, dedup, min variant check)
│   ├── Processor (LLM calls, parsing, error handling)
│   ├── ResultFormatter (vote aggregation)
│   └── Pipeline (orchestration)

(Day 8)
├── Error Handling & Logging
│   ├── Strict mode decision
│   ├── Exception hierarchy (RuntimeError with messages)
│   ├── Structured logging (process_step, test_id)
│   └── Azure Insights integration planning

(Day 9)
├── Docker Containerization
│   ├── Dockerfile design (layer caching)
│   ├── Local testing (port mapping issue resolved)
│   └── Health check implementation
│
├── Azure Deployment
│   ├── Resource group creation
│   ├── Azure Container Registry setup
│   ├── Image push to ACR
│   ├── App Service configuration
│   ├── Environment variable setup
│   └── Production validation (SUCCESSFUL)
```
