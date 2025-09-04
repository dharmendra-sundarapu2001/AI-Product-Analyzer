from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from app.db.database import get_db
from app.db.models import User, Category, Brand, Product
from app.core.security import get_current_user
from app.schemas.product_management import (
    ProductCreateRequest, ProductResponse, CategoryResponse, 
    BrandResponse, ProductUpdateRequest, BulkProductImportRequest,
    ProductValidationResponse, ProductStatsResponse
)
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/products", tags=["Product Management"])

@router.get("/test-no-auth")
async def test_no_auth():
    """Test endpoint that doesn't require authentication"""
    return {"message": "This endpoint works without authentication", "timestamp": datetime.now()}

@router.get("/categories", response_model=List[CategoryResponse])
async def get_categories(db: Session = Depends(get_db)):
    """Get all product categories for dropdown"""
    try:
        categories = db.query(Category).order_by(Category.name).all()
        return [
            CategoryResponse(
                id=cat.id,
                name=cat.name,
                description=cat.description,
                parent_category_id=cat.parent_category_id
            ) for cat in categories
        ]
    except Exception as e:
        logger.error(f"Error fetching categories: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch categories")

@router.get("/brands", response_model=List[BrandResponse])
async def get_brands(category_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Get brands, optionally filtered by category"""
    try:
        if category_id:
            # Get brands that have products in this category
            brands = db.query(Brand).join(Product).filter(
                Product.category_id == category_id,
                Product.status == 'active'
            ).distinct().order_by(Brand.name).all()
        else:
            brands = db.query(Brand).order_by(Brand.name).all()
        
        return [
            BrandResponse(
                id=brand.id,
                name=brand.name,
                country=brand.country,
                website=brand.website,
                established_year=brand.established_year
            ) for brand in brands
        ]
    except Exception as e:
        logger.error(f"Error fetching brands: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch brands")

@router.post("/add", response_model=ProductResponse)
async def add_product(
    request: Request,
    product_data: ProductCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add a new product to the catalog"""
    try:
        print(f"🔍 DEBUG: Add product request received")
        print(f"🔍 DEBUG: Request headers: {dict(request.headers)}")
        print(f"🔍 DEBUG: Current user obtained: {current_user.email}")
        
        logger.info(f"User {current_user.email} adding product: {product_data.name}")
        
        # Validate category exists
        category = db.query(Category).filter(Category.id == product_data.category_id).first()
        if not category:
            raise HTTPException(status_code=400, detail="Invalid category ID")
        
        # Validate brand exists
        brand = db.query(Brand).filter(Brand.id == product_data.brand_id).first()
        if not brand:
            raise HTTPException(status_code=400, detail="Invalid brand ID")
        
        # Check if product with same name already exists for this brand
        existing_product = db.query(Product).filter(
            Product.name == product_data.name,
            Product.brand_id == product_data.brand_id
        ).first()
        
        if existing_product:
            raise HTTPException(
                status_code=400, 
                detail=f"Product '{product_data.name}' already exists for brand '{brand.name}'"
            )
        
        # Create new product
        new_product = Product(
            name=product_data.name,
            category_id=product_data.category_id,
            brand_id=product_data.brand_id,
            description=product_data.description,
            specifications=product_data.specifications or {},
            colors=product_data.colors,
            sizes=product_data.sizes,
            base_price=product_data.base_price,
            currency=product_data.currency or 'INR',
            model=product_data.model,
            sku=product_data.sku,
            launch_date=product_data.launch_date,
            key_strengths=product_data.key_strengths or [],
            areas_of_concern=product_data.areas_of_concern or [],
            status='active',
            created_at=datetime.now()
        )
        
        db.add(new_product)
        db.commit()
        db.refresh(new_product)
        
        logger.info(f"✅ Product added successfully: ID {new_product.id}")
        
        return ProductResponse(
            id=new_product.id,
            name=new_product.name,
            category=category.name,
            brand=brand.name,
            description=new_product.description,
            specifications=new_product.specifications,
            colors=new_product.colors,
            sizes=new_product.sizes,
            base_price=float(new_product.base_price) if new_product.base_price else None,
            currency=new_product.currency,
            model=new_product.model,
            sku=new_product.sku,
            launch_date=new_product.launch_date,
            key_strengths=new_product.key_strengths,
            areas_of_concern=new_product.areas_of_concern,
            status=new_product.status,
            created_at=new_product.created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding product: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to add product")

@router.get("/", response_model=List[ProductResponse])
async def get_products(
    category_id: Optional[int] = None,
    brand_id: Optional[int] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Get products with optional filtering"""
    try:
        query = db.query(Product).join(Category).join(Brand).filter(Product.status == 'active')
        
        if category_id:
            query = query.filter(Product.category_id == category_id)
        
        if brand_id:
            query = query.filter(Product.brand_id == brand_id)
            
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                Product.name.ilike(search_term) |
                Product.description.ilike(search_term) |
                Product.model.ilike(search_term)
            )
        
        products = query.offset(skip).limit(limit).all()
        
        return [
            ProductResponse(
                id=product.id,
                name=product.name,
                category=product.category.name,
                brand=product.brand.name,
                description=product.description,
                specifications=product.specifications,
                colors=product.colors,
                sizes=product.sizes,
                base_price=float(product.base_price) if product.base_price else None,
                currency=product.currency,
                model=product.model,
                sku=product.sku,
                launch_date=product.launch_date,
                key_strengths=product.key_strengths,
                areas_of_concern=product.areas_of_concern,
                status=product.status,
                created_at=product.created_at
            ) for product in products
        ]
        
    except Exception as e:
        logger.error(f"Error fetching products: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch products")

@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    product_data: ProductUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update an existing product"""
    try:
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        # Update only provided fields
        update_data = product_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(product, field, value)
        
        db.commit()
        db.refresh(product)
        
        logger.info(f"✅ Product updated successfully: ID {product.id}")
        
        return ProductResponse(
            id=product.id,
            name=product.name,
            category=product.category.name,
            brand=product.brand.name,
            description=product.description,
            specifications=product.specifications,
            colors=product.colors,
            sizes=product.sizes,
            base_price=float(product.base_price) if product.base_price else None,
            currency=product.currency,
            model=product.model,
            sku=product.sku,
            launch_date=product.launch_date,
            key_strengths=product.key_strengths,
            areas_of_concern=product.areas_of_concern,
            status=product.status,
            created_at=product.created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating product: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to update product")

@router.delete("/{product_id}")
async def delete_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Soft delete a product (mark as inactive)"""
    try:
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        product.status = 'inactive'
        db.commit()
        
        logger.info(f"✅ Product deactivated successfully: ID {product.id}")
        return {"message": "Product deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting product: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to delete product")

@router.post("/bulk-import", response_model=Dict[str, Any])
async def bulk_import_products(
    import_request: BulkProductImportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Bulk import multiple products"""
    try:
        success_count = 0
        failed_products = []
        
        for product_data in import_request.products:
            try:
                # Validate category and brand
                category = db.query(Category).filter(Category.id == product_data.category_id).first()
                brand = db.query(Brand).filter(Brand.id == product_data.brand_id).first()
                
                if not category or not brand:
                    failed_products.append({
                        "name": product_data.name,
                        "error": "Invalid category or brand ID"
                    })
                    continue
                
                # Check for duplicates
                existing = db.query(Product).filter(
                    Product.name == product_data.name,
                    Product.brand_id == product_data.brand_id
                ).first()
                
                if existing:
                    failed_products.append({
                        "name": product_data.name,
                        "error": f"Product already exists for brand '{brand.name}'"
                    })
                    continue
                
                # Create product
                new_product = Product(
                    name=product_data.name,
                    category_id=product_data.category_id,
                    brand_id=product_data.brand_id,
                    description=product_data.description,
                    specifications=product_data.specifications or {},
                    colors=product_data.colors,
                    sizes=product_data.sizes,
                    base_price=product_data.base_price,
                    currency=product_data.currency or 'INR',
                    model=product_data.model,
                    sku=product_data.sku,
                    launch_date=product_data.launch_date,
                    key_strengths=product_data.key_strengths or [],
                    areas_of_concern=product_data.areas_of_concern or [],
                    status='active',
                    created_at=datetime.now()
                )
                
                db.add(new_product)
                success_count += 1
                
            except Exception as e:
                failed_products.append({
                    "name": product_data.name,
                    "error": str(e)
                })
        
        db.commit()
        
        return {
            "success_count": success_count,
            "failed_count": len(failed_products),
            "failed_products": failed_products,
            "message": f"Successfully imported {success_count} products"
        }
        
    except Exception as e:
        logger.error(f"Error in bulk import: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to process bulk import")

@router.post("/validate")
async def validate_product(
    product_data: ProductCreateRequest,
    db: Session = Depends(get_db)
) -> ProductValidationResponse:
    """Validate product data before adding"""
    errors = []
    warnings = []
    suggestions = []
    
    try:
        # Check category exists
        category = db.query(Category).filter(Category.id == product_data.category_id).first()
        if not category:
            errors.append("Invalid category ID")
        
        # Check brand exists
        brand = db.query(Brand).filter(Brand.id == product_data.brand_id).first()
        if not brand:
            errors.append("Invalid brand ID")
        
        # Check for duplicate product name + brand
        if category and brand:
            existing = db.query(Product).filter(
                Product.name == product_data.name,
                Product.brand_id == product_data.brand_id
            ).first()
            
            if existing:
                errors.append(f"Product '{product_data.name}' already exists for brand '{brand.name}'")
        
        # Validate specifications format
        if product_data.specifications and not isinstance(product_data.specifications, dict):
            errors.append("Specifications must be a valid JSON object")
        
        # Check price reasonableness
        if product_data.base_price:
            if product_data.base_price < 1:
                warnings.append("Price seems unusually low")
            elif product_data.base_price > 1000000:
                warnings.append("Price seems unusually high")
        
        # Suggestions for improvement
        if not product_data.description:
            suggestions.append("Consider adding a product description for better searchability")
        
        if not product_data.specifications:
            suggestions.append("Adding detailed specifications will help customers make better decisions")
        
        if not product_data.key_strengths:
            suggestions.append("Highlighting key strengths can improve product appeal")
        
        return ProductValidationResponse(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            suggestions=suggestions
        )
        
    except Exception as e:
        logger.error(f"Error validating product: {e}")
        return ProductValidationResponse(
            is_valid=False,
            errors=[f"Validation error: {str(e)}"]
        )

@router.get("/stats", response_model=ProductStatsResponse)
async def get_product_stats(db: Session = Depends(get_db)):
    """Get product catalog statistics"""
    try:
        thirty_days_ago = datetime.now() - timedelta(days=30)
        
        total_products = db.query(func.count(Product.id)).scalar()
        active_products = db.query(func.count(Product.id)).filter(Product.status == 'active').scalar()
        inactive_products = total_products - active_products
        categories_count = db.query(func.count(Category.id)).scalar()
        brands_count = db.query(func.count(Brand.id)).scalar()
        recent_additions = db.query(func.count(Product.id)).filter(
            Product.created_at >= thirty_days_ago
        ).scalar()
        
        return ProductStatsResponse(
            total_products=total_products,
            active_products=active_products,
            inactive_products=inactive_products,
            categories_count=categories_count,
            brands_count=brands_count,
            recent_additions=recent_additions
        )
        
    except Exception as e:
        logger.error(f"Error getting product stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get statistics")

@router.get("/{product_id}", response_model=ProductResponse)
async def get_product_by_id(
    product_id: int,
    db: Session = Depends(get_db)
):
    """Get a specific product by ID"""
    try:
        product = db.query(Product).join(Category).join(Brand).filter(Product.id == product_id).first()
        
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        return ProductResponse(
            id=product.id,
            name=product.name,
            category=product.category.name,
            brand=product.brand.name,
            description=product.description,
            specifications=product.specifications,
            colors=product.colors,
            sizes=product.sizes,
            base_price=float(product.base_price) if product.base_price else None,
            currency=product.currency,
            model=product.model,
            sku=product.sku,
            launch_date=product.launch_date,
            key_strengths=product.key_strengths,
            areas_of_concern=product.areas_of_concern,
            status=product.status,
            created_at=product.created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching product: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch product")
