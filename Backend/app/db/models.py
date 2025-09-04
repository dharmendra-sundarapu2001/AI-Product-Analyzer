from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean, JSON, ForeignKey, DECIMAL
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from app.db.database import Base
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic user info
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    given_name = Column(String)
    family_name = Column(String)
    picture = Column(String)
    
    # Traditional authentication
    hashed_password = Column(String)  # For traditional login
    
    # OAuth authentication
    google_id = Column(String, unique=True, index=True)  # Google sub ID
    
    # Authentication method tracking
    auth_method = Column(String, default="email")  # "email", "google", "both"
    
    # User status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)  # Email verification status
    
    # Timestamps
    last_login = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    analyses = relationship("ProductAnalysis", back_populates="user")
    conversation_sessions = relationship("ConversationSession", back_populates="user")
class Category(Base):
    __tablename__ = "categories"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    parent_category_id = Column(Integer, ForeignKey("categories.id"))
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    products = relationship("Product", back_populates="category")
class Brand(Base):
    __tablename__ = "brands"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    country = Column(String(50))
    website = Column(String(200))
    established_year = Column(Integer)
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    products = relationship("Product", back_populates="brand")
class Product(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"))
    brand_id = Column(Integer, ForeignKey("brands.id"))
    description = Column(Text)
    specifications = Column(JSON)  # Detailed product specs
    colors = Column(String(500))  # Available colors
    sizes = Column(String(200))   # Available sizes
    base_price = Column(DECIMAL(10, 2))
    currency = Column(String(10), default='INR')
    model = Column(String(100))
    sku = Column(String(100))
    launch_date = Column(DateTime)
    status = Column(String(20), default='active')

    key_strengths = Column(JSON)  
    areas_of_concern = Column(JSON)  
    
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    category = relationship("Category", back_populates="products")
    brand = relationship("Brand", back_populates="products")
    analyses = relationship("ProductAnalysis", back_populates="product")
    insights = relationship("ProductInsight", back_populates="product")
    reviews = relationship("ProductReview", back_populates="product")
    vendors = relationship("Vendor", back_populates="product")
class ProductAnalysis(Base):
    __tablename__ = "product_analyses"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"))  # Link to Product catalog
    product_name = Column(String, nullable=False)
    region = Column(String, default="IN")
    status = Column(String, default="processing",index=True)  # processing, completed, failed
    
    # User association
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # Product information (can be dynamic per analysis)
    product_description = Column(Text)
    specifications = Column(JSON)
    
    # Analysis results
    overall_sentiment = Column(Float)
    analysis_summary = Column(Text)
    
    # Metadata
    sources_analyzed = Column(Integer, default=0)
    reviews_analyzed = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="analyses")
    product = relationship("Product", back_populates="analyses")
    vendors = relationship("Vendor", back_populates="analysis")
    insights = relationship("ProductInsight", back_populates="analysis")
    reviews = relationship("ProductReview", back_populates="analysis")
    conversation_sessions = relationship("ConversationSession", back_populates="analysis")
class Vendor(Base):
    __tablename__ = "vendors"
    
    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("product_analyses.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    
    # Vendor details
    name = Column(String(200), nullable=False)
    score = Column(DECIMAL(5, 2), nullable=False)
    justification = Column(Text)
    website = Column(String(200))
    vendor_type = Column(String(50))  # 'official', 'retailer', 'marketplace'
    rank = Column(Integer, index=True)

    # Pricing and availability
    price = Column(DECIMAL(10, 2))
    currency = Column(String(10), default="INR")
    availability = Column(String(100))
    shipping_info = Column(Text)
    return_policy = Column(Text)
    warranty_info = Column(Text)
    policies = Column(Text)
    
    # Vendor reputation and metrics
    reputation_score = Column(DECIMAL(3, 2))
    discount_percentage = Column(DECIMAL(5, 2))
    delivery_time = Column(String(100))
    
    # Source information
    source_url = Column(Text)
    source_name = Column(String(200))
    
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    analysis = relationship("ProductAnalysis", back_populates="vendors")
    product = relationship("Product", back_populates="vendors")
class ProductInsight(Base):
    __tablename__ = "product_insights"
    
    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("product_analyses.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    
    # Enhanced insight categorization
    type = Column(String(50))  # 'strength', 'weakness', 'notable_insight'
    insight_type = Column(String(50))  # 'strength', 'weakness', 'feature', 'concern'
    theme = Column(String(200))  # Performance, Design, Price, Battery, etc.
    title = Column(String(200))  # Short title for the insight
    content = Column(Text)  # Detailed insight content
    description = Column(Text)  # Additional description
    evidence = Column(Text)  # Supporting evidence
    source = Column(String(100))  # Source of insight
    
    # Confidence and metrics
    confidence = Column(DECIMAL(3, 2), default=0.0)
    confidence_score = Column(DECIMAL(3, 2))  # Alternative confidence metric
    mention_count = Column(Integer, default=1)  # How often mentioned
    category = Column(String(100))  # Broader categorization
    source_reviews = Column(Integer, default=0)  # Number of reviews supporting this
    
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    analysis = relationship("ProductAnalysis", back_populates="insights")
    product = relationship("Product", back_populates="insights")
class ProductReview(Base):
    __tablename__ = "product_reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("product_analyses.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    vendor_id = Column(Integer, ForeignKey("vendors.id"))
    
    # Review content
    content = Column(Text, nullable=False)
    rating = Column(DECIMAL(3, 2))  # Normalized to 0-5 scale
    original_rating = Column(String(20))  # Original rating format
    sentiment_score = Column(DECIMAL(3, 2))  # Sentiment analysis score
    
    # Review metadata
    helpful_votes = Column(Integer, default=0)
    total_votes = Column(Integer, default=0)
    reviewer_name = Column(String(100))
    reviewer_verified = Column(Boolean, default=False)
    review_date = Column(DateTime)
    review_title = Column(String(200))
    
    # Structured review data
    pros = Column(JSON)  # List of pros
    cons = Column(JSON)  # List of cons
    
    # Source information
    source_url = Column(Text)
    source_name = Column(String(100))
    
    # Processing metadata
    is_processed = Column(Boolean, default=False)
    is_duplicate = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    analysis = relationship("ProductAnalysis", back_populates="reviews")
    product = relationship("Product", back_populates="reviews")
    vendor = relationship("Vendor")
class ConversationSession(Base):
    __tablename__ = "conversation_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))  # Direct user connection
    analysis_id = Column(Integer, ForeignKey("product_analyses.id"))  # Connected to product search
    
    created_at = Column(DateTime, default=func.now())
    last_interaction = Column(DateTime, default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="conversation_sessions")
    analysis = relationship("ProductAnalysis", back_populates="conversation_sessions")
    messages = relationship("ConversationMessage", back_populates="session")
class ConversationMessage(Base):
    __tablename__ = "conversation_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, ForeignKey("conversation_sessions.session_id"))
    
    role = Column(String)  # user, assistant
    content = Column(Text)
    evidence = Column(JSON)  # Supporting evidence for assistant responses
    confidence = Column(DECIMAL(3, 2))
    
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    session = relationship("ConversationSession", back_populates="messages")
