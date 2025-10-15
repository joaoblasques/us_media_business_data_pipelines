"""
ML Prediction API for Media Business

This API provides machine learning predictions for:
- Content recommendations (personalized for users)
- Churn prediction (identify at-risk subscribers)
- Content classification (genre, sentiment, quality)

Built with FastAPI for high performance and auto-scaling.
"""

from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from typing import List, Dict, Optional, Any
from google.cloud import bigquery
from datetime import datetime
import os
import logging
import numpy as np
from functools import lru_cache

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="Media Business ML API",
    description="Production ML prediction service for content recommendations, churn prediction, and content classification",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware for cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production: specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
PROJECT_ID = os.getenv("PROJECT_ID", "your-project")
DATASET_ID = os.getenv("DATASET_ID", "user_analytics")


# ============================================================================
# Pydantic Models for Request/Response Validation
# ============================================================================

class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    timestamp: str
    dependencies: Dict[str, str]


class UserContext(BaseModel):
    user_id: str = Field(..., description="Unique user identifier")
    platform: Optional[str] = Field("web", description="Platform: web, mobile, tv")
    device_type: Optional[str] = Field("desktop", description="Device type")
    country: Optional[str] = Field("US", description="Country code")
    time_of_day: Optional[str] = Field(None, description="Time of day: morning, afternoon, evening, night")


class RecommendationRequest(BaseModel):
    user_id: str = Field(..., description="User ID to generate recommendations for")
    context: Optional[UserContext] = Field(None, description="User context for personalization")
    num_recommendations: int = Field(10, ge=1, le=100, description="Number of recommendations")
    content_type: Optional[str] = Field(None, description="Filter by content type: video, article, podcast")

    @validator('num_recommendations')
    def validate_num_recommendations(cls, v):
        if v < 1 or v > 100:
            raise ValueError('num_recommendations must be between 1 and 100')
        return v


class ContentRecommendation(BaseModel):
    content_id: str
    title: str
    content_type: str
    score: float = Field(..., description="Recommendation score (0-1)")
    reason: str = Field(..., description="Why this was recommended")
    metadata: Dict[str, Any]


class RecommendationResponse(BaseModel):
    user_id: str
    recommendations: List[ContentRecommendation]
    model_version: str
    generated_at: str
    personalization_factors: List[str]


class ChurnPredictionRequest(BaseModel):
    user_id: str = Field(..., description="User ID to predict churn for")
    include_features: bool = Field(False, description="Include feature explanation")


class ChurnPredictionResponse(BaseModel):
    user_id: str
    churn_probability: float = Field(..., ge=0.0, le=1.0, description="Probability of churn (0-1)")
    churn_risk_level: str = Field(..., description="Risk level: low, medium, high")
    risk_factors: List[str] = Field(..., description="Main factors contributing to churn risk")
    recommended_actions: List[str] = Field(..., description="Suggested retention actions")
    model_version: str
    prediction_date: str
    features: Optional[Dict[str, float]] = None


class ContentClassificationRequest(BaseModel):
    content_id: Optional[str] = None
    title: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = Field(None, max_length=5000)
    duration_seconds: Optional[int] = None
    creator_id: Optional[str] = None


class ContentClassificationResponse(BaseModel):
    content_id: Optional[str]
    predicted_genre: str
    genre_confidence: float
    sentiment: str = Field(..., description="positive, neutral, negative")
    sentiment_score: float = Field(..., ge=-1.0, le=1.0)
    quality_score: float = Field(..., ge=0.0, le=1.0, description="Predicted content quality")
    tags: List[str] = Field(..., description="Auto-generated content tags")
    model_version: str


# ============================================================================
# Dependency Injection
# ============================================================================

@lru_cache()
def get_bigquery_client():
    """Get cached BigQuery client."""
    return bigquery.Client(project=PROJECT_ID)


def verify_api_key(x_api_key: str = Header(None)):
    """
    Verify API key for authentication.
    In production: implement proper API key validation.
    """
    # For demo purposes, accept any key or no key
    # In production: validate against database/secret manager
    if x_api_key is None:
        logger.warning("Request without API key")
    return x_api_key


# ============================================================================
# Mock ML Models (Replace with real models in production)
# ============================================================================

