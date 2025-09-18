"""
Database models and schemas for the Market Analysis AI System
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from pydantic import BaseModel, Field
from bson import ObjectId


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic models"""
    
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)
    
    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")


class BaseDocument(BaseModel):
    """Base document with common fields"""
    
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class MarketDataType(str, Enum):
    """Types of market data"""
    STOCK_INDEX = "stock_index"
    CURRENCY = "currency"
    COMMODITY = "commodity"
    INTEREST_RATE = "interest_rate"
    INFLATION = "inflation"
    EMPLOYMENT = "employment"
    VOLATILITY = "volatility"


class Region(str, Enum):
    """Geographic regions"""
    US = "US"
    EU = "EU"
    CHINA = "CHINA"
    GLOBAL = "GLOBAL"


class MarketData(BaseDocument):
    """Market data document structure"""
    
    date: datetime
    symbol: str  # e.g., "SPX", "USD/EUR", "GOLD"
    name: str  # Human-readable name
    data_type: MarketDataType
    region: Region
    
    # Current values
    current_value: float
    previous_day_value: Optional[float] = None
    previous_week_value: Optional[float] = None
    previous_month_value: Optional[float] = None
    previous_year_value: Optional[float] = None
    
    # Calculated changes
    daily_change: Optional[float] = None
    daily_change_percent: Optional[float] = None
    weekly_change: Optional[float] = None
    weekly_change_percent: Optional[float] = None
    monthly_change: Optional[float] = None
    monthly_change_percent: Optional[float] = None
    yearly_change: Optional[float] = None
    yearly_change_percent: Optional[float] = None
    
    # Metadata
    source: str  # e.g., "yahoo_finance", "fred_api"
    currency: Optional[str] = None
    unit: Optional[str] = None
    raw_data: Optional[Dict[str, Any]] = None  # Store original API response


class AgentType(str, Enum):
    """Types of AI research agents"""
    STATISTICAL_DATA = "statistical_data"
    POLITICAL_OVERVIEW = "political_overview"
    COMMODITIES = "commodities"
    FINANCIAL_NEWS = "financial_news"
    FINAL_ANALYSIS = "final_analysis"


class ConfidenceLevel(str, Enum):
    """Confidence levels for analyses"""
    VERY_HIGH = "very_high"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    VERY_LOW = "very_low"


class RiskLevel(str, Enum):
    """Risk assessment levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    MINIMAL = "minimal"


class MarketSentiment(str, Enum):
    """Overall market sentiment"""
    VERY_BULLISH = "very_bullish"
    BULLISH = "bullish"
    NEUTRAL = "neutral"
    BEARISH = "bearish"
    VERY_BEARISH = "very_bearish"


class ResearchReport(BaseDocument):
    """Individual AI agent research report"""
    
    date: datetime
    agent_type: AgentType
    
    # Analysis content
    executive_summary: str
    key_findings: List[str]
    detailed_analysis: str
    
    # Structured data
    metrics_analyzed: List[str]
    data_sources: List[str]
    
    # Assessments
    confidence_score: ConfidenceLevel
    market_impact_assessment: RiskLevel
    affected_sectors: List[str]
    affected_regions: List[Region]
    
    # Agent-specific data
    raw_output: Dict[str, Any]  # Store full agent response
    processing_time_seconds: float
    
    # Quality metrics
    data_quality_score: float = Field(ge=0.0, le=1.0)
    completeness_score: float = Field(ge=0.0, le=1.0)


class TrendDirection(str, Enum):
    """Trend direction indicators"""
    STRONG_UP = "strong_up"
    UP = "up"
    SIDEWAYS = "sideways"
    DOWN = "down"
    STRONG_DOWN = "strong_down"


class TimeHorizon(str, Enum):
    """Analysis time horizons"""
    SHORT_TERM = "short_term"  # 1-4 weeks
    MEDIUM_TERM = "medium_term"  # 1-6 months
    LONG_TERM = "long_term"  # 6+ months to 2 years


class PredictionScenario(BaseModel):
    """Market prediction scenario"""
    
    scenario_name: str
    probability: float = Field(ge=0.0, le=1.0)
    description: str
    key_assumptions: List[str]
    potential_catalysts: List[str]
    risk_factors: List[str]


class FinalAnalysis(BaseDocument):
    """Comprehensive daily market analysis"""
    
    date: datetime
    
    # Executive summary
    executive_summary: str
    overall_sentiment: MarketSentiment
    key_developments: List[str]
    
    # Trend analysis
    short_term_trend: TrendDirection
    medium_term_trend: TrendDirection
    long_term_trend: TrendDirection
    trend_confidence: ConfidenceLevel
    
    # Regional analysis
    us_outlook: str
    eu_outlook: str
    china_outlook: str
    regional_correlations: str
    
    # Risk assessment
    market_volatility_risk: RiskLevel
    geopolitical_risk: RiskLevel
    inflation_risk: RiskLevel
    currency_risk: RiskLevel
    systemic_risk: RiskLevel
    
    # Predictions
    prediction_scenarios: List[PredictionScenario]
    sectors_to_watch: List[str]
    potential_catalysts: List[str]
    
    # Actionable intelligence
    recommendations: List[str]
    opportunities: List[str]
    risk_mitigation: List[str]
    
    # Source reports
    source_report_ids: List[PyObjectId]
    
    # Analysis metadata
    total_processing_time_seconds: float
    data_sources_count: int
    overall_confidence: ConfidenceLevel
    
    # Historical context
    comparison_to_previous_day: str
    comparison_to_previous_week: str
    historical_pattern_notes: str


class EmailStatus(str, Enum):
    """Email delivery status"""
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    RETRYING = "retrying"


class EmailLog(BaseDocument):
    """Email delivery log"""
    
    date: datetime
    analysis_id: PyObjectId
    
    # Email details
    recipient_emails: List[str]
    subject: str
    
    # Delivery status
    status: EmailStatus
    sent_at: Optional[datetime] = None
    delivery_attempts: int = 0
    
    # Error tracking
    error_message: Optional[str] = None
    smtp_server_used: Optional[str] = None
    
    # Email content metadata
    html_size_bytes: int
    attachments_count: int = 0
    
    # Performance metrics
    generation_time_seconds: float
    send_time_seconds: Optional[float] = None


class SystemMetrics(BaseDocument):
    """System performance and health metrics"""
    
    date: datetime
    
    # Execution metrics
    total_execution_time_seconds: float
    data_collection_time_seconds: float
    ai_analysis_time_seconds: float
    report_generation_time_seconds: float
    email_delivery_time_seconds: float
    
    # Data quality metrics
    api_success_rate: float = Field(ge=0.0, le=1.0)
    data_completeness_rate: float = Field(ge=0.0, le=1.0)
    ai_agent_success_rate: float = Field(ge=0.0, le=1.0)
    
    # Error counts
    api_errors: int = 0
    ai_errors: int = 0
    database_errors: int = 0
    email_errors: int = 0
    
    # Resource usage
    memory_usage_mb: float
    cpu_usage_percent: float
    
    # Alert flags
    system_health_status: str  # "healthy", "warning", "critical"
    alerts_generated: List[str]