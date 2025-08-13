# Neptune client implementation will go here

# --- Internal parsing helpers ------------------------------------------------
def _extract_term_edges(edge_list: list[dict]) -> list[dict]:
    """
    Convert a list of Neptune edge dictionaries that point to Term nodes
    into flat dictionaries consumable by downstream code.

    Expected edge shape (example):
    {
        "~id": "edge-123",
        "~label": "certification",
        "~from": "user‑id",
        "~to": "term‑id",
        "term_name": "Certified Scrum Master",
        "term_id": "cert_csm",
        "experience": 2,
        "term_pref": "required",
        "add_comments": "foo"
    }
    """
    out: list[dict] = []
    for e in edge_list or []:
        out.append(
            {
                "term_id": e.get("term_id") or e.get("~to"),
                "term_name": e.get("term_name"),
                "experience": e.get("experience"),
                "term_pref": e.get("term_pref"),
                "add_comments": e.get("add_comments"),
                # keep raw label for provenance
                "edge_label": e.get("~label"),
                "indexed_at": e.get("indexed_at"),
            }
        )
    return out

# --- Mapping helpers for Neptune query results ---

def map_candidate_record(neptune_result: dict) -> dict:
    """
    Map a Neptune candidate node + its outgoing edges to a flat dict.

    The function expects `neptune_result` to contain:
    - Node properties under the key "node" (dict)
    - Edge lists under keys matching edge labels, e.g. "certification", "shift", etc.
    """

    node = neptune_result.get("node", neptune_result)  # fallback to root dict

    certifications = _extract_term_edges(neptune_result.get("certification"))
    shifts = _extract_term_edges(neptune_result.get("shift"))
    employment_types = _extract_term_edges(neptune_result.get("employment_type"))
    # Populate indexed_at if not present
    ts = node.get("updated_at") or node.get("created_at")
    for l in (certifications, shifts, employment_types):
        for item in l:
            if not item.get("indexed_at"):
                item["indexed_at"] = ts

    entity_data = {
        "id": node.get("~id"),
        "name": node.get("full_name") or node.get("name"),
        "title": node.get("title"),
        "skills": node.get("skills", []),
        "location": node.get("location"),
        "summary": node.get("summary"),
        "education": node.get("education", []),
        "created_at": node.get("created_at"),
        "updated_at": node.get("updated_at"),
        "industry_ids": node.get("industry_ids", []),
        # edge‑derived collections (always lists)
        "certifications": certifications,
        "shifts": shifts,
        "employment_types": employment_types,
        "soft_skills": [s.get("term_name") for s in neptune_result.get("user_soft_skills", [])],
    }
    return entity_data


def map_job_posting_record(neptune_result: dict) -> dict:
    node = neptune_result.get("node", neptune_result)

    certifications = _extract_term_edges(neptune_result.get("certification"))
    shifts = _extract_term_edges(neptune_result.get("shift"))
    employment_types = _extract_term_edges(neptune_result.get("employment_type"))
    ts = node.get("updated_at") or node.get("created_at")
    for l in (certifications, shifts, employment_types):
        for item in l:
            if not item.get("indexed_at"):
                item["indexed_at"] = ts

    entity_data = {
        "id": node.get("~id"),
        "title": node.get("title"),
        "company_name": node.get("company_name"),
        "skills_required": node.get("skills_required", []),
        "experience_level": node.get("experience_level"),
        "location": node.get("location"),
        "description": node.get("description"),
        "remote_allowed": node.get("remote_allowed", False),
        "salary_range": node.get("salary_range", {}),
        "status": node.get("status"),
        "created_at": node.get("created_at"),
        "updated_at": node.get("updated_at"),
        "industry_ids": node.get("industry_ids", []),
        # edge‑derived:
        "certifications": certifications,
        "shifts": shifts,
        "employment_types": employment_types,
        "soft_skills": [s.get("term_name") for s in neptune_result.get("job_soft_skills", [])],
    }
    return entity_data