class RecommendationModel:
    """
    Mock recommendation model using collaborative filtering approach.

    In production, this would:
    - Load a trained model from Vertex AI Model Registry
    - Fetch features from Feature Store
    - Use embeddings or matrix factorization
    """

    def __init__(self):
        self.version = "v1.2.0"
        logger.info("Recommendation model loaded")

    def get_user_features(self, user_id: str, bq_client: bigquery.Client) -> Dict[str, float]:
        """Fetch user engagement features from BigQuery."""
        try:
            query = f"""
                SELECT
                    days_active_7d,
                    sessions_7d,
                    minutes_watched_7d,
                    unique_content_7d,
                    avg_engagement_score_7d,
                    video_completions_7d,
                    comments_7d,
                    shares_7d,
                    activity_rate_7d,
                    churn_risk_segment
                FROM `{PROJECT_ID}.{DATASET_ID}.user_engagement_features`
                WHERE user_id = @user_id
                ORDER BY feature_date DESC
                LIMIT 1
            """

            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("user_id", "STRING", user_id)
                ]
            )

            result = bq_client.query(query, job_config=job_config).result()
            row = next(result, None)

            if row:
                return dict(row.items())
            else:
                # Return default features for new users
                return {
                    "days_active_7d": 0,
                    "sessions_7d": 0,
                    "minutes_watched_7d": 0.0,
                    "avg_engagement_score_7d": 0.0,
                    "activity_rate_7d": 0.0,
                }
        except Exception as e:
            logger.error(f"Error fetching user features: {e}")
            return {}

    def predict(
        self,
        user_id: str,
        num_recommendations: int,
        context: Optional[UserContext],
        bq_client: bigquery.Client
    ) -> List[ContentRecommendation]:
        """Generate personalized recommendations."""

        # Fetch user features
        user_features = self.get_user_features(user_id, bq_client)

        # Mock content catalog (in production: query from BigQuery)
        mock_content = [
            {
                "content_id": "vid_001",
                "title": "Data Engineering Best Practices 2024",
                "content_type": "video",
                "genre": "technology",
                "duration": 1800,
            },
            {
                "content_id": "vid_002",
                "title": "Machine Learning in Production",
                "content_type": "video",
                "genre": "technology",
                "duration": 2400,
            },
            {
                "content_id": "art_001",
                "title": "The Future of Cloud Computing",
                "content_type": "article",
                "genre": "technology",
                "duration": 600,
            },
            {
                "content_id": "vid_003",
                "title": "Building Scalable Data Pipelines",
                "content_type": "video",
                "genre": "technology",
                "duration": 2100,
            },
            {
                "content_id": "pod_001",
                "title": "Tech Trends Podcast: AI Revolution",
                "content_type": "podcast",
                "genre": "technology",
                "duration": 3600,
            },
            {
                "content_id": "vid_004",
                "title": "Kubernetes Architecture Explained",
                "content_type": "video",
                "genre": "technology",
                "duration": 1500,
            },
            {
                "content_id": "vid_005",
                "title": "FastAPI Tutorial for Beginners",
                "content_type": "video",
                "genre": "programming",
                "duration": 2700,
            },
            {
                "content_id": "art_002",
                "title": "Microservices vs Monoliths: A Comparison",
                "content_type": "article",
                "genre": "technology",
                "duration": 480,
            },
            {
                "content_id": "vid_006",
                "title": "Terraform Infrastructure as Code",
                "content_type": "video",
                "genre": "devops",
                "duration": 1920,
            },
            {
                "content_id": "vid_007",
                "title": "BigQuery Optimization Tips",
                "content_type": "video",
                "genre": "data",
                "duration": 1440,
            },
        ]

        # Calculate recommendation scores based on user features
        # In production: use trained model embeddings
        recommendations = []
        for content in mock_content:
            # Simulate scoring based on user engagement
            engagement_factor = user_features.get("avg_engagement_score_7d", 50) / 100

            # Random score with some personalization
            base_score = np.random.uniform(0.5, 0.95)
            personalized_score = base_score * 0.7 + engagement_factor * 0.3

            # Add time-of-day boost
            if context and context.time_of_day == "evening" and content["content_type"] == "video":
                personalized_score *= 1.1

            # Clip to [0, 1]
            personalized_score = min(1.0, personalized_score)

            # Determine recommendation reason
            reasons = []
            if user_features.get("video_completions_7d", 0) > 5 and content["content_type"] == "video":
                reasons.append("You frequently complete videos")
            if engagement_factor > 0.7:
                reasons.append("Matches your high engagement pattern")
            if context and context.platform == "mobile" and content["duration"] < 1800:
                reasons.append("Short duration perfect for mobile")

            reason = reasons[0] if reasons else "Popular in your category"

            recommendations.append(
                ContentRecommendation(
                    content_id=content["content_id"],
                    title=content["title"],
                    content_type=content["content_type"],
                    score=round(personalized_score, 3),
                    reason=reason,
                    metadata={
                        "genre": content["genre"],
                        "duration_seconds": content["duration"],
                    }
                )
            )

        # Sort by score and return top N
        recommendations.sort(key=lambda x: x.score, reverse=True)
        return recommendations[:num_recommendations]


