import json
import re
import logging
from typing import Dict, List, Any, Optional
from decimal import Decimal
import asyncio
import concurrent.futures
from datetime import datetime
from sqlalchemy.orm import Session
from app.agents.ai_service import ai_service
from app.db.models import ProductAnalysis, ProductReview, ProductInsight, ConversationSession, ConversationMessage
from app.schemas.product import FollowUpResponse, ConversationEvidence

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def convert_decimal_to_float(obj):
    """Convert Decimal objects to float for JSON serialization"""
    if isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, dict):
        return {key: convert_decimal_to_float(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_decimal_to_float(item) for item in obj]
    return obj

# Internal utility functions for consistent formatting
def format_price_consistently(price_info: Dict[str, Any]) -> str:
    """Format price consistently across all displays"""
    if not price_info or price_info.get("price") is None:
        return "Price not available"
    price = price_info.get("price", price_info.get("amount", 0))
    currency = price_info.get("currency", "$")
    # Format with proper currency symbol and two decimal places
    if currency.lower() == "usd" or currency == "$":
        return f"${price:,.2f}"
    elif currency.lower() == "eur" or currency == "€":
        return f"€{price:,.2f}"
    elif currency.lower() == "gbp" or currency == "£":
        return f"£{price:,.2f}"
    elif currency.lower() == "inr" or currency == "₹":
        return f"₹{price:,.2f}"
    else:
        return f"{price:,.2f} {currency}"

class ConversationalAgent:
    def __init__(self):
        self.conversation_context = {}
        logger.info("🗣️ Enhanced Dynamic Conversational Agent initialized")
    
    async def handle_follow_up_question(self, session_id: str, question: str, db: Session) -> FollowUpResponse:
        """Handle follow-up questions about the analysis - fully dynamic approach"""
        
        logger.info(f"🗣️ CONVERSATIONAL AGENT: Processing dynamic follow-up question")
        logger.info(f"📝 Session ID: {session_id}")
        logger.info(f"❓ Question: {question}")
        logger.info(f"🕐 Started at: {datetime.now()}")
        
        # ✅ ASYNC-SAFE DATABASE OPERATION
        def _get_analysis_data():
            return self._retrieve_analysis_data_from_db(session_id, db)
        
        analysis_data = await asyncio.get_event_loop().run_in_executor(None, _get_analysis_data)
        
        if not analysis_data:
            logger.warning(f"⚠️ No analysis data found for session {session_id}")
            return FollowUpResponse(
                answer="I'm sorry, I couldn't find the analysis data for this session. Please start a new product analysis.",
                evidence=[],
                confidence=0.0
            )
        
        logger.info(f"✅ Analysis data retrieved successfully")
        
        response = await self._generate_enhanced_contextual_response(question, analysis_data)
        
        logger.info(f"✅ Response generated with confidence: {response.confidence:.2f}")
        
        # ✅ ASYNC-SAFE DATABASE OPERATION
        def _store_conv():
            self._store_conversation(session_id, question, response, db)
            
        await asyncio.get_event_loop().run_in_executor(None, _store_conv)
        
        logger.info(f"🎉 CONVERSATIONAL AGENT COMPLETED")
        logger.info(f"📝 Response length: {len(response.answer)} characters")
        logger.info(f"📋 Evidence items: {len(response.evidence)}")
        logger.info(f"🕐 Completed at: {datetime.now()}")
        
        return response
    
    def _retrieve_analysis_data_from_db(self, session_id: str, db: Session) -> Optional[Dict[str, Any]]:
        """Retrieve and format analysis data from database for AI context"""
        try:
            analysis = db.query(ProductAnalysis).filter(
                ProductAnalysis.session_id == session_id
            ).first()
            
            if not analysis:
                return None
            
            vendors = analysis.vendors
            insights = analysis.insights
            reviews = analysis.reviews
            
            analysis_data = {
                "product_name": analysis.product_name,
                "product_description": analysis.product_description,
                "specifications": analysis.specifications or {},
                "overall_sentiment": analysis.overall_sentiment,
                "analysis_summary": analysis.analysis_summary,
                "region": getattr(analysis, 'region', 'Unknown'),
                "vendors": [
                    {
                        "name": vendor.name,
                        "score": float(vendor.score) if vendor.score else 0.0,
                        "justification": vendor.justification,
                        "price": float(vendor.price) if vendor.price else 0.0,
                        "price_display": format_price_consistently({
                            "price": float(vendor.price) if vendor.price else 0.0, 
                            "currency": vendor.currency
                        }),
                        "currency": vendor.currency,
                        "availability": vendor.availability,
                        "shipping_info": vendor.shipping_info,
                        "policies": vendor.policies,
                        "source": vendor.source_name,
                        "rank": i + 1
                    }
                    for i, vendor in enumerate(vendors)
                ],
                "insights": [
                    {
                        "type": insight.type,
                        "theme": insight.theme,
                        "content": insight.content,
                        "evidence": insight.evidence,
                        "source": insight.source,
                        "confidence": float(insight.confidence) if insight.confidence else 0.0
                    }
                    for insight in insights
                ],
                "reviews": [
                    {
                        "content": review.content,
                        "rating": float(review.rating) if review.rating else 0.0,
                        "sentiment_score": float(review.sentiment_score) if review.sentiment_score else 0.0,
                        "source": review.source_name,
                        "reviewer": review.reviewer_name,
                        "date": review.review_date.isoformat() if review.review_date else None
                    }
                    for review in reviews[:20]
                ],
                "metadata": {
                    "total_vendors": len(vendors),
                    "total_reviews": len(reviews),
                    "total_insights": len(insights),
                    "analysis_date": analysis.created_at.isoformat() if analysis.created_at else None
                }
            }
            return analysis_data
        
        except Exception as e:
            logger.error(f"Error retrieving analysis data from DB: {e}")
            return None
    
    async def _generate_enhanced_contextual_response(self, question: str, analysis_data: Dict[str, Any]) -> FollowUpResponse:
        """✅ NEW: Unified method to generate response using comprehensive context"""
        
        # Prepare a detailed JSON context for the AI - ensure all Decimal fields are converted
        context_for_ai = {
            "product_name": analysis_data.get("product_name"),
            "question": question,
            "overall_sentiment": analysis_data.get("overall_sentiment"),
            "vendors_data": convert_decimal_to_float(analysis_data.get("vendors")),
            "insights_data": convert_decimal_to_float(analysis_data.get("insights")),
            "reviews_data": convert_decimal_to_float(analysis_data.get("reviews"))
        }
        
        # Test JSON serialization before sending to AI
        try:
            json.dumps(context_for_ai)
            logger.info("✅ Context data successfully serialized for AI")
        except Exception as e:
            logger.error(f"❌ JSON serialization error: {e}")
            return FollowUpResponse(
                answer="I apologize, but I encountered a data formatting error. Please try rephrasing or contact support.",
                evidence=[],
                confidence=0.1
            )
        
        prompt = f"""
        You are a helpful and knowledgeable AI product analysis assistant. Your goal is to answer user questions based ONLY on the provided JSON data from a recent product analysis.

        User's question: "{question}"

        Available product analysis data:
        {json.dumps(context_for_ai, indent=2)}

        CRITICAL INSTRUCTIONS:
        1. Use ONLY the data provided in the JSON to formulate your answer.
        2. Do NOT invent information. If the data is insufficient, state that transparently.
        3. Maintain a natural, conversational, and helpful tone.
        4. When referencing data, format it clearly (e.g., **Vendor Name**: price, rating).
        5. Provide a short, concise answer unless a detailed comparison is requested.
        6. Always include a confidence score (0.0 to 1.0) based on data availability and consistency. Higher confidence for questions answered with direct facts (e.g., price), lower for subjective questions or when data is limited.
        7. Extract relevant sentences or phrases from the insights and reviews to use as 'evidence' to support your answer.

        Return your response in the following JSON format:
        {{
            "answer": "Your detailed answer goes here.",
            "evidence": [
                {{
                    "content": "A relevant quote or fact from the data.",
                    "source": "Source of the evidence (e.g., Vendor Analysis, Customer Review)."
                }}
            ],
            "confidence": 0.85
        }}

        Return ONLY the valid JSON object.
        """
        
        try:
            response = await ai_service.generate_response(prompt, "gemini-1.5-flash")
            result = json.loads(response)
            
            # ✅ ENHANCED: Post-process the AI's response to ensure consistency
            answer = result.get("answer", "I could not generate a proper response.")
            evidence = [
                ConversationEvidence(content=e.get("content"), source=e.get("source"))
                for e in result.get("evidence", [])
            ]
            confidence = float(result.get("confidence", 0.5))
            
            # Final sanity check on the AI's confidence score
            if not isinstance(confidence, (int, float)) or not (0.0 <= confidence <= 1.0):
                confidence = 0.5
            
            return FollowUpResponse(answer=answer, evidence=evidence, confidence=confidence)
            
        except Exception as e:
            logger.error(f"❌ Error in unified AI response generation: {e}")
            return FollowUpResponse(
                answer="I apologize, but I am unable to answer your question at this time. The AI service encountered an error.",
                evidence=[],
                confidence=0.1
            )
            
    def _store_conversation(self, session_id: str, question: str, response: FollowUpResponse, db: Session):
        """Store conversation in database with enhanced error handling"""
        
        try:
            # Find or create conversation session
            conversation = db.query(ConversationSession).filter(
                ConversationSession.session_id == session_id
            ).first()
            
            if not conversation:
                analysis = db.query(ProductAnalysis).filter(
                    ProductAnalysis.session_id == session_id
                ).first()
                if analysis:
                    conversation = ConversationSession(
                        session_id=session_id,
                        analysis_id=analysis.id
                    )
                    db.add(conversation)
            
            # Store user question
            user_message = ConversationMessage(
                session_id=session_id,
                role="user",
                content=question
            )
            db.add(user_message)
            
            # Store assistant response
            assistant_message = ConversationMessage(
                session_id=session_id,
                role="assistant",
                content=response.answer,
                evidence=[{"content": e.content, "source": e.source} for e in response.evidence],
                confidence=response.confidence
            )
            db.add(assistant_message)
            
            db.commit()
            logger.info(f"💾 Conversation stored successfully for session {session_id}")
            
        except Exception as e:
            logger.error(f"❌ Error storing conversation: {e}")
            db.rollback()


# Global enhanced conversational agent instance
conversational_agent = ConversationalAgent()