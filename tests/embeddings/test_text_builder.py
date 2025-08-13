"""Unit tests for TextBuilder utilities."""
from embeddings.text_builder import TextBuilder

def test_candidate_builder_with_full_data(sample_candidate):
    """
    Tests that the TextBuilder correctly includes all fields from the rich
    sample_candidate fixture, including nested edge data.
    """
    tb = TextBuilder()
    text = tb.build_text("candidate", sample_candidate)
    
    # Check for node properties
    assert "Emily White" in text
    assert "Senior Python Developer" in text
    assert "Professional Summary" in text
    assert "Experienced backend developer" in text
    
    # Check for flattened edge properties
    assert "Skills: Python, Django, FastAPI" in text
    assert "Certifications: Certified Scrum Master [required, 2 yrs]" in text
    assert "Soft Skills: Teamwork, Effective Communication, Problem Solving" in text
    assert "Shifts: Day [5 yrs, Flexible start time]" in text
    assert "Employment Types: Full-time" in text


def test_job_builder_with_full_data(sample_job):
    """
    Tests that the TextBuilder correctly includes all fields from the rich
    sample_job fixture.
    """
    tb = TextBuilder()
    text = tb.build_text("job_posting", sample_job)
    
    # Check for node properties
    assert "Senior Backend Developer" in text
    assert "TechCorp" in text
    assert "Description: We are looking for" in text
    
    # Check for flattened edge properties
    assert "Required Skills: Python, Django, PostgreSQL" in text
    assert "Certifications: AWS Certified Developer - Associate [preferred]" in text
    assert "Soft Skills: Leadership, Mentorship" in text


def test_build_text_includes_canonical_terms(sample_candidate):
    """
    Tests that canonical terms, when provided, are correctly formatted and
    appended to the base text for a candidate.
    """
    tb = TextBuilder()
    canonical_terms = [
        {"term_id": "occ_python_developer", "canonical": "Python Developer", "type": "occupation", "level": "Required", "years_experience": 3}
    ]
    
    text = tb.build_text("candidate", sample_candidate, canonical_terms=canonical_terms)
    
    # Check that the canonical header and formatted line appear
    assert "Canonical Terms:" in text
    assert "- Python Developer [Required 3 yrs]" in text


def test_build_text_job_includes_canonical_terms(sample_job):
    """
    Tests that canonical terms for a job are formatted into the special
    "Term Requirements" section.
    """
    tb = TextBuilder()
    canonical_terms = [
        {"term_id": "tech_aws", "canonical": "AWS", "type": "technologies", "level": "Preferred", "years_required": 2}
    ]
    
    text = tb.build_text("job_posting", sample_job, canonical_terms=canonical_terms)
    
    # Check for both headers and the formatted line
    assert "Term Requirements:" in text
    assert "Canonical Terms:" in text
    assert "- AWS [Preferred 2 yrs]" in text