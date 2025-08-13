=======
# BleBluBla GenAI Pipeline

> **RAG-powered candidate and job matching system using Amazon Bedrock and OpenSearch**

## 🎯 Overview

This project implements a production-grade Retrieval-Augmented Generation (RAG) system for BleBluBla's candidate and job matching platform. The system converts candidate profiles and job postings into vector embeddings using Amazon Bedrock, stores them in OpenSearch Serverless, and provides semantic search capabilities for intelligent matching.

### Key Features

- **🤖 AI‑Powered Matching**: Amazon Bedrock Titan *Embed‑Text‑v2* for semantic understanding
- **🔍 Vector Search**: OpenSearch Serverless for fast, scalable similarity search
- **🧹 Inline Term Sanitisation & Governance**: fast cache‑first canonicalisation backed by Bedrock + DynamoDB, with industry‑aware acronym handling.
- **🧪 Comprehensive Testing**: Unit, integration, and performance tests


## 🏗️ Architecture

![alt text](docs/architecture.png)

*Diagram shows the target architecture.*

## 🚀 Quick Start

### Installation

1. **Clone & virtualenv**
   ```bash
   git clone https://github.com/dinocloud/bleblubla-genai.git
   cd bleblubla-genai
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements/base.txt
   pip install -r requirements/dev.txt
   ```

