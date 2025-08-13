"""Utilities to convert candidate and job posting records into plain text for embeddings."""

import re
from pathlib import Path
from typing import Any, Dict, Optional
from datetime import datetime, timezone
import yaml


class TextBuilder:
    """Builds text representations of entities for embedding generation."""

    def __init__(self, schema_path: Optional[str] = None):
        """Initialize with schema configuration."""
        if schema_path is None:
            schema_path = Path(__file__).parent / "schema.yaml"

        with open(schema_path, "r") as f:
            self.schema = yaml.safe_load(f)

    def build_candidate_text(self, candidate_data: Dict[str, Any]) -> str:
        """
        Build embedding text for a candidate.

        Args:
            candidate_data: Dictionary containing candidate information from Neptune

        Returns:
            Formatted text ready for embedding generation
        """
        text_parts = []

        # Core identity
        name = candidate_data.get("name", "Unknown Candidate")
        title = candidate_data.get("title", "")
        text_parts.append(f"Candidate: {name}")

        if title:
            text_parts.append(f"Current Title: {title}")

        # Professional summary
        summary = candidate_data.get("summary", "")
        if summary:
            text_parts.append(f"Professional Summary: {summary}")

        # Skills (key for matching)
        skills = candidate_data.get("skills", [])
        if skills:
            skills_text = ", ".join(skills)
            text_parts.append(f"Skills: {skills_text}")


        # Education
        education = candidate_data.get("education", [])
        if education:
            education_texts = []
            for edu in education:
                degree = edu.get("degree", "")
                institution = edu.get("institution", "")
                year = edu.get("year", "")
                if degree and institution:
                    edu_text = f"{degree} from {institution}"
                    if year:
                        edu_text += f" ({year})"
                    education_texts.append(edu_text)

            if education_texts:
                text_parts.append(f"Education: {'; '.join(education_texts)}")

        # Location
        location = candidate_data.get("location", "")
        if location:
            text_parts.append(f"Location: {location}")

        # Title history (aggregate experience per title)
        title_history = candidate_data.get("title_history", [])
        if title_history:
            th_lines = []
            for th in title_history:
                th_title = th.get("title", "")
                yrs = th.get("years_experience")
                if th_title:
                    if yrs is not None:
                        th_lines.append(f"{th_title} – {yrs} yrs")
                    else:
                        th_lines.append(th_title)
            if th_lines:
                text_parts.append(f"Title History: {'; '.join(th_lines)}")

        # Certifications
        certifications = candidate_data.get("certifications", [])
        if certifications:
            cert_texts = []
            for cert in certifications:
                name = cert.get("term_name", cert.get("canonical", ""))
                exp = cert.get("experience")
                pref = cert.get("term_pref")
                attrs = []
                if pref:
                    attrs.append(pref)
                if exp is not None:
                    attrs.append(f"{exp} yrs")
                if attrs:
                    cert_texts.append(f"{name} [{', '.join(attrs)}]")
                else:
                    cert_texts.append(name)
            text_parts.append(f"Certifications: {'; '.join(cert_texts)}")

        # Shifts
        shifts = candidate_data.get("shifts", [])
        if shifts:
            shift_texts = []
            for sh in shifts:
                pref = sh.get("term_pref")
                exp = sh.get("experience")
                parts = []
                if pref:
                    parts.append(pref)
                if exp is not None:
                    parts.append(f"{exp} yrs")
                shift_texts.append(' '.join(parts) if parts else sh.get("label", "Shift"))
            text_parts.append(f"Shifts: {'; '.join(shift_texts)}")

        # Employment types
        emp_types = candidate_data.get("employment_types", [])
        if emp_types:
            et_texts = []
            for et in emp_types:
                pref = et.get("term_pref")
                exp = et.get("experience")
                parts = []
                if pref:
                    parts.append(pref)
                if exp is not None:
                    parts.append(f"{exp} yrs")
                et_texts.append(' '.join(parts) if parts else et.get("label", "EmploymentType"))
            text_parts.append(f"Employment Types: {'; '.join(et_texts)}")

        # Soft skills
        soft_skills = candidate_data.get("soft_skills", [])
        if soft_skills:
            skills_text = ", ".join(soft_skills)
            text_parts.append(f"Soft Skills: {skills_text}")

        return ". ".join(text_parts) + "."

    def build_job_posting_text(self, job_data: Dict[str, Any]) -> str:
        """
        Build embedding text for a job posting.

        Args:
            job_data: Dictionary containing job posting information from Neptune

        Returns:
            Formatted text ready for embedding generation
        """
        text_parts = []

        # Core job info
        title = job_data.get("title", "Unknown Position")
        company = job_data.get("company_name", "Unknown Company")
        text_parts.append(f"Job: {title} at {company}")

        # Job description (usually the most important content)
        description = job_data.get("description", "")
        if description:
            # Truncate if too long (Bedrock has input limits)
            if len(description) > 2000:
                description = description[:2000] + "..."
            text_parts.append(f"Description: {description}")

        # Required skills (critical for matching)
        skills_required = job_data.get("skills_required", [])
        if skills_required:
            skills_text = ", ".join(skills_required)
            text_parts.append(f"Required Skills: {skills_text}")


        # Experience level
        experience_level = job_data.get("experience_level", "")
        if experience_level:
            text_parts.append(f"Experience Level: {experience_level}")

        # Location and remote work
        location = job_data.get("location", "")
        remote_allowed = job_data.get("remote_allowed", False)

        location_text = []
        if location:
            location_text.append(f"Location: {location}")
        if remote_allowed:
            location_text.append("Remote work allowed")

        if location_text:
            text_parts.append(". ".join(location_text))

        # Salary range
        salary_range = job_data.get("salary_range", {})
        if salary_range and salary_range.get("min") and salary_range.get("max"):
            currency = salary_range.get("currency", "USD")
            min_sal = salary_range["min"]
            max_sal = salary_range["max"]
            text_parts.append(f"Salary: {min_sal}-{max_sal} {currency}")

        # Certifications
        certifications = job_data.get("certifications", [])
        if certifications:
            cert_texts = []
            for cert in certifications:
                name = cert.get("term_name", cert.get("canonical", ""))
                exp = cert.get("experience")
                pref = cert.get("term_pref")
                attrs = []
                if pref:
                    attrs.append(pref)
                if exp is not None:
                    attrs.append(f"{exp} yrs")
                if attrs:
                    cert_texts.append(f"{name} [{', '.join(attrs)}]")
                else:
                    cert_texts.append(name)
            text_parts.append(f"Certifications: {'; '.join(cert_texts)}")

        # Shifts
        shifts = job_data.get("shifts", [])
        if shifts:
            shift_texts = []
            for sh in shifts:
                pref = sh.get("term_pref")
                exp = sh.get("experience")
                parts = []
                if pref:
                    parts.append(pref)
                if exp is not None:
                    parts.append(f"{exp} yrs")
                label = sh.get("label", "")
                shift_texts.append(f"{label} [{' '.join(parts)}]" if parts else label)
            text_parts.append(f"Shifts: {'; '.join(shift_texts)}")

        # Employment types
        emp_types = job_data.get("employment_types", [])
        if emp_types:
            et_texts = []
            for et in emp_types:
                pref = et.get("term_pref")
                exp = et.get("experience")
                parts = []
                if pref:
                    parts.append(pref)
                if exp is not None:
                    parts.append(f"{exp} yrs")
                label = et.get("label", "")
                et_texts.append(f"{label} [{' '.join(parts)}]" if parts else label)
            text_parts.append(f"Employment Types: {'; '.join(et_texts)}")

        # Soft skills
        soft_skills = job_data.get("soft_skills", [])
        if soft_skills:
            skills_text = ", ".join(soft_skills)
            text_parts.append(f"Soft Skills: {skills_text}")

        return ". ".join(text_parts) + "."

    def build_text(self, entity_type: str, entity_data: Dict[str, Any], canonical_terms: Optional[list[Any]] = None) -> str:
        """
        Build text for any entity type.

        Args:
            entity_type: Type of entity ('candidate' or 'job_posting')
            entity_data: Entity data from Neptune
            canonical_terms: Optional list of canonical term objects or dicts

        Returns:
            Formatted text ready for embedding

        Raises:
            ValueError: If entity_type is not supported
        """
        if entity_type == "candidate":
            base_text = self.build_candidate_text(entity_data)
        elif entity_type == "job_posting":
            base_text = self.build_job_posting_text(entity_data)
        else:
            raise ValueError(f"Unsupported entity type: {entity_type}")

        if canonical_terms:
            # Helper to access attributes from either a Pydantic object or a dict
            def get_attr(item, key, default=""):
                if isinstance(item, dict):
                    return item.get(key, default)
                return getattr(item, key, default)

            # --- When building a *job_posting* we surface a concise “Term Requirements” line ---
            if entity_type == "job_posting":
                term_reqs: list[str] = []
                for term in canonical_terms:
                    canonical = get_attr(term, "canonical")
                    level = get_attr(term, "level")
                    yrs = get_attr(term, "years_required") or get_attr(term, "years_experience")
                    attrs: list[str] = []
                    if level:
                        attrs.append(level.capitalize())
                    if yrs is not None and yrs != "":
                        attrs.append(f"{yrs} yrs")
                    term_reqs.append(f"{canonical} [{' '.join(attrs)}]" if attrs else canonical)
                if term_reqs:
                    base_text += "\nTerm Requirements: " + "; ".join(term_reqs)

            # --- Canonical Terms (common to both entity types) ---
            canonical_lines = ["Canonical Terms:"]
            for term in canonical_terms:
                canonical = get_attr(term, "canonical")
                attrs = []
                level = get_attr(term, "level")
                if level:
                    attrs.append(level)
                years = get_attr(term, "years_experience") or get_attr(term, "years_required")
                if years is not None and years != "":
                    attrs.append(f"{years} yrs")
                canonical_lines.append(
                    f"- {canonical} [{' '.join(attrs)}]" if attrs else f"- {canonical}"
                )
            base_text += "\n" + "\n".join(canonical_lines)

        return base_text

    def extract_metadata(self, entity_type: str, entity_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract metadata for OpenSearch storage (non-embedding fields).

        Args:
            entity_type: Type of entity ('candidate' or 'job_posting')
            entity_data: Entity data from Neptune

        Returns:
            Dictionary of metadata fields for OpenSearch
        """
        if entity_type == "candidate":
            metadata = {
                "name": entity_data.get("name"),
                "title": entity_data.get("title"),
                "skills": entity_data.get("skills", []),
                "location": entity_data.get("location"),
                "summary": entity_data.get("summary"),
                "certifications": entity_data.get("certifications", []),
                "shifts": entity_data.get("shifts", []),
                "employment_types": entity_data.get("employment_types", []),
                "soft_skills": entity_data.get("soft_skills", []),
                "title_history": entity_data.get("title_history", []),
                "created_at": entity_data.get("created_at"),
                "updated_at": entity_data.get("updated_at"),
                "industry_ids": entity_data.get("industry_ids", []),
            }
        elif entity_type == "job_posting":
            metadata = {
                "title": entity_data.get("title"),
                "company_name": entity_data.get("company_name"),
                "skills_required": entity_data.get("skills_required", []),
                "location": entity_data.get("location"),
                "experience_level": entity_data.get("experience_level"),
                "remote_allowed": entity_data.get("remote_allowed", False),
                "description": entity_data.get("description"),
                "certifications": entity_data.get("certifications", []),
                "shifts": entity_data.get("shifts", []),
                "employment_types": entity_data.get("employment_types", []),
                "soft_skills": entity_data.get("soft_skills", []),
                "status": entity_data.get("status", "active"),
                "created_at": entity_data.get("created_at"),
                "updated_at": entity_data.get("updated_at"),
            }
        else:
            raise ValueError(f"Unsupported entity type: {entity_type}")

        # Update canonical_terms serialization to JSON-safe format
        results = entity_data.get("canonical_terms", None)
        if results is not None:
            metadata["canonical_terms"] = [
                ct.model_dump(mode="json", exclude_none=True) for ct in results
            ]

        # ------------------------------------------------------------------
        # Stamp nested items with their own indexed_at if missing
        # ------------------------------------------------------------------
        now_iso = datetime.now(timezone.utc).isoformat()
        for key in ("title_history", "certifications", "shifts", "employment_types"):
            items = metadata.get(key)
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict) and "indexed_at" not in item:
                        item["indexed_at"] = now_iso

        return metadata


__all__ = [
    "TextBuilder"
]
