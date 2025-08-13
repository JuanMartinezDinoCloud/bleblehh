# Neptune Data Dictionary

This document explains **how each Neptune node or edge is flattened into the
`entity_data` dictionary** used by the `EmbeddingsPipeline`.

---

## Candidate Mapping (`map_candidate_record`)

| Field in `entity_data` | Source (Neptune) | Notes |
|------------------------|------------------|-------|
| `id`                   | Users.`~id`      | Primary key |
| `name`, `title`, `summary`, … | Users node properties | Direct copy |
| `skills`               | `(:Users)-[:HAS_EXPERIENCE]->(:Term)` | Raw term names |
| `location`             | Users.`city` / edge `employer_address` | Best‑effort merge |
| `education`            | `education_degree` / `school` edges   | List of `{ degree, institution, year }` |
| `certifications`       | `(:Users)-[:certification]->(:Term)`   | List of `{ term_name, experience, term_pref }` |
| `shifts`               | `(:Users)-[:shift]->(:Term)`           | List of `{ term_pref, experience, add_comments }` |
| `employment_types`     | `(:Users)-[:employment_type]->(:Term)` | List of `{ term_pref, experience }` |
| `soft_skills`          | `(:Users)-[:user_soft_skills]->(:Term)`| List of term names |
| `created_at`, `updated_at` | Users node metadata                | ISO‑8601 strings |

---

## Job Posting Mapping (`map_job_posting_record`)

| Field in `entity_data` | Source (Neptune) | Notes |
|------------------------|------------------|-------|
| `id`                   | JobPost.`~id`    | Primary key |
| `title`, `company_name`, `description`, … | JobPost node properties | Direct copy |
| `skills_required`      | `(:JobPost)-[:REQUIRES]->(:Term)`      | Raw term names |
| `experience_level`     | JobPost.`experience_level`             | Enum |
| `location`             | JobPost.`city` / edge `business_address` | Best‑effort merge |
| `remote_allowed`       | JobPost.`remote_allowed`               | Boolean |
| `salary_range`         | JobPost.`salary_*` properties          | `{ min, max, currency }` |
| `status`               | JobPost.`subscription_status`          | `active` / `closed` |
| `certifications`       | `(:JobPost)-[:certification]->(:Term)` | Same shape as candidate |
| `shifts`               | `(:JobPost)-[:shift]->(:Term)`         | Same shape as candidate |
| `employment_types`     | `(:JobPost)-[:employment_type]->(:Term)` | Same shape as candidate |
| `soft_skills`          | `(:JobPost)-[:soft_skill]->(:Term)`    | List of term names |
| `created_at`, `updated_at` | JobPost node metadata              | ISO‑8601 strings |

---

## Common Edge Attributes

Some relationship types add business‑specific attributes.  
When present, they are copied verbatim into the corresponding list item:

| Attribute        | Description                                   |
|------------------|-----------------------------------------------|
| `experience`     | Integer. Years of experience required / held. |
| `term_pref`      | Enum. `required`, `preferred`, `will_train`.  |
| `add_comments`   | Free‑text notes added by the author.          |

---

## Canonical Terms

After term sanitisation:

* Every element inside `skills`, `skills_required`, `certifications`, etc. is
  enriched with the canonical term record returned by the **LLM Sanitiser**.
* The pipeline appends two convenience fields:
  * `canonical_terms[]`– full objects `{ term_id, canonical, type, … }`
  * `canonical_term_ids[]`– array of keyword IDs for fast filtering

These fields are added downstream in the `EmbedAndIndex` Lambda and therefore
are **not** present in Neptune itself.