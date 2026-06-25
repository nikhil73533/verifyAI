"""
Core Enums
Centralized enum definitions used across the application.
"""

from enum import Enum


class RequestType(str, Enum):
    """Classification of incoming user requests."""
    NORMAL_QUERY = "normal_query"
    YOUTUBE_ANALYSIS = "youtube_analysis"
    CLAIM_ANALYSIS = "claim_analysis"
    EVIDENCE_UPLOAD = "evidence_upload"
    MIXED = "mixed"


class ClaimCategory(str, Enum):
    """Extensible claim categories (35+)."""
    # Core fact-checking categories
    STATISTICAL = "statistical"
    HISTORICAL = "historical"
    SCIENTIFIC = "scientific"
    GEOGRAPHIC = "geographic"
    ATTRIBUTION = "attribution"
    LEGAL = "legal"
    ECONOMIC = "economic"
    GENERAL_FACT = "general_fact"
    # Domain-specific categories
    POLITICAL = "political"
    TECHNOLOGY = "technology"
    MEDICINE = "medicine"
    FINANCE = "finance"
    SPORTS = "sports"
    EDUCATION = "education"
    ENVIRONMENT = "environment"
    ENTERTAINMENT = "entertainment"
    BUSINESS = "business"
    HEALTH = "health"
    SOCIAL_ISSUES = "social_issues"
    MILITARY = "military"
    RELIGION = "religion"
    CULTURE = "culture"
    AI = "ai"
    SOFTWARE_ENGINEERING = "software_engineering"
    MATHEMATICS = "mathematics"
    PSYCHOLOGY = "psychology"
    PHILOSOPHY = "philosophy"
    LINGUISTICS = "linguistics"
    ASTRONOMY = "astronomy"
    ENGINEERING = "engineering"
    AGRICULTURE = "agriculture"
    # New extensible categories
    CLIMATE = "climate"
    CYBERSECURITY = "cybersecurity"
    STARTUPS = "startups"
    REAL_ESTATE = "real_estate"
    LAW = "law"
    SCIENCE = "science"
    GEOPOLITICS = "geopolitics"
    ENERGY = "energy"
    CRYPTOCURRENCY = "cryptocurrency"
    FOOD_NUTRITION = "food_nutrition"
    # Catch-all
    OTHER = "other"


class MessageRole(str, Enum):
    """Chat message roles."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ConversationStatus(str, Enum):
    """Conversation lifecycle states."""
    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"


class VideoStatus(str, Enum):
    """Video analysis pipeline states."""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class Verdict(str, Enum):
    """Possible claim verdicts."""
    TRUE = "True"
    MOSTLY_TRUE = "Mostly True"
    PARTIALLY_TRUE = "Partially True"
    MISLEADING = "Misleading"
    FALSE = "False"
    UNVERIFIABLE = "Unverifiable"


class QueryType(str, Enum):
    """Query routing classification."""
    CLAIM_VERIFICATION = "claim_verification"
    KNOWLEDGE_QUERY = "knowledge_query"
    DOCUMENT_QUERY = "document_query"
    CONVERSATIONAL = "conversational"
    YOUTUBE_ANALYSIS = "youtube_analysis"
