## SQS Event Specification for the `embed_and_index` Lambda

This document outlines the data contract for events sent to the `rag-index-queue` SQS queue, which are consumed by the `embed_and_index` Lambda function. The Data Engineering team is responsible for ensuring that Neptune Stream events are formatted and delivered to SQS according to this specification.

### Overview

The Lambda function is designed to process a batch of messages from SQS. Each message's body must contain a single, JSON-formatted event record originating from Neptune Streams. The Lambda supports three event types: `INSERT`, `MODIFY`, and `REMOVE`.

### SQS Message Structure

The Lambda expects a standard SQS event structure. The critical part is the `body`, which must be a JSON string.

```json
{
  "Records": [
    {
      "messageId": "...",
      "receiptHandle": "...",
      "body": "{... Neptune Event JSON ...}",
      "attributes": {...},
      "messageAttributes": {},
      "md5OfBody": "...",
      "eventSource": "aws:sqs",
      "eventSourceARN": "arn:aws:sqs:us-east-1:123456789012:rag-index-queue",
      "awsRegion": "us-east-1"
    }
    // ... more records
  ]
}
```

### Neptune Event Payload Structure (`body`)

The `body` of the SQS message must be a JSON object representing a single Neptune event. The structure is defined by how the Lambda's `process_single_record` function parses it.

#### Key Fields:

| Field | Type | Description | Required |
| :--- | :--- | :--- | :--- |
| `eventName` | String | The type of operation. Must be one of `"INSERT"`, `"MODIFY"`, or `"REMOVE"`. | **Yes** |
| `data` | Object | A container for the entity's data. | **Yes** |

#### The `data` Object:

| Field | Type | Description | Required |
| :--- | :--- | :--- | :--- |
| `id` | String | The unique identifier of the entity from Neptune (e.g., the node ID). | **Yes** |
| `label` | String | The entity type label from Neptune. Must be `"Candidate"` or `"JobPosting"`. | **Yes** |
| `properties` | Object | An object containing the node's attributes and its edge data, flattened into a single structure. **See details below.** | **Yes** |

-----

### Detailed `properties` Object Structure

The structure of the `properties` object is critical, as it provides all the necessary information for the embedding pipeline. This structure is defined by the mapping functions in `src/neptune/neptune_client.py`.

#### For a `Candidate` (`label: "Candidate"`)

```json
{
  "full_name": "Jane Doe",
  "title": "Senior Python Developer",
  "summary": "Experienced backend developer...",
  "skills": ["Python", "AWS", "Django"],
  "location": "Seattle, WA",
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2025-07-11T09:30:00Z",
  "industry_ids": ["tech", "finance"],
  // Edges are flattened into lists of objects
  "certification": [
    {
      "term_id": "cert_csm",
      "term_name": "Certified Scrum Master",
      "experience": 2,
      "term_pref": "required"
    }
  ],
  "user_soft_skills": [
    { "term_name": "communication" },
    { "term_name": "teamwork" }
  ]
  // ... other edge types like 'shift', 'employment_type'
}
```

#### For a `JobPosting` (`label: "JobPosting"`)

```json
{
  "title": "Senior Backend Developer",
  "company_name": "TechCorp",
  "description": "We are looking for a skilled developer...",
  "skills_required": ["Python", "Django", "PostgreSQL"],
  "experience_level": "senior",
  "location": "New York, NY",
  "remote_allowed": true,
  "status": "active",
  "created_at": "2025-07-08T09:15:00Z",
  "updated_at": "2025-07-08T09:15:00Z",
  "industry_ids": ["tech"],
  // Edges are flattened into lists of objects
  "certification": [
    {
      "term_id": "cert_pmp",
      "term_name": "PMP",
      "term_pref": "preferred"
    }
  ],
  "job_soft_skills": [
    { "term_name": "adaptability" }
  ]
}
```

-----

### Complete Event Examples

Here are complete examples of the JSON payload expected in the SQS message `body` for each `eventName`.

#### `INSERT` or `MODIFY` Event

For creating or updating an entity, the `properties` object must be fully populated.

```json
{
  "eventName": "INSERT",
  "data": {
    "id": "candidate-001",
    "label": "Candidate",
    "properties": {
      "full_name": "Emily White",
      "title": "Senior Python Developer",
      "summary": "Experienced backend developer with expertise in Python...",
      "skills": ["Python", "Django", "FastAPI", "PostgreSQL", "AWS"],
      "location": "New York, NY",
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2025-07-11T09:30:00Z",
      "industry_ids": ["software_development"],
      "certification": [
        {
          "term_id": "cert_csm",
          "term_name": "Certified Scrum Master",
          "experience": 2,
          "term_pref": "required"
        }
      ]
    }
  }
}
```

#### `REMOVE` Event

For deleting an entity, only the `id` and `label` are strictly required by the pipeline. The `properties` object can be empty.

```json
{
  "eventName": "REMOVE",
  "data": {
    "id": "candidate-002",
    "label": "Candidate",
    "properties": {}
  }
}
```