class ChurnModel:
    """
    Mock churn prediction model.

    In production, this would:
    - Load trained XGBoost/LightGBM model from Vertex AI
    - Use SHAP values for feature importance
    - Provide explainable predictions
    """

    def __init__(self):
        self.version = "v1.1.0"
        logger.info("Churn prediction model loaded")

    def predict(
        self,
        user_id: str,
        bq_client: bigquery.Client,
        include_features: bool = False
    ) -> Dict[str, Any]:
        """Predict churn probability for user."""

        try:
            # Fetch user features
            query = f"""
                SELECT
                    days_active_7d,
                    days_active_30d,
                    sessions_7d,
                    minutes_watched_7d,
                    avg_engagement_score_7d,
                    engagement_trend_3d,
                    video_completions_7d,
                    activity_rate_7d,
                    activity_rate_30d,
                    churn_risk_segment
                FROM `{PROJECT_ID}.{DATASET_ID}.user_engagement_features`
                WHERE user_id = @user_id
                ORDER BY feature_date DESC
                LIMIT 1
            """

            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("user_id", "STRING", user_id)
                ]
            )

            result = bq_client.query(query, job_config=job_config).result()
            row = next(result, None)

            if not row:
                # New user - low churn risk
                return {
                    "churn_probability": 0.15,
                    "churn_risk_level": "low",
                    "risk_factors": ["New user - insufficient data"],
                    "features": {} if include_features else None,
                }

            features = dict(row.items())

            # Mock churn prediction based on engagement metrics
            # In production: use trained model
            churn_score = 0.0
            risk_factors = []

            # Factor 1: Recent activity
            if features["days_active_7d"] == 0:
                churn_score += 0.4
                risk_factors.append("No activity in last 7 days")
            elif features["days_active_7d"] <= 2:
                churn_score += 0.25
                risk_factors.append("Low activity frequency")

            # Factor 2: Engagement trend
            if features["engagement_trend_3d"] is not None and features["engagement_trend_3d"] < 0.5:
                churn_score += 0.2
                risk_factors.append("Declining engagement trend")

            # Factor 3: Session quality
            if features["minutes_watched_7d"] < 30:
                churn_score += 0.15
                risk_factors.append("Low watch time")

            # Factor 4: Content completion
            if features["video_completions_7d"] == 0:
                churn_score += 0.15
                risk_factors.append("No completed videos")

            # Factor 5: Long-term activity
            if features["activity_rate_30d"] < 0.2:
                churn_score += 0.1
                risk_factors.append("Poor long-term engagement")

            # Clip probability
            churn_probability = min(0.95, max(0.05, churn_score))

            # Determine risk level
            if churn_probability >= 0.7:
                risk_level = "high"
            elif churn_probability >= 0.4:
                risk_level = "medium"
            else:
                risk_level = "low"

            # If no risk factors identified, add positive note
            if not risk_factors:
                risk_factors.append("Healthy engagement pattern")

            return {
                "churn_probability": round(churn_probability, 3),
                "churn_risk_level": risk_level,
                "risk_factors": risk_factors,
                "features": features if include_features else None,
            }

        except Exception as e:
            logger.error(f"Error predicting churn: {e}")
            raise HTTPException(status_code=500, detail=f"Churn prediction failed: {str(e)}")


