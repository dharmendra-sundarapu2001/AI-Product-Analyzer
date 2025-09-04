from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class ProductRequest(BaseModel):
    product_name: str = Field(min_length=1, max_length=200)
    region: Optional[str] = Field(default="IN", max_length=10)

class OfferDetails(BaseModel):
    price: Optional[float] = None
    currency: str = "USD"
    formatted_price: Optional[str] = None
    availability: Optional[str] = None
    shipping: Optional[str] = None
    delivery_time: Optional[str] = None
    return_policy: Optional[str] = None
    warranty_info: Optional[str] = None
    policies: Optional[str] = None
    website: Optional[str] = None
    url: Optional[str] = None

class VendorRanking(BaseModel):
    name: str
    score: float = Field(..., ge=0, le=100)
    justification: str
    offer: OfferDetails
    source: str
    vendor_type: Optional[str] = None
    reputation_score: Optional[float] = None
    rank: Optional[int] = None
    url: Optional[str] = None

class InsightEvidence(BaseModel):
    theme: str
    evidence: str
    source: str

class DataQuality(BaseModel):
    coverage: str
    potential_bias: Optional[str] = None
    risk_factors: Optional[str] = None

class ProductAnalysisData(BaseModel):
    overall_sentiment: float = Field(..., ge=0, le=5)
    key_strengths: List[InsightEvidence]
    key_weaknesses: List[InsightEvidence]
    data_quality: DataQuality
    product_overview: Optional[str] = None  # Add product overview

class NotableInsight(BaseModel):
    insight: str
    evidence: str
    source: str

class AnalysisMetadata(BaseModel):
    query_time: datetime
    sources_analyzed: int
    reviews_analyzed: int

class ProductInfo(BaseModel):
    name: str
    description: Optional[str] = None
    specifications: Optional[Dict[str, Any]] = None

class ProductAnalysisResponse(BaseModel):
    session_id: str
    product: ProductInfo
    analysis: ProductAnalysisData
    vendors: List[VendorRanking]
    notable_insights: List[NotableInsight]
    metadata: AnalysisMetadata

class FollowUpQuestion(BaseModel):
    session_id: str
    question: str = Field(..., min_length=1, max_length=500)

class ConversationEvidence(BaseModel):
    content: str
    source: str

class FollowUpResponse(BaseModel):
    answer: str
    evidence: List[ConversationEvidence]
    confidence: float = Field(..., ge=0, le=1)

class AnalysisStatus(BaseModel):
    session_id: str
    status: str  # processing, completed, failed
    progress: Optional[float] = None
    message: Optional[str] = None
