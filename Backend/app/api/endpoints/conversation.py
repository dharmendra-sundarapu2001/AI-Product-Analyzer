from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
import logging

from app.db.database import get_db
from app.schemas.product import FollowUpQuestion, FollowUpResponse
from app.agents.orchestrator import orchestration_agent
from app.agents.rag_service import rag_service

logger = logging.getLogger(__name__)
router = APIRouter()

class RAGChatRequest(BaseModel):
    question: str
    session_id: Optional[str] = None

class RAGChatResponse(BaseModel):
    answer: str
    confidence: float
    sources: list
    context_used: int
    session_id: Optional[str] = None

@router.post("/ask", response_model=FollowUpResponse)
async def ask_follow_up_question(
    request: FollowUpQuestion,
    db: Session = Depends(get_db)
):
    """Ask a follow-up question about the analysis"""
    try:
        response = await orchestration_agent.handle_follow_up(request, db)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process question: {str(e)}")

@router.post("/rag-chat", response_model=RAGChatResponse)
async def rag_chat(
    request: RAGChatRequest,
    db: Session = Depends(get_db)
):
    """AI-powered chat using RAG embeddings with real-time vendor data"""
    try:
        # Enhanced: Get current vendor data for the session if asking about vendors/pricing
        question_lower = request.question.lower()
        vendor_context = None
        
        if any(keyword in question_lower for keyword in ["vendor", "price", "cost", "expensive", "cheap", "best", "comparison"]):
            # Get current vendor data from database for this session
            if request.session_id:
                vendor_context = await _get_current_vendor_context(request.session_id, db)
        
        # Use RAG service to generate intelligent response with vendor context
        response = await rag_service.generate_rag_response(
            user_question=request.question,
            session_id=request.session_id,
            additional_context=vendor_context
        )
        
        return RAGChatResponse(
            answer=response["answer"],
            confidence=response["confidence"],
            sources=response["sources"],
            context_used=response["context_used"],
            session_id=request.session_id
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"RAG chat failed: {str(e)}")

async def _get_current_vendor_context(session_id: str, db: Session) -> Optional[str]:
    """Get current vendor pricing context for the session"""
    try:
        from app.db.models import ProductAnalysis, Vendor
        
        # Get the analysis for this session
        analysis = db.query(ProductAnalysis).filter(
            ProductAnalysis.session_id == session_id
        ).first()
        
        if not analysis or not analysis.product_id:
            return None
        
        # Get vendors for this product
        vendors = db.query(Vendor).filter(
            Vendor.product_id == analysis.product_id
        ).order_by(Vendor.price.asc()).limit(10).all()  # Get top 10 by price
        
        if not vendors:
            return None
        
        # Build detailed vendor context with explicit ranking
        vendor_lines = [f"VENDOR ANALYSIS for {analysis.product_name}:"]
        vendor_lines.append(f"Total vendors found: {len(vendors)}")
        vendor_lines.append("")
        
        for i, vendor in enumerate(vendors, 1):
            rank_text = "🥇 CHEAPEST" if i == 1 else f"#{i}"
            vendor_lines.append(
                f"{rank_text}: {vendor.name} - Price: ₹{vendor.price:,.2f} INR"
            )
            vendor_lines.append(f"   Type: {vendor.vendor_type}")
            vendor_lines.append(f"   Delivery: {vendor.delivery_time}")
            vendor_lines.append(f"   Availability: {vendor.availability}")
            vendor_lines.append(f"   Vendor Score: {vendor.score}/100")
            vendor_lines.append("")
        
        # Add explicit pricing analysis
        if len(vendors) >= 1:
            cheapest_vendor = vendors[0]
            vendor_lines.append("PRICING SUMMARY:")
            vendor_lines.append(f"✅ BEST PRICE: {cheapest_vendor.name} at ₹{cheapest_vendor.price:,.2f} INR")
            
            if len(vendors) > 1:
                most_expensive_vendor = vendors[-1]
                savings = most_expensive_vendor.price - cheapest_vendor.price
                vendor_lines.append(f"💰 SAVINGS: ₹{savings:,.2f} compared to most expensive")
                vendor_lines.append(f"📈 Price range: ₹{cheapest_vendor.price:,.2f} - ₹{most_expensive_vendor.price:,.2f}")
        
            vendor_lines.append("")
            vendor_lines.append(f"RECOMMENDATION: Choose {cheapest_vendor.name} for the best price at ₹{cheapest_vendor.price:,.2f} INR")
        
        return "\n".join(vendor_lines)
        
    except Exception as e:
        logger.error(f"❌ Error getting vendor context: {e}")
        return None

@router.get("/rag-summary/{session_id}")
async def get_rag_analysis_summary(
    session_id: str,
    db: Session = Depends(get_db)
):
    """Get analysis summary from RAG embeddings"""
    try:
        summary = await rag_service.get_analysis_summary(session_id)
        
        if not summary:
            raise HTTPException(status_code=404, detail="No analysis found for this session")
        
        return {
            "session_id": session_id,
            "summary": summary["content"],
            "metadata": summary["metadata"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get RAG summary: {str(e)}")

@router.get("/rag-stats")
async def get_rag_statistics(db: Session = Depends(get_db)):
    """Get RAG database statistics"""
    try:
        stats = rag_service.get_collection_stats()
        return {
            "message": "RAG database statistics",
            "statistics": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get RAG stats: {str(e)}")

@router.get("/history/{session_id}", response_model=dict)
async def get_conversation_history(
    session_id: str,
    db: Session = Depends(get_db)
):
    """Get conversation history for a session"""
    try:
        from app.db.models import ConversationMessage
        
        messages = db.query(ConversationMessage).filter(
            ConversationMessage.session_id == session_id
        ).order_by(ConversationMessage.created_at).all()
        
        return {
            "session_id": session_id,
            "messages": [
                {
                    "role": message.role,
                    "content": message.content,
                    "evidence": message.evidence,
                    "confidence": message.confidence,
                    "timestamp": message.created_at.isoformat()
                }
                for message in messages
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get conversation history: {str(e)}")
