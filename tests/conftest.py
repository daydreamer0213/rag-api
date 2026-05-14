"""
Shared fixtures and test utilities.
"""

from fastapi.testclient import TestClient
from pytest import fixture

from main import app


@fixture
def client():
    """Provide TestClient for API integration tests."""
    return TestClient(app)


@fixture
def sample_filename() -> str:
    return "员工手册_ADM-001_V3.2_20260101.pdf"


@fixture
def sample_version_info() -> dict:
    return {
        "document_name": "员工手册",
        "document_id": "ADM-001",
        "version": "3.2",
        "effective_date": "2026-01-01",
        "file_type": "pdf",
        "status": "current",
    }
