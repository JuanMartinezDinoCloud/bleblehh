# BleBluBla Gen-AI – System Architecture (v2 with Term Sanitization)

_Last updated: 2025-07-21_

## System Components

The solution is organized into two near-independent pipelines that **share data through an OpenSearch vector collection** and now incorporates an **inline term sanitization & governance layer**:

1. **Embedding & Storage** – Streams *raw* Job / Candidate mutations from Amazon Neptune, sanitizes / canonicalizes their skill & taxonomy terms, generates embeddings and indices vectors in OpenSearch Serverless.
2. **Semantic Search** – Serves user queries from the Django app, embedding the query, executing k-NN + filters, and asking an LLM for natural-language match explanations.
3. **Term Governance** – A lightweight *inline* sanitizer plus an evolving *batch* enrichment process to keep a DynamoDB `terms_catalog` consistent and reduce LLM usage.

## Architecture

![Architecture](architecture.png)

## Process description

### 1 Embedding & Storage — Near-Real-Time Ingestion

| #   | Component | Action | Why it matters |
|-----|-----------|--------|----------------|
| 1   | **ECS Django App** | Creates/updates a **`JobPosting`** or **`Candidate`** with raw terms **plus assertive metadata**:<br>• **Jobs**: per-term `requirement_level` (`required`, `preferred`, `will_train`) and any stated experience (`years_required`, `some_experience`).<br>• **Candidates**: per-term `years_experience`, `last_date_used`, and intent flags (`dont_match`, `match_me`, `want_to_learn`).<br>Writes entities and these term-attribute pairs to **Amazon Neptune** as properties on edges:<br>`(:JobPosting)-[:REQUIRES {level, years_required}]→(:Term)` and `(:Candidate)-[:HAS_EXPERIENCE {years_experience, last_used, dont_match, want_to_learn}]→(:Term)`. | Captures business-critical constraints and preferences at source so they survive the whole pipeline (sanitization, KG filters, explainability). |
| 1.1 | **Video Capture (ECS App + S3 + Transcribe)** | **[ON SARVES' SIDE]** Same app handles video: upload → S3 (optional) → AWS Transcribe → basic cleanup → reuse sanitizer (6a) → persist canonical terms/relations in Neptune. | One pipeline for text & video; no extra Lambdas; video terms flow into KG + vectors. |
| 1.2 | **Industry Inference (Sarves Taxonomy)** | **[ON SARVES’ SIDE]** **Runs inside the ECS Django App.**<br>1) Grab **job description text** and **employer_name**.<br>2a) **Cache-first**: check a DynamoDB `industry_cache` (key: `employer_name + hash(JD_text)`).<br>2b) **If miss**: call Sarves’ classifier (`POST /classify/industry`) → `{industry_ids[], confidence}`; fallback to Bedrock LLM if needed.<br>3) **Persist in Neptune**: add `industry_ids[]`, `employer_name` to the node and optional `(:JobPosting)-[:IN_INDUSTRY]->(:Industry)` edges.<br>4) Pass `industry_ids[]` forward to **6a** for acronym disambiguation. | Prevents re-classifying identical content and gives the sanitizer industry context to resolve acronyms/terms correctly. |
| 2   | **Amazon Neptune** | Persists the change and emits a CDC record to **Neptune Streams** containing the *raw* properties. | Ordered, immutable mutation log. |
| 3   | **Neptune Streams** | Retains events for 24 h. | Durable, replayable hand-off. |
| 4   | **Lambda `StreamProducer`** | Batch-pulls stream events (≤ 1 000), publishes **one SQS message per entity** to **`rag-index-queue`**; stores the last **`commitNum`** in a **DynamoDB checkpoint**. | Guarantees **at-least-once** delivery and safe replay. |
| 5   | **SQS `rag-index-queue` + DLQ** | Buffers & retries; poison messages land in the DLQ. | Absorbs bursts, isolates bad events. |
| 6a | **LLM-Driven Term Sanitisation** (inside **`EmbedAndIndex`**) | 1. **Input**: each raw term + `term_type` + optional `industry_ids[]` **and (when present)** the per-term attributes captured in step 1 (levels, years, intents).<br>2. **Lookup** `(term, term_type, industry)` or any synonym/acronym in `terms_catalog`.<br> • **Hit** → reuse canonical term.<br> • **Miss** → Bedrock LLM `{raw_term, term_type, industry_context}` expands acronyms, normalises, canonicalises, verifies type. It **does not alter the assertive attributes**; they are passed through untouched.<br> → Returns `{canonical_term, synonyms[], industries[], validated_type, confidence}`.<br>3. **Validation**: `confidence ≥ 0.80` & `validated_type == term_type` → upsert approved record (canonical + synonyms/acronyms + industries). Ambiguous/low → `pending_review` or drop.<br>4. Build `canonical_terms[]` (keep the original per-term attributes alongside each canonical term).<br>5. If empty → reject record. | Industry-aware, acronym-safe cleaning while preserving business attributes like “Required” or “5 years”. |
| 6b  | **Lambda `EmbedAndIndex`** | 1. Consume sanitized payload (canonical_terms **+ per-term attributes**).<br>2.Call `build_text()` to build `text_content` from canonical terms, structured fields, and graph context; optionally surface levels/experience so the LLM explanation can reference them.<br>3. Embed with Titan v2 (1024-D).<br>4. Call `upsert_vector()` to upsert into OpenSearch `(bleblubla-vec)` including metadata:<br> • `canonical_terms[]` **with `{term_id, type, level/years/...}`**<br> • `raw_terms[]`, `term_mappings_meta[]`, `graph_relationships[]`.<br>5. Emit CW metrics. | Keeps the vector doc semantically rich and queryable on those attributes. |
| 7   | **OpenSearch Serverless** | Stores vectors & metadata with k-NN. | Millisecond semantic retrieval. |
| **8** | **DynamoDB `terms_catalog`** | Authoritative taxonomy: `{ term_id, canonical, type, status, synonyms[], industries[], confidence, created_at, updated_at }` + GSI on `type` (and optional GSI on `industries`). | O(1) lookups for sanitizer/UI; stores industry scope to disambiguate acronyms. |