class ContentClassifier:
    """
    Mock content classification model.

    In production, this would:
    - Use pre-trained NLP models (BERT, GPT)
    - Fine-tuned on media content dataset
    - Multi-task learning for genre, sentiment, quality
    """

    def __init__(self):
        self.version = "v1.0.0"
        logger.info("Content classifier loaded")

    def predict(
        self,
        title: str,
        description: Optional[str],
        duration_seconds: Optional[int]
    ) -> Dict[str, Any]:
        """Classify content into genre, sentiment, quality."""

        # Mock classification based on keywords
        # In production: use trained NLP model

        title_lower = title.lower()
        desc_lower = description.lower() if description else ""
        text = f"{title_lower} {desc_lower}"

        # Genre classification (simple keyword matching)
        genre_scores = {
            "technology": sum(word in text for word in ["data", "cloud", "ml", "ai", "engineering", "software", "tech", "kubernetes", "python"]),
            "programming": sum(word in text for word in ["code", "tutorial", "programming", "developer", "api", "function"]),
            "business": sum(word in text for word in ["business", "strategy", "management", "leadership", "startup"]),
            "entertainment": sum(word in text for word in ["movie", "show", "series", "entertainment", "comedy", "drama"]),
            "education": sum(word in text for word in ["learn", "course", "tutorial", "guide", "beginner", "explained"]),
        }

        predicted_genre = max(genre_scores, key=genre_scores.get)
        genre_confidence = min(0.95, 0.5 + (genre_scores[predicted_genre] * 0.1))

        # Sentiment analysis (mock)
        positive_words = ["best", "great", "amazing", "excellent", "optimize", "improve", "success"]
        negative_words = ["worst", "fail", "problem", "issue", "bug", "error"]

        positive_count = sum(word in text for word in positive_words)
        negative_count = sum(word in text for word in negative_words)

        if positive_count > negative_count:
            sentiment = "positive"
            sentiment_score = min(0.9, 0.1 + (positive_count * 0.15))
        elif negative_count > positive_count:
            sentiment = "negative"
            sentiment_score = max(-0.9, -0.1 - (negative_count * 0.15))
        else:
            sentiment = "neutral"
            sentiment_score = 0.0

        # Quality score (based on title length, description, duration)
        quality_score = 0.5

        if len(title) > 20:
            quality_score += 0.1
        if description and len(description) > 100:
            quality_score += 0.2
        if duration_seconds and 600 <= duration_seconds <= 3600:
            quality_score += 0.2

        quality_score = min(0.95, quality_score)

        # Generate tags
        tags = []
        if "tutorial" in text or "guide" in text:
            tags.append("tutorial")
        if "beginner" in text:
            tags.append("beginner-friendly")
        if "advanced" in text:
            tags.append("advanced")
        if "practical" in text:
            tags.append("practical")
        if duration_seconds and duration_seconds < 900:
            tags.append("short-form")
        elif duration_seconds and duration_seconds > 2400:
            tags.append("long-form")

        # Add genre as tag
        tags.append(predicted_genre)

        return {
            "predicted_genre": predicted_genre,
            "genre_confidence": round(genre_confidence, 3),
            "sentiment": sentiment,
            "sentiment_score": round(sentiment_score, 3),
            "quality_score": round(quality_score, 3),
            "tags": tags,
        }


# Initialize models
recommendation_model = RecommendationModel()
churn_model = ChurnModel()
content_classifier = ContentClassifier()


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/", response_model=Dict[str, Any])
async def root():
    """Root endpoint with API information."""
    return {
        "service": "Media Business ML API",
        "version": "1.0.0",
        "description": "Production ML prediction service",
        "endpoints": {
            "health": "/health",
            "recommendations": "/recommend",
            "churn_prediction": "/predict/churn",
            "content_classification": "/classify/content",
            "docs": "/docs",
            "redoc": "/redoc",
        },
        "models": {
            "recommendation": recommendation_model.version,
            "churn": churn_model.version,
            "content_classifier": content_classifier.version,
        }
    }


@app.get("/health", response_model=HealthResponse)
async def health_check(bq_client: bigquery.Client = Depends(get_bigquery_client)):
    """Health check endpoint with dependency status."""

    # Check BigQuery connectivity
    try:
        query = "SELECT 1"
        bq_client.query(query).result()
        bq_status = "healthy"
    except Exception as e:
        logger.error(f"BigQuery health check failed: {e}")
        bq_status = "unhealthy"

    overall_status = "healthy" if bq_status == "healthy" else "degraded"

    return HealthResponse(
        status=overall_status,
        service="ml-api",
        version="1.0.0",
        timestamp=datetime.utcnow().isoformat(),
        dependencies={
            "bigquery": bq_status,
            "recommendation_model": "loaded",
            "churn_model": "loaded",
            "content_classifier": "loaded",
        }
    )