3. **Export environment variables**
   (For local tests you can point to a real or dummy host; embedding/model calls require Bedrock access.)
   ```bash
   export OPENSEARCH_HOST="your-collection.us-east-1.aoss.amazonaws.com"
   export INDEX_NAME="bleblubla-genai"
   export AWS_REGION="us-east-1"
   # optional
   export BEDROCK_MODEL_ID="amazon.titan-embed-text-v2:0"
   export LOG_LEVEL="INFO"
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
    "location": "New York, NY"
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

## 📁 Project Structure

```bash
bleblubla-gen-ai/
├── .coveragerc                    # Config for code coverage reports, omitting specific files.
├── .flake8                        # Configuration for the Flake8 linter, defining line length and ignored errors.
├── .gitignore                     # Specifies intentionally untracked files to ignore (e.g., venv, pycache).
├── Makefile                       # Defines development automation commands (e.g., install, test, lint).
├── README.md                      # Main project documentation with overview, architecture, and setup instructions.
├── mypy.ini                       # Configuration for the MyPy static type checker.
├── pyproject.toml                 # Defines project metadata, dependencies, and build system configuration.
├── pytest.ini                     # Configuration for Pytest, defining test paths, markers, and logging.
│
├── app/                           # Source code for serverless applications (Lambda).
│   ├── .gitignore
│   ├── README.md
│   ├── function/
│   │   └── lambda_function.py       # Main handler for a simple "Hello World" Lambda function.
│   ├── layer/
│   │   ├── python/
│   │   │   ├── dynamodb_utils.py    # Example utility for DynamoDB operations.
│   │   │   └── utils.py             # Shared utility functions for the Lambda Layer.
│   │   └── requirements.txt         # Python dependencies for the Lambda Layer.
│   ├── package_function.sh          # Script to package the Lambda function code into a ZIP file.
│   └── package_layer.sh             # Script to package the Lambda Layer and its dependencies.
│
├── docs/                            # Project documentation files.
│   ├── architecture.md              # Detailed explanation of the system architecture.
│   ├── architecture.png             # Visual diagram of the system architecture.
│   ├── neptune_data_dictionary.md   # Defines how Neptune graph data is mapped to flat dictionaries.
│   └── quick-start.md               # Guide for getting started with the project.
│
├── requirements/                    # Project Python dependencies.
│   ├── base.txt                     # Core production dependencies.
│   ├── dev.txt                      # Additional dependencies for development and testing.
│   └── lambda.txt                   # Dependencies specific to the Lambda functions.
│
├── src/                             # Main application source code for the RAG pipeline.
│   ├── embeddings/                  # Core RAG pipeline components.
│   │   ├── __init__.py
│   │   ├── bedrock_embeddings.py    # Client for generating text embeddings using Amazon Bedrock Titan.
│   │   ├── embeddings_pipeline.py   # Main orchestrator for the entity processing and embedding pipeline.
│   │   ├── opensearch_client.py     # Client for vector operations in OpenSearch Serverless.
│   │   ├── schema.yaml              # Defines the OpenSearch index schema and entity mappings.
│   │   └── text_builder.py          # Converts entity data into formatted text for embedding.
│   │
│   ├── lambdas/                     # AWS Lambda function source code.
│   │   └── embed_and_index/
│   │       ├── __init__.py
│   │       └── lambda_function.py   # Main handler for processing Neptune events and indexing in OpenSearch.
│   │
│   ├── llm/
│   │   └── bedrock_client.py        # Low-level client for making calls to Bedrock LLMs.
│   │
│   ├── neptune/
│   │   └── neptune_client.py        # Utility functions to map Neptune graph records to Python dictionaries.
│   │
│   ├── prompts/
│   │   └── prompts.txt              # Contains the prompt templates used for the LLM sanitizer.
│   │
│   └── terms/                       # Components for term sanitization and governance.
│       ├── __init__.py
│       ├── models.py                # Pydantic models for terms (RawTermIn, CanonicalTerm, TermRecord).
│       ├── sanitizer_llm.py         # Implements the catalog-first term sanitizer with a Bedrock LLM fallback.
│       └── terms_catalog_client.py  # High-level client for the DynamoDB `terms_catalog` table.
│
├── terraform/                         # Infrastructure as Code (IaC) using Terraform.
│   ├── envs/
│   │   └── develop/                 # Terraform configuration for the 'develop' environment.
│   │       ├── .terraform.lock.hcl  # Locks dependency versions for consistent `terraform init`.
│   │       ├── backend.tf           # Configures the S3 backend for storing Terraform state.
│   │       ├── data.tf              # Data sources for Terraform (e.g., retrieving secrets).
│   │       ├── locals.tf            # Defines local variables for the develop environment.
│   │       ├── main.tf              # Main entrypoint for the develop environment, instantiating modules.
│   │       ├── outputs.tf           # Declares output values for the develop stack (e.g., ARNs, endpoints).
│   │       ├── secrets.tf           # Placeholder for managing secrets.
│   │       ├── terraform.tfvars     # Input variables for the develop environment.
│   │       └── variables.tf         # Declares input variables for the develop environment.
│   │
│   └── modules/                     # Reusable Terraform modules for creating AWS resources.
│       ├── ecs/                     # Module for creating an ECS cluster and services.
│       ├── main/                    # Main module for core resources like Lambda, DynamoDB, S3, SQS.
│       ├── neptune/                 # Module for creating an Amazon Neptune cluster.
│       └── opensearch/              # Module for creating an OpenSearch Serverless collection.
│
└── tests/                              # Test suite for the application.
    ├── __init__.py
    ├── conftest.py                    # Pytest fixtures and configuration shared across tests.
    ├── test_integration.py            # Integration tests that require real AWS services.
    ├── embeddings/                    # Tests for the embeddings module.
    │   ├── __init__.py
    │   ├── test_bedrock_client.py
    │   ├── test_opensearch_client.py
    │   ├── test_pipeline.py
    │   └── test_text_builder.py
    ├── fixtures/                      # Shared test data and fixtures.
    │   ├── job_event.json
    │   └── sample_data.py
    ├── lambdas/                       # Tests for the Lambda functions.
    │   └── test_embed_and_index.py
    └── terms/                         # Tests for the term sanitization module.
        ├── test_models.py
        ├── test_sanitizer_llm.py
        └── test_terms_catalog_client.py
```
## 🧪 Testing

```bash
# All unit tests (no AWS resources required)
pytest -q
```

### Integration Tests (requires AWS)

To run the integration suite, which validates the pipeline against real AWS services, use the `make` command. This requires active AWS credentials and the `OPENSEARCH_HOST` environment variable to be set.

The command will automatically load variables from a `.env` file if it exists.

```bash
# Run the integration test suite
make test-integration
```

### Only the Terms catalog tests

```bash
# Run just the tests under tests/terms/
pytest -k terms -q

# Against real DynamoDB (integration):
RUN_DDB_TESTS=1 pytest -k terms -q
```

### Sanitizer tests (offline)

```bash
pytest tests/terms/test_sanitizer_llm.py -q
```

The suite stubs both the DynamoDB catalog and the Bedrock LLM, so no AWS
credentials are required.

The fake TermsCatalog used in unit tests automatically indices every
synonym/acronym so look-ups by raw term succeed.

The Lambda specific tests can be run directly:

```bash
pytest tests/lambdas/test_embed_and_index.py -q
```

### Local Pipeline Execution
To run a complete, local test of the embeddings pipeline from end-to-end (sanitization -> text building -> document creation), you can execute the test_pipeline.py script.

This script demonstrates the full flow using real clients but can be configured to point to local stubs or real AWS services via environment variables.

Prerequisites:

Ensure development dependencies are installed:

```bash
pip install -r requirements/dev.txt
```

Execution:

```bash
# Run the local pipeline test script
python test_pipeline/test_pipeline.py
```

## 🚧 Development

### Code Quality

```bash
# Format code
make format

