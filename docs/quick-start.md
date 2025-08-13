# Quick Start Guide

This guide will help you get started with the project.

## Prerequisites

- Python 3.11+
- AWS CLI (only for future integration tests)
- AWS IAM permissions to invoke Bedrock Titan v2 and Amazon Bedrock Claude LLMs for the sanitizer.

## Installation

1. **Create & activate virtualenv**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements/base.txt
   pip install -r requirements/dev.txt
   ```

3. **Set environment variables**
   ```bash
   export OPENSEARCH_HOST="your-collection.us-east-1.aoss.amazonaws.com"
   export INDEX_NAME="bleblubla-genai"
   export AWS_REGION="us-east-1"
   export TERMS_TABLE_NAME="terms_catalog"
   export BEDROCK_MODEL_ID="amazon.titan-embed-text-v2:0"
   ```

4. **(Optional) Run lint & tests**
   ```bash
   make lint
   pytest -q
   ```

### Minimal Embedding + Search Example

```python
from embeddings import EmbeddingsPipeline

pipeline = EmbeddingsPipeline(
    opensearch_host="your-collection.us-east-1.aoss.amazonaws.com",
    index_name="bleblubla-genai"
)
pipeline.setup_indices()

candidate = {
    "id": "candidate-001",
    "name": "Emily White",
    "title": "Senior Python Developer",
    "title_history": [
        { "title": "Senior Python Developer", "years_experience": 6 }
    ],
    "skills": ["Python", "Django", "AWS"],
    "location": "New York, NY",
    "certifications": [
        {
            "term_id": "cert_csm",
            "term_name": "Certified Scrum Master",
            "experience": 2,
            "term_pref": "required"
        }
    ]
}
result = pipeline.process_entity("candidate", candidate)
print("Processed:", result["success"])

matches = pipeline.search_similar(
    query_text="Python developer with Django experience",
    entity_type="candidate",
    k=5,
    min_score=0.8
)
for m in matches:
    print(f"{m['entity_id']} score={m['score']:.3f}")
```

## Testing

Run the full unit test suite (offline):

```bash
pytest -q     # unit tests only, runs offline
```


### Run only term-related tests

```bash
# Unit tests for the terms package only
pytest -k terms -q

# Hitting real DynamoDB (requires env vars + RUN_DDB_TESTS=1)
RUN_DDB_TESTS=1 pytest -k terms -q
```

### Run Neptune mapping helper tests

```bash
# Unit tests for the mapping helpers that convert Neptune records
# to flat `entity_data` dicts used by the pipeline
pytest tests/neptune -q
```

### Run the sanitizer unit tests only

```bash
pytest tests/terms/test_sanitizer_llm.py -q
```

These are the sanitizer & text‑builder tests. They use in‑memory fakes for both the TermsCatalog and the Bedrock LLM
client, so they run completely offline.

The fake TermsCatalog used in unit tests automatically indices every
synonym/acronym so look-ups by raw term succeed.






---
**CI note**: Pull requests must keep overall coverage ≥ 25 %. Run `pytest --cov` locally to verify.
