"""
sample_data.py
Test data fixtures for BleBluBla GenAI pipeline tests.
Contains sample candidates, job postings, and other test data.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List

# Sample candidate data
SAMPLE_CANDIDATES: List[Dict[str, Any]] = [
    {
        "id": "candidate-001",
        "name": "Emily White",
        "email": "emily.white@email.com",
        "title": "Senior Python Developer",
        "summary": "Experienced backend developer with expertise in Python and cloud technologies. Passionate about building scalable systems and mentoring junior developers.",
        "skills": ["Python", "Django", "FastAPI", "PostgreSQL", "AWS", "Docker", "Kubernetes"],
        "location": "New York, NY",
        "education": [{"degree": "Computer Science Engineering", "institution": "Columbia University", "year": 2016}],
        "created_at": "2024-01-15T10:30:00Z",
        "updated_at": "2025-07-11T09:30:00Z",
        "industry_ids": ["software_development", "cloud_computing"],
        # --- Flattened Edge Data ---
        "title_history": [
            {"title": "Senior Python Developer", "years_experience": 6, "indexed_at": "2025-07-31T00:00:00Z"}
        ],
        "certifications": [
            {"term_name": "Certified Scrum Master", "experience": 2, "term_pref": "required"},
            {"term_name": "AWS Certified Developer - Associate", "experience": 3, "term_pref": None}
        ],
        "shifts": [
            {"term_pref": "Day", "experience": 5, "add_comments": "Flexible start time"}
        ],
        "employment_types": [
            {"term_pref": "Full-time", "experience": None}
        ],
        "soft_skills": ["Teamwork", "Effective Communication", "Problem Solving"]
    },
    {
        "id": "candidate-002",
        "name": "Michael Johnson",
        "email": "michael.johnson@email.com",
        "title": "Full Stack Developer",
        "summary": "Full-stack developer with expertise in modern web technologies. Strong background in both frontend and backend development.",
        "skills": ["JavaScript", "TypeScript", "React", "Node.js", "MongoDB", "AWS", "GraphQL"],
        "location": "Austin, TX",
        "education": [{"degree": "Systems Engineering", "institution": "University of Texas at Austin", "year": 2019}],
        "created_at": "2024-03-20T14:15:00Z",
        "updated_at": "2025-07-10T16:45:00Z",
        "industry_ids": ["web_development", "saas"],
        # --- Flattened Edge Data ---
        "title_history": [{"title": "Full Stack Developer", "years_experience": 4, "indexed_at": "2025-07-31T00:00:00Z"}],
        "certifications": [],
        "shifts": [{"term_pref": "Day", "experience": 4}, {"term_pref": "Night", "experience": 1}],
        "employment_types": [{"term_pref": "Full-time", "experience": None}, {"term_pref": "Contract", "experience": None}],
        "soft_skills": ["Adaptability", "Collaboration"]
    },
]

# Sample job posting data
SAMPLE_JOB_POSTINGS: List[Dict[str, Any]] = [
    {
        "id": "job-001",
        "title": "Senior Backend Developer",
        "company_name": "InnovateTech USA",
        "description": "We are looking for a skilled senior backend developer to join our growing team...",
        "skills_required": ["Python", "Django", "PostgreSQL", "AWS", "Docker", "REST APIs"],
        "experience_level": "senior",
        "location": "New York, NY",
        "remote_allowed": True,
        "salary_range": {"min": 130000, "max": 180000, "currency": "USD"},
        "status": "active",
        "created_at": "2025-07-08T09:15:00Z",
        "updated_at": "2025-07-08T09:15:00Z",
        # --- Flattened Edge Data ---
        "certifications": [
            {"term_name": "AWS Certified Developer - Associate", "term_pref": "preferred"}
        ],
        "shifts": [
            {"term_pref": "Day", "add_comments": "Standard business hours"}
        ],
        "employment_types": [
            {"term_pref": "Full-time"}
        ],
        "soft_skills": ["Leadership", "Mentorship"]
    },
    {
        "id": "job-002",
        "title": "Full Stack Developer",
        "company_name": "Startup Solutions LLC",
        "description": "Join our dynamic startup as a full stack developer!...",
        "skills_required": ["JavaScript", "TypeScript", "React", "Node.js", "MongoDB", "AWS"],
        "experience_level": "mid",
        "location": "Austin, TX",
        "remote_allowed": True,
        "salary_range": {"min": 95000, "max": 125000, "currency": "USD"},
        "status": "active",
        "created_at": "2025-07-09T14:30:00Z",
        "updated_at": "2025-07-09T14:30:00Z",
        # --- Flattened Edge Data ---
        "certifications": [],
        "shifts": [],
        "employment_types": [{"term_pref": "Contract"}],
        "soft_skills": ["Creativity", "Fast-Paced Environment"]
    },
]

# Test OpenSearch index configurations
TEST_OPENSEARCH_CONFIG = {
    "opensearch": {
        "indices": {
            "candidates": {
                "name": "test-rag-candidates",
                "settings": {
                    "index.knn": True,  # Required for knn_vector
                    "number_of_shards": 1,
                    "number_of_replicas": 0,
                    # Removed refresh_interval - not supported in Serverless
                },
                "mappings": {
                    "properties": {
                        "entity_id": {"type": "keyword"},  # Changed from 'id' to 'entity_id'
                        "entity_type": {"type": "keyword"},
                        "text_content": {"type": "text", "analyzer": "standard"},
                        "embedding": {
                            "type": "knn_vector",  # FIXED: Changed from dense_vector
                            "dimension": 1024,  # FIXED: Changed from 'dims' to 'dimension'
                            "method": {  # FIXED: Added method configuration
                                "name": "hnsw",
                                "space_type": "cosinesimil",
                                "engine": "nmslib",
                                "parameters": {"ef_construction": 256, "m": 16},
                            },
                        },
                        "metadata": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "keyword"},
                                "title": {"type": "text"},
                                "skills": {"type": "keyword"},
                                "location": {"type": "keyword"},
                                "experience_years": {"type": "integer"},
                                "created_at": {"type": "date"},
                                "updated_at": {"type": "date"},
                            },
                        },
                        "indexed_at": {"type": "date"},
                    }
                },
            },
            "jobs": {
                "name": "test-rag-jobs",
                "settings": {"index.knn": True, "number_of_shards": 1, "number_of_replicas": 0},
                "mappings": {
                    "properties": {
                        "entity_id": {"type": "keyword"},
                        "entity_type": {"type": "keyword"},
                        "text_content": {"type": "text", "analyzer": "standard"},
                        "embedding": {
                            "type": "knn_vector",  # FIXED: Changed from dense_vector
                            "dimension": 1024,  # FIXED: Changed from 'dims' to 'dimension'
                            "method": {
                                "name": "hnsw",
                                "space_type": "cosinesimil",
                                "engine": "nmslib",
                                "parameters": {"ef_construction": 256, "m": 16},
                            },
                        },
                        "metadata": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "text"},
                                "company_name": {"type": "keyword"},
                                "skills_required": {"type": "keyword"},
                                "location": {"type": "keyword"},
                                "experience_level": {"type": "keyword"},
                                "remote_allowed": {"type": "boolean"},
                                "status": {"type": "keyword"},
                                "created_at": {"type": "date"},
                                "updated_at": {"type": "date"},
                            },
                        },
                        "indexed_at": {"type": "date"},
                    }
                },
            },
        }
    }
}

# Test embedding vectors (dummy data for testing)
DUMMY_EMBEDDINGS = {
    "candidate-001": [0.1 + i * 0.001 for i in range(1024)],  # Unique vector
    "candidate-002": [0.2 + i * 0.001 for i in range(1024)],  # Different vector
    "candidate-003": [0.3 + i * 0.001 for i in range(1024)],  # Different vector
    "candidate-004": [0.4 + i * 0.001 for i in range(1024)],  # Different vector
    "job-001": [0.15 + i * 0.001 for i in range(1024)],  # Similar to candidate-001
    "job-002": [0.25 + i * 0.001 for i in range(1024)],  # Similar to candidate-002
    "job-003": [0.35 + i * 0.001 for i in range(1024)],  # Similar to candidate-003
    "job-004": [0.45 + i * 0.001 for i in range(1024)],  # Similar to candidate-004
}

# Test query texts for similarity search
TEST_QUERIES = [
    {
        "text": "Python developer with Django and AWS experience",
        "expected_matches": ["candidate-001", "job-001"],
        "entity_type": "candidate",
    },
    {
        "text": "Full stack developer React Node.js JavaScript",
        "expected_matches": ["candidate-002", "job-002"],
        "entity_type": "candidate",
    },
    {
        "text": "DevOps engineer Kubernetes Docker Terraform cloud",
        "expected_matches": ["candidate-003", "job-003"],
        "entity_type": "candidate",
    },
    {
        "text": "Backend developer Python position available",
        "expected_matches": ["job-001", "candidate-001"],
        "entity_type": "job_posting",
    },
]

# Configuration for different test environments
TEST_ENVIRONMENTS = {
    "unit": {
        "use_real_bedrock": False,
        "use_real_opensearch": False,
        "opensearch_host": "mock-host.example.com",
    },
    "integration": {
        "use_real_bedrock": True,
        "use_real_opensearch": True,
        "opensearch_host": "test-collection.us-east-1.aoss.amazonaws.com",
    },
    "local": {
        "use_real_bedrock": False,
        "use_real_opensearch": False,
        "opensearch_host": "localhost:9200",
    },
}

# Error scenarios for testing
ERROR_SCENARIOS = {
    "invalid_candidate": {
        "id": "invalid-001",
        # Missing required fields
        "title": "Developer",
    },
    "invalid_job": {
        "id": "invalid-job-001",
        "company_name": "Test Company",
        # Missing required 'title' field
    },
    "malformed_data": {
        "id": None,  # Invalid ID
        "name": "",  # Empty name
        "skills": "not-a-list",  # Wrong type
    },
}

# Expected text outputs for testing text builder
EXPECTED_TEXT_OUTPUTS = {
    "candidate-001": {
        "should_contain": [
            "Emily White",
            "Senior Python Developer",
            "Python",
            "Django",
            "AWS",
            "New York",
            "6 years",
            "Computer Science",
        ],
        "should_not_contain": ["undefined", "null", "None"],
    },
    "job-001": {
        "should_contain": [
            "Senior Backend Developer",
            "InnovateTech USA",
            "Python",
            "Django",
            "senior",
            "New York",
            "Remote work allowed",
        ],
        "should_not_contain": ["undefined", "null", "None"],
    },
}

# Performance benchmarks for testing
PERFORMANCE_BENCHMARKS = {
    "text_building": {
        "max_time_seconds": 0.1,
        "description": "Text building should complete within 100ms",
    },
    "embedding_generation": {
        "max_time_seconds": 5.0,
        "description": "Single embedding generation should complete within 5s",
    },
    "vector_upsert": {
        "max_time_seconds": 1.0,
        "description": "Vector upsert should complete within 1s",
    },
    "similarity_search": {
        "max_time_seconds": 2.0,
        "description": "Similarity search should complete within 2s",
    },
}


# Utility functions for test data generation
def generate_test_entity(entity_type: str, index: int) -> Dict[str, Any]:
    """Generate a test entity with unique but predictable data."""
    if entity_type == "candidate":
        return {
            "id": f"test-candidate-{index:03d}",
            "name": f"Test Candidate {index}",
            "title": f"Developer {index}",
            "skills": ["Python", "JavaScript", "AWS"][: index % 3 + 1],
            "experience_years": index % 10 + 1,
            "location": f"City {index}",
            "summary": f"Test candidate {index} with various skills.",
            "created_at": f"2024-01-{index % 28 + 1:02d}T10:00:00Z",
            "updated_at": f"2025-07-{index % 11 + 1:02d}T10:00:00Z",
        }
    elif entity_type == "job_posting":
        return {
            "id": f"test-job-{index:03d}",
            "title": f"Test Position {index}",
            "company_name": f"Company {index}",
            "description": f"Job description for position {index}.",
            "skills_required": ["Python", "JavaScript", "AWS"][: index % 3 + 1],
            "experience_level": ["entry", "mid", "senior"][index % 3],
            "location": f"City {index}",
            "remote_allowed": index % 2 == 0,
            "status": "active",
            "created_at": f"2025-07-{index % 11 + 1:02d}T09:00:00Z",
            "updated_at": f"2025-07-{index % 11 + 1:02d}T09:00:00Z",
        }
    else:
        raise ValueError(f"Unsupported entity type: {entity_type}")


def generate_batch_test_data(num_candidates: int = 10, num_jobs: int = 5) -> List[tuple]:
    """Generate a batch of test entities for batch processing tests."""
    entities = []

    for i in range(num_candidates):
        candidate = generate_test_entity("candidate", i + 1)
        entities.append(("candidate", candidate))

    for i in range(num_jobs):
        job = generate_test_entity("job_posting", i + 1)
        entities.append(("job_posting", job))

    return entities