# Run linting
make lint

# Type checking
mypy src/
```

## 🏭 Production Deployment

### Environment Setup

1. **Development Environment:**
   - Automatic deployment on `develop` branch
   - Uses smaller OpenSearch instances
   - Reduced monitoring thresholds

2. **Production Environment:**
   - Manual approval required
   - Full monitoring and alerting
   - Auto-scaling enabled

### Deployment Process

```bash
# Deploy to development
git push origin develop

# Deploy to production (requires approval)
git push origin main

# Manual deployment
gh workflow run "Test and Deploy" --ref main -f environment=prod
```

### Monitoring

- **CloudWatch Metrics**: Pipeline performance, error rates
- **OpenSearch Dashboards**: Search analytics, index health
- **Lambda Insights**: Function performance, cold starts
- **Custom Alarms**: DLQ messages, stream lag, error rates

### Lambda: embed_and_index 

| Aspect | Description |
|--------|-------------|
| Purpose | Transform Neptune (or test) events into vectorized OpenSearch docs |
| Supported events | `INSERT`, `MODIFY` → upsert; `REMOVE` → delete |
| Inputs | Neptune-like record set (`Records` via SQS or `test_records`) |
| Outputs | Status JSON with per-record success/failure and metrics |
| Caching | Lazy cached `EmbeddingsPipeline` & transformer per invocation context |
| Metrics | `ProcessedRecords`, `FailedRecords`, `ProcessingDuration`, `SuccessRate` |
| Errors | Partial failures return HTTP 207; all failures → 500 |
| Env Vars | `OPENSEARCH_HOST`, `INDEX_NAME`, `AWS_REGION`, `BEDROCK_MODEL_ID` (optional), `LOG_LEVEL` |

## 📊 Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `AWS_DEFAULT_REGION` / `AWS_REGION` | AWS region | `us-east-1` | ✅ |
| `OPENSEARCH_HOST` | OpenSearch Serverless collection endpoint | — | ✅ |
| `INDEX_NAME` | Target OpenSearch index name | — | ✅ |
| `BEDROCK_MODEL_ID` | Embedding model ID (Titan v2) | `amazon.titan-embed-text-v2:0` | ⛔ (optional) |
| `LOG_LEVEL` | Logging verbosity | `INFO` | ⛔ |

### Schema Configuration

Edit `src/embeddings/schema.yaml` to customize:
- Entity field mappings
- OpenSearch index settings
- Vector dimensions and similarity functions

## 🔧 Troubleshooting

### Common Issues

1. **Bedrock Access Denied**
   ```bash
   # Ensure Bedrock model access is enabled
   aws bedrock list-foundation-models --region us-east-1
   ```

2. **OpenSearch Connection Failed**
   ```bash
   curl -i "https://${OPENSEARCH_HOST}/_cluster/health"
   ```

3. **Lambda Timeout**
   - Check embedding batch sizes
   - Monitor CloudWatch logs
   - Adjust timeout settings in Terraform

### Debug Mode

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Enable detailed logging
pipeline = EmbeddingsPipeline(
    opensearch_host="your-host",
    debug=True
)
```
### Development Guidelines

- **Code Style**: Follow PEP 8, use Black formatter
- **Testing**: Minimum 80% coverage for new code
- **Documentation**: Update README and docstrings
- **Type Hints**: Use type annotations for all functions

## 📚 Documentation

- [Quick Start Guide](docs/quick-start.md)
- [Architecture Deep Dive](docs/architecture.md)
- [Neptune Data Dictionary](docs/neptune_data_dictionary.md)
- [Pipeline Workflow](docs/pipeline_workflow.md)
- [SQS Event Specification](docs/sqs_event_specification.md)

## 👥 Team

**DinoCloud Development Team**
- Project Manager: Matias Cabrera
- AI Engineer: Juan Pablo Martinez 
- Technical Leader: Angel Ramos
- Data Engineer & DevOps Engineer: Ever Argollo

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/dinocloud/bleblubla-genai/issues)
- **Discussions**: [GitHub Discussions](https://github.com/dinocloud/bleblubla-genai/discussions)
- **Slack**: #dinocloud-bleblubla
>>>>>>> other/develop
