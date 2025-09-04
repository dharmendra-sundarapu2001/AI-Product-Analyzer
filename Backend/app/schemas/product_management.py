from typing import Optional, List, Dict, Any
from pydantic import BaseModel, validator, Field
from datetime import datetime
from decimal import Decimal

class CategoryResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    parent_category_id: Optional[int] = None
    
    class Config:
        from_attributes = True

class BrandResponse(BaseModel):
    id: int
    name: str
    country: Optional[str] = None
    website: Optional[str] = None
    established_year: Optional[int] = None
    
    class Config:
        from_attributes = True

class ProductCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200, description="Product name")
    category_id: int = Field(..., description="Category ID")
    brand_id: int = Field(..., description="Brand ID")
    description: Optional[str] = Field(None, max_length=2000, description="Product description")
    specifications: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Product specifications as JSON")
    colors: Optional[str] = Field(None, max_length=500, description="Available colors (comma-separated)")
    sizes: Optional[str] = Field(None, max_length=200, description="Available sizes (comma-separated)")
    base_price: Optional[Decimal] = Field(None, ge=0, description="Base price")
    currency: Optional[str] = Field("INR", max_length=10, description="Currency code")
    model: Optional[str] = Field(None, max_length=100, description="Product model")
    sku: Optional[str] = Field(None, max_length=100, description="Stock Keeping Unit")
    launch_date: Optional[datetime] = Field(None, description="Product launch date")
    key_strengths: Optional[List[str]] = Field(default_factory=list, description="Key product strengths")
    areas_of_concern: Optional[List[str]] = Field(default_factory=list, description="Areas of concern")
    
    @validator('name')
    def validate_name(cls, v):
        if not v or not v.strip():
            raise ValueError('Product name cannot be empty')
        return v.strip()
    
    @validator('colors')
    def validate_colors(cls, v):
        if v:
            colors = [color.strip() for color in v.split(',')]
            if len(colors) > 20:  # Reasonable limit
                raise ValueError('Too many colors specified (max 20)')
            return ','.join(colors)
        return v
    
    @validator('currency')
    def validate_currency(cls, v):
        if v:
            valid_currencies = ['INR', 'USD', 'EUR', 'GBP', 'CAD', 'AUD', 'JPY']
            if v.upper() not in valid_currencies:
                raise ValueError(f'Currency must be one of: {", ".join(valid_currencies)}')
            return v.upper()
        return 'INR'

class ProductUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    category_id: Optional[int] = None
    brand_id: Optional[int] = None
    description: Optional[str] = Field(None, max_length=2000)
    specifications: Optional[Dict[str, Any]] = None
    colors: Optional[str] = Field(None, max_length=500)
    sizes: Optional[str] = Field(None, max_length=200)
    base_price: Optional[Decimal] = Field(None, ge=0)
    currency: Optional[str] = Field(None, max_length=10)
    model: Optional[str] = Field(None, max_length=100)
    sku: Optional[str] = Field(None, max_length=100)
    launch_date: Optional[datetime] = None
    key_strengths: Optional[List[str]] = None
    areas_of_concern: Optional[List[str]] = None
    status: Optional[str] = Field(None, pattern="^(active|inactive)$")

class ProductResponse(BaseModel):
    id: int
    name: str
    category: str
    brand: str
    description: Optional[str] = None
    specifications: Optional[Dict[str, Any]] = None
    colors: Optional[str] = None
    sizes: Optional[str] = None
    base_price: Optional[float] = None
    currency: str
    model: Optional[str] = None
    sku: Optional[str] = None
    launch_date: Optional[datetime] = None
    key_strengths: Optional[List[str]] = None
    areas_of_concern: Optional[List[str]] = None
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class ProductSearchRequest(BaseModel):
    category_id: Optional[int] = None
    brand_id: Optional[int] = None
    search: Optional[str] = Field(None, max_length=200)
    min_price: Optional[Decimal] = Field(None, ge=0)
    max_price: Optional[Decimal] = Field(None, ge=0)
    skip: int = Field(0, ge=0)
    limit: int = Field(20, ge=1, le=100)
    
    @validator('max_price')
    def validate_price_range(cls, v, values):
        if v is not None and 'min_price' in values and values['min_price'] is not None:
            if v < values['min_price']:
                raise ValueError('max_price must be greater than or equal to min_price')
        return v

class BulkProductImportRequest(BaseModel):
    products: List[ProductCreateRequest] = Field(..., min_items=1, max_items=100)
    
    class Config:
        json_schema_extra = {
            "example": {
                "products": [
                    {
                        "name": "iPhone 15 Pro",
                        "category_id": 2,
                        "brand_id": 2,
                        "description": "Latest iPhone with titanium design",
                        "specifications": {
                            "storage": ["128GB", "256GB", "512GB", "1TB"],
                            "ram": "8GB",
                            "camera": "48MP",
                            "display": "6.1 inch"
                        },
                        "colors": "Natural Titanium,Blue Titanium,White Titanium,Black Titanium",
                        "sizes": "6.1 inch",
                        "base_price": 134900.00,
                        "currency": "INR",
                        "model": "A3101",
                        "sku": "APL-15P-128"
                    }
                ]
            }
        }

class ProductValidationResponse(BaseModel):
    is_valid: bool
    errors: List[str] = []
    warnings: List[str] = []
    suggestions: List[str] = []

class ProductStatsResponse(BaseModel):
    total_products: int
    active_products: int
    inactive_products: int
    categories_count: int
    brands_count: int
    recent_additions: int  # Last 30 days