@app.post("/recommend", response_model=RecommendationResponse)
async def get_recommendations(
    request: RecommendationRequest,
    bq_client: bigquery.Client = Depends(get_bigquery_client),
    api_key: str = Depends(verify_api_key),
):
    """
    Generate personalized content recommendations for a user.

    This endpoint uses collaborative filtering and user engagement features
    to recommend relevant content.
    """
    try:
        logger.info(f"Generating recommendations for user {request.user_id}")

        # Generate recommendations
        recommendations = recommendation_model.predict(
            user_id=request.user_id,
            num_recommendations=request.num_recommendations,
            context=request.context,
            bq_client=bq_client,
        )

        # Identify personalization factors
        personalization_factors = [
            "User engagement history",
            "Content completion patterns",
            "Time-of-day preferences",
        ]

        if request.context:
            if request.context.platform:
                personalization_factors.append(f"Platform: {request.context.platform}")
            if request.context.device_type:
                personalization_factors.append(f"Device: {request.context.device_type}")

        return RecommendationResponse(
            user_id=request.user_id,
            recommendations=recommendations,
            model_version=recommendation_model.version,
            generated_at=datetime.utcnow().isoformat(),
            personalization_factors=personalization_factors,
        )

    except Exception as e:
        logger.error(f"Recommendation error: {e}")
        raise HTTPException(status_code=500, detail=f"Recommendation generation failed: {str(e)}")


@app.post("/predict/churn", response_model=ChurnPredictionResponse)
async def predict_churn(
    request: ChurnPredictionRequest,
    bq_client: bigquery.Client = Depends(get_bigquery_client),
    api_key: str = Depends(verify_api_key),
):
    """
    Predict churn probability for a user.

    Returns churn risk level and recommended retention actions.
    """
    try:
        logger.info(f"Predicting churn for user {request.user_id}")

        # Get prediction
        prediction = churn_model.predict(
            user_id=request.user_id,
            bq_client=bq_client,
            include_features=request.include_features,
        )

        # Generate recommended actions based on risk level
        if prediction["churn_risk_level"] == "high":
            actions = [
                "Send personalized content recommendations",
                "Offer limited-time promotion or discount",
                "Trigger engagement campaign via email/push notification",
                "Assign to customer success team for outreach",
            ]
        elif prediction["churn_risk_level"] == "medium":
            actions = [
                "Send re-engagement email with popular content",
                "Highlight new content in user's preferred categories",
                "Prompt for feedback on user experience",
            ]
        else:
            actions = [
                "Continue monitoring engagement patterns",
                "Maintain current content recommendation strategy",
            ]

        return ChurnPredictionResponse(
            user_id=request.user_id,
            churn_probability=prediction["churn_probability"],
            churn_risk_level=prediction["churn_risk_level"],
            risk_factors=prediction["risk_factors"],
            recommended_actions=actions,
            model_version=churn_model.version,
            prediction_date=datetime.utcnow().isoformat(),
            features=prediction.get("features"),
        )

    except Exception as e:
        logger.error(f"Churn prediction error: {e}")
        raise HTTPException(status_code=500, detail=f"Churn prediction failed: {str(e)}")


@app.post("/classify/content", response_model=ContentClassificationResponse)
async def classify_content(
    request: ContentClassificationRequest,
    api_key: str = Depends(verify_api_key),
):
    """
    Classify content into genre, sentiment, and quality scores.

    Useful for automated content tagging and organization.
    """
    try:
        logger.info(f"Classifying content: {request.title}")

        # Get classification
        classification = content_classifier.predict(
            title=request.title,
            description=request.description,
            duration_seconds=request.duration_seconds,
        )

        return ContentClassificationResponse(
            content_id=request.content_id,
            predicted_genre=classification["predicted_genre"],
            genre_confidence=classification["genre_confidence"],
            sentiment=classification["sentiment"],
            sentiment_score=classification["sentiment_score"],
            quality_score=classification["quality_score"],
            tags=classification["tags"],
            model_version=content_classifier.version,
        )

    except Exception as e:
        logger.error(f"Content classification error: {e}")
        raise HTTPException(status_code=500, detail=f"Content classification failed: {str(e)}")


# ============================================================================
# Application Startup/Shutdown
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize models and connections on startup."""
    logger.info("🚀 ML API starting up...")
    logger.info(f"Project ID: {PROJECT_ID}")
    logger.info(f"Models loaded: Recommendation {recommendation_model.version}, Churn {churn_model.version}, Classifier {content_classifier.version}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("👋 ML API shutting down...")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info",
        access_log=True,
    )
