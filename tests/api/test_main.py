"""
Unit tests for FastAPI ML endpoints

Tests API endpoints, request/response validation, and model predictions.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
import sys
import os

# Add api directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../api'))

from main import app


@pytest.fixture
def client():
    """Create a test client."""
    return TestClient(app)


@pytest.fixture
def mock_bigquery_client():
    """Mock BigQuery client."""
    with patch('main.get_bigquery_client') as mock:
        mock_client = Mock()
        mock.return_value = mock_client
        yield mock_client


class TestHealthEndpoint:
    """Tests for /health endpoint."""

    def test_health_check_returns_200(self, client, mock_bigquery_client):
        """Test that health endpoint returns 200."""
        # Mock BigQuery query
        mock_bigquery_client.query.return_value.result.return_value = []

        response = client.get("/health")
        assert response.status_code == 200

    def test_health_check_response_structure(self, client, mock_bigquery_client):
        """Test that health response has correct structure."""
        mock_bigquery_client.query.return_value.result.return_value = []

        response = client.get("/health")
        data = response.json()

        assert "status" in data
        assert "service" in data
        assert "version" in data
        assert "timestamp" in data
        assert "dependencies" in data

    def test_health_check_dependencies(self, client, mock_bigquery_client):
        """Test that dependencies are checked."""
        mock_bigquery_client.query.return_value.result.return_value = []

        response = client.get("/health")
        data = response.json()

        assert "bigquery" in data["dependencies"]
        assert "recommendation_model" in data["dependencies"]
        assert "churn_model" in data["dependencies"]
        assert "content_classifier" in data["dependencies"]


class TestRootEndpoint:
    """Tests for / root endpoint."""

    def test_root_returns_200(self, client):
        """Test that root endpoint returns 200."""
        response = client.get("/")
        assert response.status_code == 200

    def test_root_response_structure(self, client):
        """Test that root response has API information."""
        response = client.get("/")
        data = response.json()

        assert "service" in data
        assert "version" in data
        assert "endpoints" in data
        assert "models" in data

    def test_root_lists_endpoints(self, client):
        """Test that root lists all available endpoints."""
        response = client.get("/")
        data = response.json()

        endpoints = data["endpoints"]
        assert "health" in endpoints
        assert "recommendations" in endpoints
        assert "churn_prediction" in endpoints
        assert "content_classification" in endpoints


class TestRecommendationEndpoint:
    """Tests for /recommend endpoint."""

    def test_recommendation_requires_user_id(self, client):
        """Test that recommendation endpoint requires user_id."""
        response = client.post("/recommend", json={})
        assert response.status_code == 422  # Validation error

    def test_recommendation_with_valid_request(self, client, mock_bigquery_client):
        """Test recommendation endpoint with valid request."""
        # Mock BigQuery response for user features
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_bigquery_client.query.return_value.result.return_value = mock_result

        request_data = {
            "user_id": "user_123",
            "num_recommendations": 5
        }

        response = client.post("/recommend", json=request_data)
        assert response.status_code == 200

    def test_recommendation_response_structure(self, client, mock_bigquery_client):
        """Test that recommendation response has correct structure."""
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_bigquery_client.query.return_value.result.return_value = mock_result

        request_data = {
            "user_id": "user_123",
            "num_recommendations": 5
        }

        response = client.post("/recommend", json=request_data)
        data = response.json()

        assert "user_id" in data
        assert "recommendations" in data
        assert "model_version" in data
        assert "generated_at" in data
        assert "personalization_factors" in data

    def test_recommendation_returns_correct_count(self, client, mock_bigquery_client):
        """Test that correct number of recommendations is returned."""
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_bigquery_client.query.return_value.result.return_value = mock_result

        request_data = {
            "user_id": "user_123",
            "num_recommendations": 3
        }

        response = client.post("/recommend", json=request_data)
        data = response.json()

        assert len(data["recommendations"]) == 3

    def test_recommendation_validates_count_range(self, client):
        """Test that num_recommendations is validated."""
        # Test too high
        request_data = {
            "user_id": "user_123",
            "num_recommendations": 101  # Max is 100
        }

        response = client.post("/recommend", json=request_data)
        assert response.status_code == 422

    def test_recommendation_with_context(self, client, mock_bigquery_client):
        """Test recommendation with user context."""
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_bigquery_client.query.return_value.result.return_value = mock_result

        request_data = {
            "user_id": "user_123",
            "num_recommendations": 5,
            "context": {
                "user_id": "user_123",
                "platform": "mobile",
                "device_type": "ios",
                "time_of_day": "evening"
            }
        }

        response = client.post("/recommend", json=request_data)
        assert response.status_code == 200
        data = response.json()
        # Context should influence personalization factors
        assert any("Platform" in factor or "Device" in factor for factor in data["personalization_factors"])

    def test_recommendation_items_have_required_fields(self, client, mock_bigquery_client):
        """Test that each recommendation has required fields."""
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_bigquery_client.query.return_value.result.return_value = mock_result

        request_data = {
            "user_id": "user_123",
            "num_recommendations": 3
        }

        response = client.post("/recommend", json=request_data)
        data = response.json()

        for rec in data["recommendations"]:
            assert "content_id" in rec
            assert "title" in rec
            assert "content_type" in rec
            assert "score" in rec
            assert "reason" in rec
            assert "metadata" in rec


class TestChurnPredictionEndpoint:
    """Tests for /predict/churn endpoint."""

    def test_churn_prediction_requires_user_id(self, client):
        """Test that churn endpoint requires user_id."""
        response = client.post("/predict/churn", json={})
        assert response.status_code == 422

    def test_churn_prediction_with_valid_request(self, client, mock_bigquery_client):
        """Test churn prediction with valid request."""
        # Mock BigQuery response
        mock_row = {
            "days_active_7d": 5,
            "days_active_30d": 20,
            "sessions_7d": 10,
            "minutes_watched_7d": 120,
            "avg_engagement_score_7d": 75.5,
            "engagement_trend_3d": 0.8,
            "video_completions_7d": 8,
            "activity_rate_7d": 0.7,
            "activity_rate_30d": 0.65,
            "churn_risk_segment": "low_risk"
        }

        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([type('obj', (object,), mock_row)()]))
        mock_bigquery_client.query.return_value.result.return_value = mock_result

        request_data = {
            "user_id": "user_123",
            "include_features": False
        }

        response = client.post("/predict/churn", json=request_data)
        assert response.status_code == 200

    def test_churn_prediction_response_structure(self, client, mock_bigquery_client):
        """Test that churn response has correct structure."""
        mock_row = {
            "days_active_7d": 5,
            "days_active_30d": 20,
            "sessions_7d": 10,
            "minutes_watched_7d": 120,
            "avg_engagement_score_7d": 75.5,
            "engagement_trend_3d": 0.8,
            "video_completions_7d": 8,
            "activity_rate_7d": 0.7,
            "activity_rate_30d": 0.65,
            "churn_risk_segment": "low_risk"
        }

        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([type('obj', (object,), mock_row)()]))
        mock_bigquery_client.query.return_value.result.return_value = mock_result

        request_data = {"user_id": "user_123"}

        response = client.post("/predict/churn", json=request_data)
        data = response.json()

        assert "user_id" in data
        assert "churn_probability" in data
        assert "churn_risk_level" in data
        assert "risk_factors" in data
        assert "recommended_actions" in data
        assert "model_version" in data
        assert "prediction_date" in data

    def test_churn_probability_in_range(self, client, mock_bigquery_client):
        """Test that churn probability is between 0 and 1."""
        mock_row = {
            "days_active_7d": 0,
            "days_active_30d": 5,
            "sessions_7d": 1,
            "minutes_watched_7d": 10,
            "avg_engagement_score_7d": 15.0,
            "engagement_trend_3d": 0.3,
            "video_completions_7d": 0,
            "activity_rate_7d": 0.1,
            "activity_rate_30d": 0.15,
            "churn_risk_segment": "high_risk"
        }

        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([type('obj', (object,), mock_row)()]))
        mock_bigquery_client.query.return_value.result.return_value = mock_result

        request_data = {"user_id": "user_123"}

        response = client.post("/predict/churn", json=request_data)
        data = response.json()

        assert 0.0 <= data["churn_probability"] <= 1.0

    def test_churn_risk_level_valid(self, client, mock_bigquery_client):
        """Test that risk level is one of expected values."""
        mock_row = {
            "days_active_7d": 5,
            "days_active_30d": 20,
            "sessions_7d": 10,
            "minutes_watched_7d": 120,
            "avg_engagement_score_7d": 75.5,
            "engagement_trend_3d": 0.8,
            "video_completions_7d": 8,
            "activity_rate_7d": 0.7,
            "activity_rate_30d": 0.65,
            "churn_risk_segment": "low_risk"
        }

        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([type('obj', (object,), mock_row)()]))
        mock_bigquery_client.query.return_value.result.return_value = mock_result

        request_data = {"user_id": "user_123"}

        response = client.post("/predict/churn", json=request_data)
        data = response.json()

        assert data["churn_risk_level"] in ["low", "medium", "high"]


class TestContentClassificationEndpoint:
    """Tests for /classify/content endpoint."""

    def test_classification_requires_title(self, client):
        """Test that classification requires title."""
        response = client.post("/classify/content", json={})
        assert response.status_code == 422

    def test_classification_with_valid_request(self, client):
        """Test classification with valid request."""
        request_data = {
            "title": "Data Engineering Best Practices 2024",
            "description": "Learn how to build scalable data pipelines",
            "duration_seconds": 1800
        }

        response = client.post("/classify/content", json=request_data)
        assert response.status_code == 200

    def test_classification_response_structure(self, client):
        """Test that classification response has correct structure."""
        request_data = {
            "title": "Machine Learning in Production",
            "description": "Deploy ML models at scale"
        }

        response = client.post("/classify/content", json=request_data)
        data = response.json()

        assert "predicted_genre" in data
        assert "genre_confidence" in data
        assert "sentiment" in data
        assert "sentiment_score" in data
        assert "quality_score" in data
        assert "tags" in data
        assert "model_version" in data

    def test_classification_confidence_in_range(self, client):
        """Test that confidence scores are in valid ranges."""
        request_data = {
            "title": "Cloud Computing Tutorial"
        }

        response = client.post("/classify/content", json=request_data)
        data = response.json()

        assert 0.0 <= data["genre_confidence"] <= 1.0
        assert -1.0 <= data["sentiment_score"] <= 1.0
        assert 0.0 <= data["quality_score"] <= 1.0

    def test_classification_sentiment_valid(self, client):
        """Test that sentiment is one of expected values."""
        request_data = {
            "title": "Amazing Data Pipeline Tutorial"
        }

        response = client.post("/classify/content", json=request_data)
        data = response.json()

        assert data["sentiment"] in ["positive", "neutral", "negative"]

    def test_classification_generates_tags(self, client):
        """Test that tags are generated."""
        request_data = {
            "title": "Beginner's Guide to Python Programming"
        }

        response = client.post("/classify/content", json=request_data)
        data = response.json()

        assert len(data["tags"]) > 0
        assert isinstance(data["tags"], list)


class TestAPIAuthentication:
    """Tests for API key authentication."""

    def test_api_accepts_requests_with_key(self, client, mock_bigquery_client):
        """Test that API accepts requests with API key."""
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_bigquery_client.query.return_value.result.return_value = mock_result

        headers = {"X-API-Key": "test-key-123"}
        request_data = {"user_id": "user_123", "num_recommendations": 5}

        response = client.post("/recommend", json=request_data, headers=headers)
        assert response.status_code == 200

    def test_api_accepts_requests_without_key(self, client, mock_bigquery_client):
        """Test that API accepts requests without key (demo mode)."""
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_bigquery_client.query.return_value.result.return_value = mock_result

        request_data = {"user_id": "user_123", "num_recommendations": 5}

        response = client.post("/recommend", json=request_data)
        assert response.status_code == 200  # Accepts in demo mode


# Run tests with: pytest tests/api/test_main.py -v
# Run with coverage: pytest tests/api/test_main.py --cov=api --cov-report=html
