## How It Works: The Ingestion Pipeline Workflow

This section breaks down the end-to-end data ingestion and embedding process, highlighting the key scripts and functions responsible for each step as described in the architecture.

The entire workflow is triggered when a new or updated entity (Candidate or Job Posting) event is processed.

**0. Schema Definition: The Central Blueprint**
The entire pipeline is governed by a central configuration file that acts as the single source of truth for our data structure. It defines how data is indexed, what fields are required, and how vectors should be handled.
* **File**: `src/embeddings/schema.yaml`
* **Role**:
    * **Index Mapping (`mappings`)**: Specifies the data type for each field (e.g., `keyword`, `text`, `knn_vector`).
    * **Vector Search Configuration**: Defines the vector `dimension` (1024, to match the Titan model), the search algorithm (`hnsw`), and the similarity metric (`cosinesimil`).
    * **Index Settings (`settings`)**: Activates the vector search functionality with `index.knn: true`.

**1. Lambda Trigger and Orchestration**
The process begins when the `embed_and_index` Lambda function is invoked. The handler's primary role is to extract records from the event and delegate the core logic to the main pipeline orchestrator, which immediately loads the schema.
* **File**: `src/lambdas/embed_and_index/lambda_function.py`
* **Function**: `lambda_handler()` initializes the `EmbeddingsPipeline`, which loads the configuration from `schema.yaml`.

**2. Term Sanitization (Cache-First)**
For each entity, the first step is to sanitize its raw terms (like skills, certifications, etc.). The system employs a "cache-first" strategy, querying our authoritative `terms_catalog` in DynamoDB to find existing canonical terms. This is fast and cost-effective.
* **File**: `src/terms/sanitizer_llm.py`
* **Function**: `LLMSanitizer.sanitize_terms()` calls `TermsCatalogClient.batch_lookup_by_raw_type()` to query DynamoDB.

**3. LLM Fallback for New Terms**
If a term is not found in the DynamoDB catalog (a "cache miss"), the sanitizer falls back to a Bedrock Large Language Model (LLM). The LLM corrects, expands, and canonicalizes the term, returning a structured JSON object. If the term is validated with high confidence, it's saved back to the DynamoDB catalog for future lookups.
* **Files**:
    * `src/terms/sanitizer_llm.py`: Orchestrates the fallback.
    * `src/llm/bedrock_client.py`: Handles the actual API call to Bedrock.
    * `src/prompts/prompts.txt`: Contains the instructions given to the LLM.

**4. Text Construction for Embedding**
Once all terms are sanitized, a rich text payload is constructed. The `TextBuilder` understands the expected entity structure (e.g., fields for candidates vs. jobs) based on the definitions in the schema.
* **File**: `src/embeddings/text_builder.py`
* **Function**: `TextBuilder.build_text()` assembles the final string that will be vectorized, ensuring it aligns with the fields defined in `schema.yaml`.

**5. Vectorization with Amazon Titan**
The constructed text payload is sent to Amazon Bedrock to generate a high-dimensional vector embedding. The pipeline ensures the vector's dimension matches what is specified in `schema.yaml`.
* **File**: `src/embeddings/bedrock_embeddings.py`
* **Function**: `BedrockEmbeddingClient.embed_text()` returns a 1024-dimension vector, as configured in the `embedding` field of the schema.

**6. Indexing in OpenSearch Serverless**
Finally, the generated vector and its metadata are stored in OpenSearch. The `OpenSearchVectorClient` uses `schema.yaml` as a blueprint to create the index if it doesn't exist, ensuring that the field types and vector search settings are correctly applied.
* **File**: `src/embeddings/opensearch_client.py`
* **Function**: `OpenSearchVectorClient.create_index()` reads the `mappings` and `settings` directly from the schema file to configure OpenSearch. `upsert_vector()` then writes the final document, which conforms to this structure.