### 2 Semantic Search (Pipeline)

| #   | Component| Action| Why it matters|
|-----|------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| A   | **ECS Django App**| Calls both:<br>• `/search/free-text/jobs` or `/search/free-text/candidates` for ad-hoc free-text search.<br>• `/match/jobs-to-candidate` or `/match/candidates-to-job` for entity matching flows.<br>• **[ON SARVES' SIDE]** **Offers “reach more candidates” / “notify me” upsell actions in the UI** based on returned results.| One unified entrypoint for users (web/app). Enables monetizable actions (outreach, alerts) directly from the search flow.|
| B1  | **Lambda `GraphRAGSearch`**| Handles free-text GraphRAG queries:<br>1. **Sanitize & parse** via Bedrock LLM → extract `{ canonical_term, term_id, type }`.<br>2. **Text-to-query** (Bedrock LLM) → transform text into a Gremlin/Cypher-like graph query.<br>3. **Graph traversal** (Neptune) → retrieve relevant nodes & relationships.<br>4. **Enrich** query: combine text snippets + graph paths into an augmented prompt, then call build_text() to create the final text payload.<br>5. **Embed** via Bedrock Titan.<br>6. **k-NN + graph-based re-ranking** in OpenSearch via `search_similar_vectors()`.<br>7. **LLM call to explain** each match using `{ query, canonical_terms[], graph_paths, score }`.| Precise graph reasoning + semantic ranking with explainability.|
| B2  | **Lambda `SearchJobs` / `SearchCandidates`** | Handles entity matching (jobs↔candidates):<br>1. **Sanitize & parse** via Bedrock LLM → extract `{ canonical_term, term_id, type }`.<br>2. **Embed** query via Bedrock Titan.<br>3. *k-NN (k = 50) + structured filters via search_similar_vectors() (`canonical_terms.term_id IN …`).<br>4. **LLM call to explain** each match using `{ query, canonical_terms[], graph_paths, score }`.| Fast semantic retrieval for classic job/candidate queries.|
| B3  | **KG Filter Resolution & Completion Loop** *(after B1/B2.1 sanitize, before k-NN)* | **1. KG Constraint Resolution:** Resolve constraints like “≥ X years on Term T in Location Y” via Neptune edges/attributes.<br>**2. Data Completion Loop:** Missing critical attributes trigger inline/async questions; responses update Neptune and re-index.<br>**3. Graph Path Injection:** Pass the exact paths used for filtering to the LLM for transparent explanations.| Ensures filters are **KG-aware**, fills data gaps proactively, and captures the exact **graph rationale** for ranking and analytics.  |
| **B4** | **Alt Suggestions & Proactive Matching** *It will not be taken yet* | **Recommendation mode:** Run a second scoring profile (e.g., “higher pay”, “closer to you”, “no experience required”, “high employer engagement”). Reuse sanitize → KG resolution → k-NN pipeline with tweaked weights/filters.<br>**Async fan-out:** On new jobs/candidate updates, trigger this pipeline and push alerts to matching profiles (SNS/EventBridge or Django task queue).<br>**Explainability:** LLM message like “This might interest you because pay is higher, it’s nearby, and you already qualify.” | Drives engagement and discovery. Turns passive data updates into proactive matches and notifications. Monetizable hooks (outreach services) fit naturally here.|
| C   | **OpenSearch Serverless**|  Returns document IDs, similarity scores, canonical-term facets, and optionally graph context snippets.| Millisecond k-NN for ranking across large pools.                                                                                                                                      |
| D   | **Django App**| **[ON SARVES' SIDE]** Hydrates full details from Neptune (or cache) and renders JSON/HTML results, including GraphRAG explanations. **Also orchestrates sending notifications / messages when users opt-in (“notify me”, “reach out for me”).**| Centralizes presentation and user actions. Keeps the same UX for synchronous search and asynchronous recommendations.                                                                 |
---


### Why both a Knowledge Graph (Neptune) **and** OpenSearch?

**Neptune (KG) — “Who qualifies and why?”**  
- Stores rich, typed relationships (person ↔ term, years of experience, location, etc.).  
- Lets us apply hard constraints (≥ X years on Term T, in Location Y) and trace the exact path that justifies a match.  
- Provides provenance: every edge/attribute is auditable.

**OpenSearch — “Who fits best and how fast?”**  
- Delivers millisecond k-NN over embeddings for free-text relevance.  
- Combines semantic similarity with lightweight filters and facets.  
- Scales horizontally for large candidate/job pools.

**How they work together**  
1. **Sanitize & map query → term_ids / constraints.**  
2. **KG filters & enriches:** Neptune checks rules, fills gaps, and returns the eligible set + graph paths.  
3. **OS ranks:** OpenSearch orders that set by semantic similarity and returns top-K.  
4. **Explain:** We pass the KG paths to the LLM so explanations cite real nodes/edges (“because you have 5 years in Python…”).

Result: **Precision + Relevance + Explainability** in one pipeline.

### 3 Term Governance (Conceptual Layers) 

| Layer | Purpose | Now handled by |
|-------|---------|----------------|
| **LLM Canonicaliser** | _Single prompt_ performs: normalisation, deduplication, canonical mapping & type verification **with industry context** | **Bedrock LLM** (confidence-scored) |
| **Catalog Lookup** | Fast O(1) retrieval of approved terms **(+ industry-scoped synonyms/acronyms)** | **DynamoDB `terms_catalog`** |
| **Confidence & Audit** | Persist provenance for every canonicalisation | store `method="llm"`, `confidence`, `version`, `industries[]` in catalog & index |
---

## 4 · Indexed Document Shape (OpenSearch) – examples

Below are the **actual JSON documents** produced by the `EmbeddingsPipeline` after passing through
`map_candidate_record` / `map_job_posting_record` → `build_text` → `upsert_vector`.

### 📄 Candidate document

```jsonc
{
  "entity_id": "candidate-123",
  "entity_type": "candidate",
  "text_content": "Jane Doe is a Senior Python Developer …",
  "embedding": [/* 1024 floats */],
  "metadata": {
    "name": "Jane Doe",
    "title": "Senior Python Developer",

    // aggregate of every time she held that title
    "title_history": [
      { "title": "Senior Python Developer", "years_experience": 7, "indexed_at": "2025-07-18T12:34:56Z" }
    ],

    "skills": ["Python Developer", "Amazon Web Services", "Team Lead"],
    "location": "Seattle, WA",

    "certifications": [
      {
        "term_id": "cert_csm",
        "term_name": "Certified Scrum Master",
        "experience": 2,
        "term_pref": "required",
        "indexed_at": "2025-07-18T12:34:56Z"
      }
    ],
    "shifts": [
      {
        "experience": 1,
        "term_pref": "Day",
        "add_comments": "Morning only",
        "indexed_at": "2025-07-18T12:34:56Z"
      }
    ],
    "employment_types": [
      {
        "experience": null,
        "term_pref": "Full-time",
        "indexed_at": "2025-07-18T12:34:56Z"
      }
    ],
    "soft_skills": ["communication", "teamwork"],

    "canonical_terms": [
      {
        "term_id": "occ_python_developer",
        "canonical": "Python Developer",
        "type": "occupation",
        "years_experience": 5,
        "last_date_used": "2024-12-01",
        "indexed_at": "2025-07-18T12:34:56Z"
      },
      {
        "term_id": "tech_aws",
        "canonical": "Amazon Web Services",
        "type": "technologies",
        "years_experience": 3,
        "last_date_used": "2025-05-15",
        "indexed_at": "2025-07-18T12:34:56Z"
      }
    ],
    "canonical_term_ids": ["occ_python_developer", "tech_aws"]
  },
  "indexed_at": "2025-07-18T12:34:56Z",
  "schema_version": "1.1.1"
}
```

### 📄 Job Posting Document Example

```jsonc
{
  "entity_id": "job-456",
  "entity_type": "job_posting",
  "text_content": "Software Engineer at Acme Corp …",
  "embedding": [/* 1024 floats */],

  "metadata": {
    "title":          "Software Engineer",
    "company_name":   "Acme Corp",
    "skills_required": ["Software Engineer", "Amazon Web Services", "Java"],
    "experience_level": "mid",
    "location":       "Remote",
    "remote_allowed": true,
    "salary_range":   { "min": 90000, "max": 120000, "currency": "USD" },

    "certifications": [
      {
        "term_id":   "cert_pmp",
        "term_name": "PMP",
        "experience": null,
        "term_pref": "preferred",
        "indexed_at": "2025-07-18T12:35:00Z"
      }
    ],

    "employment_types": [
      {
        "experience": null,
        "term_pref": "Contract",
        "indexed_at": "2025-07-18T12:35:00Z"
      }
    ],

    "soft_skills": ["adaptability", "leadership"],

    "job_term_requirements": [
      {
        "term_id":       "occ_software_engineer",
        "canonical":     "Software Engineer",
        "level":         "required",
        "years_required": 3,
        "indexed_at":    "2025-07-18T12:35:00Z"
      },
      {
        "term_id":       "tech_aws",
        "canonical":     "Amazon Web Services",
        "level":         "preferred",
        "years_required": 2,
        "indexed_at":    "2025-07-18T12:35:00Z"
      }
    ],

    "canonical_term_ids": ["occ_software_engineer", "tech_aws"]
  },

  "indexed_at": "2025-07-18T12:35:00Z",
  "schema_version": "1.1.1"
}
```