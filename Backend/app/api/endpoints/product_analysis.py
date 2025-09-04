from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional

from app.db.database import get_db
from app.schemas.product import (
    ProductRequest, ProductAnalysisResponse, AnalysisStatus
)
from app.agents.orchestrator import orchestration_agent

router = APIRouter()

@router.post("/start", response_model=dict)
async def start_product_analysis(
    request: ProductRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Start a new product analysis"""
    try:
        session_id = await orchestration_agent.analyze_product(request, db)
        
        # Check if the session ID indicates invalid product
        if session_id.startswith("INVALID_PRODUCT_"):
            return {
                "session_id": session_id.replace("INVALID_PRODUCT_", ""),
                "status": "invalid_product",
                "error": f"'{request.product_name}' is not a valid product name.",
                "message": f"Please enter a specific product (e.g., 'iPhone 16 Pro Max', 'Samsung Galaxy S24', 'Nike Air Max shoes').",
                "suggestion": "Try entering: Brand + Product Type + Model (e.g., 'Apple iPhone 16', 'Samsung washing machine', 'Nike running shoes')"
            }
        
        return {
            "session_id": session_id,
            "status": "processing",
            "message": f"Analysis started for {request.product_name}"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start analysis: {str(e)}")

@router.get("/status/{session_id}", response_model=AnalysisStatus)
async def get_analysis_status(
    session_id: str,
    db: Session = Depends(get_db)
):
    """Get the current status of an analysis"""
    try:
        status = await orchestration_agent.get_analysis_status(session_id, db)
        
        if not status:
            # Check if this might be an invalid product session that wasn't stored
            # Return appropriate error message for UI
            return AnalysisStatus(
                session_id=session_id,
                status="not_found",
                message="Analysis session not found. This may indicate an invalid product query.",
                progress=0
            )
        
        return status
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")

@router.get("/results/{session_id}", response_model=ProductAnalysisResponse)
async def get_analysis_results(
    session_id: str,
    db: Session = Depends(get_db)
):
    """Get the completed analysis results"""
    try:
        results = await orchestration_agent.get_analysis_results(session_id, db)
        
        if not results:
            raise HTTPException(status_code=404, detail="Analysis not found or not completed")
        
        return results
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get results: {str(e)}")

@router.get("/", response_model=dict)
async def list_analyses(
    limit: int = 10,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """List recent analyses (for debugging/admin purposes)"""
    try:
        from app.db.models import ProductAnalysis
        
        analyses = db.query(ProductAnalysis).offset(offset).limit(limit).all()
        
        return {
            "analyses": [
                {
                    "session_id": analysis.session_id,
                    "product_name": analysis.product_name,
                    "status": analysis.status,
                    "created_at": analysis.created_at.isoformat(),
                    "sources_analyzed": analysis.sources_analyzed,
                    "reviews_analyzed": analysis.reviews_analyzed
                }
                for analysis in analyses
            ],
            "total": len(analyses)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list analyses: {str(e)}")
