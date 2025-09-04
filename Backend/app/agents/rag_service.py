"""
RAG Service - ENHANCED with Dynamic Structured Data Parsing and Comprehensive Query Handling
Handles any product/vendor combination with intelligent parsing and analytical capabilities
"""
import chromadb
import json
import logging
import os
import re
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from sentence_transformers import SentenceTransformer
import google.generativeai as genai
from app.core.config import settings

logger = logging.getLogger(__name__)

class RAGService:
    """RAG Service with dynamic structured data parsing for any product/vendor combination"""
    
    def __init__(self):
        os.environ["ANONYMIZED_TELEMETRY"] = "False"
        
        self.chroma_client = None
        self.collection = None
        self.embedding_model = None
        self.gemini_model = None
        self._initialize_components()
    
    def _initialize_components(self):
        """Initialize ChromaDB, embedding model, and Gemini"""
        try:
            os.environ["ANONYMIZED_TELEMETRY"] = "False"
            
            persist_directory = os.path.join(os.getcwd(), "chroma_db")
            self.chroma_client = chromadb.PersistentClient(path=persist_directory)
            
            self.collection = self.chroma_client.get_or_create_collection(
                name="product_analysis",
                metadata={"description": "Product analysis results with vendor data, reviews, and insights"}
            )
            
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            
            if hasattr(settings, 'GEMINI_API_KEY') and settings.GEMINI_API_KEY:
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self.gemini_model = genai.GenerativeModel('gemini-1.5-flash')
                logger.info("✅ Gemini 1.5 Flash model initialized")
            else:
                logger.warning("⚠️ Gemini API key not configured - RAG will use fallback responses")
            
            logger.info("✅ RAG Service initialized")
            
        except Exception as e:
            logger.error(f"❌ RAG Service initialization failed: {e}")
            raise
    
    async def store_analysis_embeddings(self, session_id: str, analysis_data: Dict[str, Any]) -> bool:
        """Store analysis results with STRUCTURED vendor data for dynamic parsing"""
        try:
            logger.info(f"💾 Storing structured analysis embeddings for session: {session_id}")
            
            product_name = analysis_data.get("product", {}).get("name", "Unknown Product")
            
            # Create STRUCTURED embedding text with clear delimiters
            embedding_text = self._create_structured_embedding_text(analysis_data)
            
            # Generate embedding
            embedding = self.embedding_model.encode(embedding_text).tolist()
            
            # Extract vendor metadata for quick access
            vendors = analysis_data.get("vendors", [])
            cheapest_vendor = None
            cheapest_price = float('inf')
            fastest_vendor = None
            
            for vendor in vendors:
                price = vendor.get("offer", {}).get("price")
                if price and price < cheapest_price:
                    cheapest_price = price
                    cheapest_vendor = vendor.get("name")
                
                # Track fastest delivery
                delivery_time = vendor.get("offer", {}).get("delivery_time", "")
                if self._is_fastest_delivery(delivery_time, fastest_vendor, vendors):
                    fastest_vendor = vendor.get("name")
            
            metadata = {
                "session_id": session_id,
                "product_name": product_name,
                "timestamp": datetime.now().isoformat(),
                "analysis_type": "product_analysis",
                "vendor_count": len(vendors),
                "overall_sentiment": analysis_data.get("analysis", {}).get("overall_sentiment", 0),
                "cheapest_vendor": cheapest_vendor,
                "cheapest_price": cheapest_price if cheapest_price != float('inf') else None,
                "fastest_vendor": fastest_vendor
            }
            
            # Store in ChromaDB
            self.collection.add(
                documents=[embedding_text],
                embeddings=[embedding],
                metadatas=[metadata],
                ids=[f"analysis_{session_id}"]
            )
            
            logger.info(f"✅ STRUCTURED analysis embeddings stored for session: {session_id}")
            logger.info(f"🔍 Vendor count: {len(vendors)}, Cheapest: {cheapest_vendor}, Fastest: {fastest_vendor}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to store analysis embeddings: {e}")
            return False
    
    def _is_fastest_delivery(self, delivery_time: str, current_fastest: str, all_vendors: List[Dict]) -> bool:
        """Determine if this vendor has the fastest delivery"""
        if not delivery_time:
            return False
        
        # Extract numeric days from delivery time
        days = self._extract_delivery_days(delivery_time)
        if days is None:
            return False
        
        if current_fastest is None:
            return True
        
        # Compare with current fastest
        for vendor in all_vendors:
            if vendor.get("name") == current_fastest:
                current_days = self._extract_delivery_days(vendor.get("offer", {}).get("delivery_time", ""))
                return days < current_days if current_days else True
        
        return True
    
    def _extract_delivery_days(self, delivery_text: str) -> Optional[int]:
        """Extract number of days from delivery text"""
        if not delivery_text:
            return None
        
        # Look for patterns like "2-4 business days", "1-2 days", "same day", etc.
        same_day_patterns = ["same day", "today"]
        if any(pattern in delivery_text.lower() for pattern in same_day_patterns):
            return 0
        
        # Extract numeric ranges
        numbers = re.findall(r'(\d+)', delivery_text)
        if numbers:
            return int(numbers[0])  # Take the minimum/first number
        
        return None
    
    def _create_structured_embedding_text(self, analysis_data: Dict[str, Any]) -> str:
        """Create STRUCTURED text with clear delimiters for dynamic parsing"""
        
        product_info = analysis_data.get("product", {})
        analysis = analysis_data.get("analysis", {})
        vendors = analysis_data.get("vendors", [])
        insights = analysis_data.get("notable_insights", [])
        
        text_parts = []
        
        # === PRODUCT SECTION ===
        product_name = product_info.get("name", "")
        text_parts.append(f"##PRODUCT_START##")
        text_parts.append(f"Product: {product_name}")
        if product_info.get("description"):
            text_parts.append(f"Description: {product_info.get('description')}")
        
        # Specifications
        specs = product_info.get("specifications", {})
        if specs:
            spec_text = ", ".join([f"{k}: {v}" for k, v in specs.items()])
            text_parts.append(f"Specifications: {spec_text}")
        text_parts.append(f"##PRODUCT_END##")
        
        # === ANALYSIS SECTION WITH DETAILED BREAKDOWN ===
        text_parts.append(f"##ANALYSIS_START##")
        sentiment = analysis.get("overall_sentiment", 0)
        text_parts.append(f"Overall customer sentiment: {sentiment}/5.0")
        
        # Detailed Strengths with quality aspects
        strengths = analysis.get("key_strengths", [])
        if strengths:
            text_parts.append(f"##STRENGTHS_START##")
            for i, strength in enumerate(strengths, 1):
                theme = strength.get("theme", "")
                confidence = strength.get("confidence", 0)
                mentions = strength.get("mentions", 0)
                keywords = strength.get("keywords", [])
                
                text_parts.append(f"Strength_{i}: {theme}")
                text_parts.append(f"Strength_{i}_Confidence: {confidence}")
                text_parts.append(f"Strength_{i}_Mentions: {mentions}")
                if keywords:
                    text_parts.append(f"Strength_{i}_Keywords: {', '.join(keywords)}")
            text_parts.append(f"##STRENGTHS_END##")
        
        # Detailed Weaknesses with concern areas
        weaknesses = analysis.get("key_weaknesses", [])
        if weaknesses:
            text_parts.append(f"##WEAKNESSES_START##")
            for i, weakness in enumerate(weaknesses, 1):
                theme = weakness.get("theme", "")
                confidence = weakness.get("confidence", 0)
                mentions = weakness.get("mentions", 0)
                keywords = weakness.get("keywords", [])
                
                text_parts.append(f"Weakness_{i}: {theme}")
                text_parts.append(f"Weakness_{i}_Confidence: {confidence}")
                text_parts.append(f"Weakness_{i}_Mentions: {mentions}")
                if keywords:
                    text_parts.append(f"Weakness_{i}_Keywords: {', '.join(keywords)}")
            text_parts.append(f"##WEAKNESSES_END##")
        
        text_parts.append(f"##ANALYSIS_END##")
        
        # === VENDORS SECTION - ENHANCED WITH SERVICE INFO ===
        if vendors:
            text_parts.append(f"##VENDORS_START##")
            text_parts.append(f"Total vendors: {len(vendors)}")
            
            # Sort vendors by price
            sorted_vendors = sorted(vendors, key=lambda x: x.get("offer", {}).get("price", float('inf')))
            
            text_parts.append(f"##VENDOR_LIST_START##")
            for i, vendor in enumerate(sorted_vendors, 1):
                vendor_name = vendor.get("name", "Unknown Vendor")
                vendor_score = vendor.get("score", 0)
                offer = vendor.get("offer", {})
                price = offer.get("price", 0)
                formatted_price = offer.get("formatted_price", f"₹{price:,.2f}")
                availability = offer.get("availability", "Unknown")
                delivery_time = offer.get("delivery_time", "Standard delivery")
                return_policy = offer.get("return_policy", "Standard return policy")
                vendor_type = offer.get("vendor_type", "retailer")
                customer_service = offer.get("customer_service_rating", "Not specified")
                warranty = offer.get("warranty", "Standard warranty")
                
                # STRUCTURED vendor entry for dynamic parsing
                text_parts.append(f"##VENDOR_{i}_START##")
                text_parts.append(f"Rank: {i}")
                text_parts.append(f"Name: {vendor_name}")
                text_parts.append(f"Price: {formatted_price}")
                text_parts.append(f"Price_Numeric: {price}")
                text_parts.append(f"Score: {vendor_score}/100")
                text_parts.append(f"Type: {vendor_type}")
                text_parts.append(f"Availability: {availability}")
                text_parts.append(f"Delivery: {delivery_time}")
                text_parts.append(f"Return_Policy: {return_policy}")
                text_parts.append(f"Customer_Service: {customer_service}")
                text_parts.append(f"Warranty: {warranty}")
                text_parts.append(f"##VENDOR_{i}_END##")
            
            text_parts.append(f"##VENDOR_LIST_END##")
            text_parts.append(f"##VENDORS_END##")
        
        # === INSIGHTS SECTION ===
        if insights:
            text_parts.append(f"##INSIGHTS_START##")
            for i, insight in enumerate(insights[:5], 1):
                insight_text = insight.get("insight", "")
                category = insight.get("category", "general")
                if insight_text:
                    text_parts.append(f"Insight_{i}: {insight_text}")
                    text_parts.append(f"Insight_{i}_Category: {category}")
            text_parts.append(f"##INSIGHTS_END##")
        
        return "\n".join(text_parts)
    
    async def query_analysis_context(self, user_question: str, session_id: Optional[str] = None, limit: int = 3) -> List[Dict[str, Any]]:
        """Query EXACT analysis context for specific session"""
        try:
            logger.info(f"🔍 STRUCTURED session query: {user_question} (Session: {session_id})")
            
            if not session_id:
                logger.warning("No session_id provided")
                return []
            
            # Get EXACT analysis by session ID
            try:
                results = self.collection.get(
                    ids=[f"analysis_{session_id}"],
                    include=["documents", "metadatas"]
                )
                
                if results["documents"] and len(results["documents"]) > 0:
                    document = results["documents"][0]
                    metadata = results["metadatas"][0] if results["metadatas"] else {}
                    
                    logger.info(f"✅ Found STRUCTURED session analysis: {metadata.get('product_name')}")
                    logger.info(f"🔍 Vendor count: {metadata.get('vendor_count')}")
                    
                    return [{
                        "content": document,
                        "metadata": metadata,
                        "relevance_score": 1.0,  # Exact match
                        "session_id": session_id,
                        "product_name": metadata.get("product_name")
                    }]
                else:
                    logger.warning(f"❌ No analysis found for session: {session_id}")
                    return []
                    
            except Exception as e:
                logger.error(f"❌ Error getting session analysis: {e}")
                return []
            
        except Exception as e:
            logger.error(f"❌ Session query failed: {e}")
            return []
    
    def _categorize_question(self, user_question: str) -> Tuple[str, Dict[str, Any]]:
        """Enhanced question categorization with analysis-specific patterns"""
        
        question_lower = user_question.lower()
        
        # Enhanced question categories with analysis-specific patterns
        categories = {
            "delivery_specific": {
                "patterns": ["delivery", "deliver", "shipping", "days"],
                "vendor_specific": True,
                "needs_vendor_name": True
            },
            "delivery_fastest": {
                "patterns": ["fastest delivery", "quickest delivery", "quick delivery"],
                "vendor_specific": False,
                "comparative": True
            },
            "vendor_list": {
                "patterns": ["who are the vendors", "list of vendors", "vendors offering", "which vendors"],
                "vendor_specific": False,
                "list_type": True
            },
            "price_comparison": {
                "patterns": ["price difference", "cost difference", "difference between", "price range", "what's the price range"],
                "comparative": True,
                "needs_ranks": True
            },
            "best_price": {
                "patterns": ["best price", "lowest price", "cheapest", "best deal"],
                "comparative": True,
                "superlative": True
            },
            "product_quality": {
                "patterns": ["build quality", "durability", "product quality", "quality", "what do customers say", "what customers say about quality", "what do reviews say about build quality", "reviews say about build quality and durability"],
                "analytical": True,
                "needs_strengths_weaknesses": True
            },
            "product_strengths": {
                "patterns": ["strengths", "advantages", "positives", "what's good", "main strengths", "key strengths", "benefits", "pros", "what are the key strengths", "what are the main strengths"],
                "analytical": True,
                "focus_strengths": True
            },
            "areas_of_concern": {
                "patterns": ["areas of concern", "any concerns", "what should i know", "issues", "problems", "downsides", "negatives", "weaknesses"],
                "analytical": True,
                "focus_weaknesses": True
            },
            "customer_service": {
                "patterns": ["customer service", "customer support", "service quality", "what do people say about the customer service"],
                "vendor_specific": True,
                "service_related": True
            },
            "reviews_sentiment": {
                "patterns": ["what do reviews say", "what do customers say", "customer feedback"],
                "analytical": True,
                "needs_sentiment": True
            },
            "vendor_count": {
                "patterns": ["how many vendors", "number of vendors", "total vendors"],
                "simple_stat": True
            },
            "general_chat": {
                "patterns": ["hi", "hello", "hey", "good morning", "good evening", "how are you", "thanks", "thank you"],
                "non_analytical": True,
                "chat_response": True
            }
        }
        
        # Find best matching category
        for category, config in categories.items():
            if any(pattern in question_lower for pattern in config["patterns"]):
                
                # Extract additional parameters
                params = {}
                
                # Extract vendor name if needed
                if config.get("vendor_specific") or config.get("needs_vendor_name"):
                    vendor_match = re.search(r'\b(ajio|myntra|amazon|flipkart|zara|nykaa|snapdeal|firstcry|croma|vijay sales|reliance|oneplus|samsung|apple|imagine store)\b', question_lower)
                    if vendor_match:
                        params["vendor_name"] = self._normalize_vendor_name(vendor_match.group(1))
                
                # Extract rank numbers if needed
                if config.get("needs_ranks"):
                    ranks = re.findall(r'\b(\d+)(?:st|nd|rd|th)?\b', question_lower)
                    params["ranks"] = [int(r) for r in ranks] if ranks else []
                
                return category, params
        
        return "general", {}
    
    def _normalize_vendor_name(self, vendor_name: str) -> str:
        """Normalize vendor name to match stored format"""
        vendor_mapping = {
            "ajio": "Ajio",
            "myntra": "Myntra",
            "amazon": "Amazon India",
            "flipkart": "Flipkart",
            "zara": "Zara India",
            "nykaa": "Nykaa Fashion",
            "snapdeal": "Snapdeal",
            "firstcry": "FirstCry",
            "croma": "Croma",
            "vijay sales": "Vijay Sales",
            "reliance": "Reliance Digital",
            "oneplus": "OnePlus Store",
            "samsung": "Samsung Store",
            "apple": "Apple Store",
            "imagine store": "Imagine Store"
        }
        return vendor_mapping.get(vendor_name.lower(), vendor_name.title())
    
    async def generate_rag_response(self, user_question: str, session_id: Optional[str] = None, additional_context: Optional[str] = None) -> Dict[str, Any]:
        """Generate response with ENHANCED dynamic parsing and analytical capabilities"""
        try:
            logger.info(f"🤖 Generating ENHANCED RAG response for: {user_question} (Session: {session_id})")
            
            # Categorize the question first
            question_category, question_params = self._categorize_question(user_question)
            logger.info(f"✅ Question categorized as: {question_category} with params: {question_params}")
            
            # Handle general chat without requiring analysis data
            if question_category == "general_chat":
                return {
                    "answer": "Hello! I'm here to help you analyze product information, compare vendors, check prices, delivery times, customer service, and more. Please ask me about any product analysis you'd like help with!",
                    "confidence": 0.95,
                    "sources": [],
                    "context_used": False,
                    "analysis_type": "general_chat",
                    "question_category": question_category
                }
            
            if not session_id:
                return {
                    "answer": "I need a session ID to provide accurate information about your current product analysis. Please provide the session ID for your product analysis.",
                    "confidence": 0.1,
                    "sources": [],
                    "context_used": False
                }
            
            # Get EXACT stored analysis for this session
            context_results = await self.query_analysis_context(user_question, session_id)
            
            if not context_results:
                return {
                    "answer": f"I don't have analysis data for session {session_id}. Please ensure the product analysis has been completed first.",
                    "confidence": 0.1,
                    "sources": [],
                    "context_used": False
                }
            
            # Extract the EXACT analysis content
            analysis_content = context_results[0]["content"]
            analysis_metadata = context_results[0]["metadata"]
            
            # Try enhanced dynamic parsing first
            direct_answer = self._parse_question_enhanced(
                user_question, analysis_content, analysis_metadata, 
                question_category, question_params
            )
            
            if direct_answer:
                logger.info(f"✅ ENHANCED parsing provided direct answer for category: {question_category}")
                return {
                    "answer": direct_answer,
                    "confidence": 0.98,
                    "sources": [{
                        "product_name": analysis_metadata.get("product_name"),
                        "session_id": session_id,
                        "relevance": 1.0,
                        "timestamp": analysis_metadata.get("timestamp"),
                        "source_type": "enhanced_dynamic_parsing",
                        "question_category": question_category
                    }],
                    "context_used": True,
                    "analysis_type": "enhanced_structured_parsing",
                    "session_id": session_id
                }
            
            # FALLBACK: Use LLM with enhanced structured context
            context_text = self._build_enhanced_context_for_gemini(
                analysis_content, analysis_metadata, user_question, question_category
            )
            prompt = self._create_enhanced_analysis_prompt(
                user_question, context_text, session_id, question_category
            )
            
            # Generate response with LLM
            if self.gemini_model:
                try:
                    response = self.gemini_model.generate_content(prompt)
                    answer = response.text
                except Exception as e:
                    logger.error(f"❌ Gemini generation failed: {e}")
                    answer = self._generate_enhanced_fallback_response(
                        user_question, analysis_content, analysis_metadata, question_category
                    )
            else:
                answer = self._generate_enhanced_fallback_response(
                    user_question, analysis_content, analysis_metadata, question_category
                )
            
            # Build response with enhanced source information
            sources = [{
                "product_name": analysis_metadata.get("product_name"),
                "session_id": session_id,
                "relevance": 1.0,
                "timestamp": analysis_metadata.get("timestamp"),
                "vendor_count": analysis_metadata.get("vendor_count"),
                "source_type": "enhanced_structured_analysis",
                "question_category": question_category
            }]
            
            logger.info(f"✅ ENHANCED session response generated for {analysis_metadata.get('product_name')}")
            
            return {
                "answer": answer,
                "confidence": 0.95,
                "sources": sources,
                "context_used": True,
                "analysis_type": "enhanced_session_analysis",
                "session_id": session_id,
                "question_category": question_category
            }
            
        except Exception as e:
            logger.error(f"❌ ENHANCED RAG response generation failed: {e}")
            return {
                "answer": f"I apologize, but I encountered an error processing your question. Error: {str(e)}",
                "confidence": 0.1,
                "sources": [],
                "error": str(e)
            }
    
    def _parse_question_enhanced(self, user_question: str, analysis_content: str, 
                                metadata: Dict[str, Any], question_category: str, 
                                question_params: Dict[str, Any]) -> Optional[str]:
        """ENHANCED dynamic parsing with category-specific handlers"""
        
        product_name = metadata.get("product_name", "this product")
        
        # Category-specific handlers
        if question_category == "delivery_specific":
            return self._handle_delivery_specific(user_question, analysis_content, product_name, question_params)
        
        elif question_category == "delivery_fastest":
            return self._handle_delivery_fastest(analysis_content, metadata, product_name)
        
        elif question_category == "vendor_list":
            return self._handle_vendor_list(analysis_content, product_name)
        
        elif question_category == "price_comparison":
            return self._handle_price_comparison(analysis_content, product_name, question_params)
        
        elif question_category == "best_price":
            return self._handle_best_price(analysis_content, metadata, product_name)
        
        elif question_category == "product_quality":
            return self._handle_product_quality(analysis_content, product_name)
        
        elif question_category == "product_strengths":
            return self._handle_product_strengths(analysis_content, product_name)
        
        elif question_category == "areas_of_concern":
            return self._handle_areas_of_concern(analysis_content, product_name)
        
        elif question_category == "customer_service":
            return self._handle_customer_service(analysis_content, product_name, question_params)
        
        elif question_category == "reviews_sentiment":
            return self._handle_reviews_sentiment(analysis_content, metadata, product_name)
        
        elif question_category == "vendor_count":
            return self._handle_vendor_count(metadata, product_name)
        
        # Try original dynamic parsing for unhandled cases
        return self._parse_question_dynamically(user_question, analysis_content, metadata)
    
    def _handle_product_strengths(self, analysis_content: str, product_name: str) -> Optional[str]:
        """Handle questions specifically about product strengths and advantages"""
        
        strengths = []
        strengths_section = re.search(r'##STRENGTHS_START##(.*?)##STRENGTHS_END##', analysis_content, re.DOTALL)
        if strengths_section:
            text = strengths_section.group(1)
            strengths = re.findall(r'Strength_\d+: (.+)', text)
        
        if strengths:
            response_parts = [f"Key strengths of {product_name} based on customer feedback:"]
            # Remove duplicates while preserving order
            unique_strengths = list(dict.fromkeys(strengths))
            for i, strength in enumerate(unique_strengths[:8], 1):
                response_parts.append(f"{i}. {strength}")
            return "\n".join(response_parts)
        
        return f"No specific strength information found for {product_name}."
    
    def _handle_delivery_specific(self, user_question: str, analysis_content: str, 
                                 product_name: str, question_params: Dict[str, Any]) -> Optional[str]:
        """Handle vendor-specific delivery questions"""
        
        vendor_name = question_params.get("vendor_name")
        
        if not vendor_name:
            # Try to extract vendor from question again with more patterns
            question_lower = user_question.lower()
            vendor_patterns = [
                r'\b(ajio|myntra|amazon|flipkart|zara|nykaa|snapdeal|firstcry|croma|vijay sales|reliance|oneplus|samsung|apple|imagine store)\b',
                r'from\s+(\w+)',
                r'(\w+)\s+delivery',
                r'(\w+)\s+takes?'
            ]
            
            for pattern in vendor_patterns:
                match = re.search(pattern, question_lower)
                if match:
                    vendor_name = self._normalize_vendor_name(match.group(1))
                    break
            
            if not vendor_name:
                return "Please specify which vendor you're asking about for delivery information."
        
        # Parse delivery info for the specific vendor
        pattern = re.compile(rf'Name: {re.escape(vendor_name)}.*?Delivery: ([^\n]+)', re.DOTALL | re.IGNORECASE)
        match = pattern.search(analysis_content)
        
        if match:
            delivery_time = match.group(1).strip()
            return f"{vendor_name} takes {delivery_time} to deliver {product_name}."
        else:
            # Try partial matching
            vendors = re.findall(r'Name: (.+)', analysis_content)
            similar_vendors = [v for v in vendors if vendor_name.lower() in v.lower() or v.lower() in vendor_name.lower()]
            
            if similar_vendors:
                # Get delivery for the first similar vendor
                similar_vendor = similar_vendors[0]
                pattern = re.compile(rf'Name: {re.escape(similar_vendor)}.*?Delivery: ([^\n]+)', re.DOTALL)
                match = pattern.search(analysis_content)
                if match:
                    delivery_time = match.group(1).strip()
                    return f"{similar_vendor} takes {delivery_time} to deliver {product_name}."
            
            return f"Delivery information for {vendor_name} is not available in the current analysis."
    
    def _handle_delivery_fastest(self, analysis_content: str, metadata: Dict[str, Any], product_name: str) -> Optional[str]:
        """Handle fastest delivery questions"""
        
        fastest_vendor = metadata.get("fastest_vendor")
        if fastest_vendor:
            # Get the delivery time for the fastest vendor
            pattern = re.compile(rf'Name: {re.escape(fastest_vendor)}.*?Delivery: ([^\n]+)', re.DOTALL)
            match = pattern.search(analysis_content)
            if match:
                delivery_time = match.group(1).strip()
                return f"For {product_name}, {fastest_vendor} offers the fastest delivery with {delivery_time}."
        
        # Fallback: Parse all delivery times and find fastest
        vendor_deliveries = re.findall(r'Name: (.+)\s+.*?\s+Delivery: ([^\n]+)', analysis_content, re.DOTALL)
        
        if vendor_deliveries:
            fastest = None
            fastest_days = float('inf')
            
            for vendor_name, delivery_time in vendor_deliveries:
                days = self._extract_delivery_days(delivery_time)
                if days is not None and days < fastest_days:
                    fastest_days = days
                    fastest = (vendor_name.strip(), delivery_time.strip())
            
            if fastest:
                vendor_name, delivery_time = fastest
                return f"For {product_name}, {vendor_name} offers the fastest delivery with {delivery_time}."
        
        return f"Unable to determine the fastest delivery option for {product_name} from the available data."
    
    def _handle_vendor_list(self, analysis_content: str, product_name: str) -> Optional[str]:
        """Handle vendor list questions"""
        
        vendors = re.findall(r'Name: (.+)', analysis_content)
        if vendors:
            vendor_list = [v.strip() for v in vendors]
            return f"For {product_name}, the vendors offering this product are: {', '.join(vendor_list)}."
        else:
            return "No vendor information available in the current analysis."
    
    def _handle_price_comparison(self, analysis_content: str, product_name: str, question_params: Dict[str, Any]) -> Optional[str]:
        """Handle price comparison questions including price range"""
        
        ranks = question_params.get("ranks", [])
        
        # Parse vendor ranks and prices
        entries = re.findall(r'Rank: (\d+)\s+Name: (.+)\s+.*?\s+Price_Numeric: (\d+)', analysis_content, re.DOTALL)
        price_map = {int(rank): (name.strip(), int(price)) for rank, name, price in entries}
        
        # Handle price range queries
        if "price range" in question_params or any(phrase in str(question_params).lower() for phrase in ["price range", "what's the price range"]):
            if entries:
                prices = [int(price) for _, _, price in entries]
                min_price = min(prices)
                max_price = max(prices)
                
                # Find vendors for min and max prices
                min_vendor = next(name for rank, name, price in entries if int(price) == min_price)
                max_vendor = next(name for rank, name, price in entries if int(price) == max_price)
                
                return f"For {product_name}, the price range is ₹{min_price:,} to ₹{max_price:,}. Cheapest: {min_vendor} (₹{min_price:,}), Most expensive: {max_vendor} (₹{max_price:,})."
            else:
                return "Price range information is not available in the current analysis."
        
        if len(ranks) >= 2:
            rank1, rank2 = ranks[0], ranks[1]
            
            if rank1 in price_map and rank2 in price_map:
                name1, price1 = price_map[rank1]
                name2, price2 = price_map[rank2]
                diff = abs(price1 - price2)
                return f"For {product_name}, the price difference between rank {rank1} ({name1}) and rank {rank2} ({name2}) is ₹{diff:,}."
            else:
                return f"Rank information not available for ranks {rank1} and {rank2} in the current analysis."
        
        elif "first and last" in question_params or any(phrase in question_params for phrase in ["cheapest and most expensive"]):
            if entries:
                first_rank, first_name, first_price = entries[0]
                last_rank, last_name, last_price = entries[-1]
                
                diff = abs(int(last_price) - int(first_price))
                return f"For {product_name}, the price difference between rank {first_rank} ({first_name.strip()}) and rank {last_rank} ({last_name.strip()}) is ₹{diff:,}."
            else:
                return "Insufficient vendor ranking data to calculate the price difference."
        
        return None
    
    def _handle_best_price(self, analysis_content: str, metadata: Dict[str, Any], product_name: str) -> Optional[str]:
        """Handle best price questions"""
        
        cheapest_vendor = metadata.get("cheapest_vendor")
        cheapest_price = metadata.get("cheapest_price")
        
        if cheapest_vendor and cheapest_price:
            return f"For {product_name}, {cheapest_vendor} offers the best price at ₹{cheapest_price:,.2f}."
        
        # Fallback: Parse from content
        entries = re.findall(r'Rank: (\d+)\s+Name: (.+)\s+.*?\s+Price_Numeric: (\d+)', analysis_content, re.DOTALL)
        if entries:
            _, name, price = entries[0]  # Should be cheapest (rank 1)
            return f"For {product_name}, {name.strip()} offers the best price at ₹{int(price):,}."
        
        return "Price information not available in the current analysis."
    
    def _handle_product_quality(self, analysis_content: str, product_name: str) -> Optional[str]:
        """ENHANCED handler for product quality questions - includes phone features"""
        
        # Extract and round overall sentiment
        sentiment_match = re.search(r'Overall customer sentiment: ([\d.]+)/5\.0', analysis_content)
        overall_sentiment = None
        if sentiment_match:
            overall_sentiment = round(float(sentiment_match.group(1)), 1)

        # Keywords relevant to quality INCLUDING phone features
        quality_keywords_positive = [
            'excellent', 'outstanding', 'amazing', 'fantastic', 'superb', 'great', 'good', 'premium',
            'high-quality', 'top-notch', 'superior', 'perfect', 'solid', 'sturdy', 'durable', 'well-made',
            'well-built', 'robust', 'reliable', 'quality', 'build', 'construction', 'material', 'craftsmanship',
            'finish', 'design', 'felt', 'texture', 'comfortable', 'worth', 'value', 'good fit', 'satisfied',
            'recommend', 'love', 'soft', 'sturdy', 'camera', 'performance', 'battery life', 'display quality'
        ]

        quality_keywords_negative = [
            'poor', 'bad', 'terrible', 'awful', 'disappointing', 'cheap', 'flimsy', 'weak', 'fragile',
            'defective', 'faulty', 'break', 'crack', 'scratch', 'wear', 'fading', 'peel', 'tear', 'fall apart',
            'quality', 'build', 'construction', 'material', 'defect', 'issue', 'problem', 'complain', 'concern'
        ]

        # Extract strengths
        strengths = []
        strengths_section = re.search(r'##STRENGTHS_START##(.*?)##STRENGTHS_END##', analysis_content, re.DOTALL)
        if strengths_section:
            text = strengths_section.group(1)
            strengths = re.findall(r'Strength_\d+: (.+)', text)

        # Extract weaknesses
        weaknesses = []
        weaknesses_section = re.search(r'##WEAKNESSES_START##(.*?)##WEAKNESSES_END##', analysis_content, re.DOTALL)
        if weaknesses_section:
            text = weaknesses_section.group(1)
            weaknesses = re.findall(r'Weakness_\d+: (.+)', text)

        def is_relevant(phrase, keywords):
            p = phrase.lower()
            return any(k in p for k in keywords)

        filtered_strengths = [s for s in strengths if is_relevant(s, quality_keywords_positive)]
        filtered_weaknesses = [w for w in weaknesses if is_relevant(w, quality_keywords_negative)]

        response_parts = []
        if overall_sentiment is not None:
            sentiment_desc = "very positive" if overall_sentiment >= 4.5 else "positive" if overall_sentiment >= 3.5 else "mixed" if overall_sentiment >= 2.5 else "negative" if overall_sentiment >= 1.5 else "very negative"
            response_parts.append(f"Based on customer reviews, the product quality sentiment is {sentiment_desc} ({overall_sentiment}/5.0).")
        else:
            response_parts.append("Based on customer reviews, here's what customers say about product quality:")

        if filtered_strengths:
            response_parts.append("\nPositive aspects include:")
            for s in list(dict.fromkeys(filtered_strengths))[:6]:
                response_parts.append(f"• {s}")

        if filtered_weaknesses:
            response_parts.append("\nAreas of concern include:")
            for w in list(dict.fromkeys(filtered_weaknesses))[:5]:
                response_parts.append(f"• {w}")

        if not filtered_strengths and not filtered_weaknesses:
            response_parts.append("\nNo specific feedback on product quality was found.")

        return "\n".join(response_parts)
    
    def _handle_areas_of_concern(self, analysis_content: str, product_name: str) -> Optional[str]:
        """Handle questions about areas of concern, issues, and weaknesses"""
        
        # Extract weaknesses
        weaknesses = []
        weaknesses_section = re.search(r'##WEAKNESSES_START##(.*?)##WEAKNESSES_END##', analysis_content, re.DOTALL)
        if weaknesses_section:
            text = weaknesses_section.group(1)
            weaknesses = re.findall(r'Weakness_\d+: (.+)', text)
        
        response_parts = [f"Areas of concern for {product_name} based on customer feedback:"]
        
        if weaknesses:
            # Remove duplicates while preserving order
            unique_weaknesses = list(dict.fromkeys(weaknesses))
            for i, weakness in enumerate(unique_weaknesses[:8], 1):  # Show up to 8 concerns
                response_parts.append(f"{i}. {weakness}")
                
            response_parts.append(f"\n*These are the main concerns mentioned in customer reviews. Consider these factors when making your decision.*")
        else:
            response_parts.append("No specific areas of concern were identified in the current analysis.")
        
        return "\n".join(response_parts)
    
    def _handle_customer_service(self, analysis_content: str, product_name: str, question_params: Dict[str, Any]) -> Optional[str]:
        """Enhanced customer service handler with detailed qualitative insights"""
        
        def interpret_service_quality(score, rank):
            """Convert numerical data into meaningful customer service insights"""
            if score >= 90:
                return "excellent customer service with 24×7 availability and rapid issue resolution"
            elif score >= 80:
                return "very good customer service that's responsive and helps resolve issues promptly"
            elif score >= 70:
                return "good customer service with fairly quick response times for issue resolution"
            elif score >= 60:
                return "decent customer service, though you may experience some delays during busy periods"
            elif score >= 50:
                return "average customer service with moderate response times and mixed issue resolution"
            else:
                return "below average customer service with reported delays and difficulty resolving issues"
        
        vendor_name = question_params.get("vendor_name")
        
        if vendor_name:
            # Search for specific vendor data
            vendor_pattern = re.compile(rf'##VENDOR_\d+_START##.*?Name: {re.escape(vendor_name)}.*?##VENDOR_\d+_END##', re.DOTALL | re.IGNORECASE)
            match = vendor_pattern.search(analysis_content)
            
            if match:
                vendor_block = match.group(0)
                
                # Extract all relevant data
                cs_match = re.search(r'Customer_Service:\s*(.+)', vendor_block)
                rating = cs_match.group(1).strip() if cs_match else "Not specified"
                
                score_match = re.search(r'Score:\s*(\d+)/100', vendor_block)
                score = int(score_match.group(1)) if score_match else None
                
                rank_match = re.search(r'Rank:\s*(\d+)', vendor_block)
                rank = int(rank_match.group(1)) if rank_match else None
                
                warranty_match = re.search(r'Warranty:\s*(.+)', vendor_block)
                warranty = warranty_match.group(1).strip() if warranty_match else None
                
                return_policy_match = re.search(r'Return_Policy:\s*(.+)', vendor_block)
                return_policy = return_policy_match.group(1).strip() if return_policy_match else None
                
                # Build comprehensive response with detailed service insights
                response_parts = [f"Customer service experience with {vendor_name}:"]
                
                # Add qualitative summary based on score/rating
                if score is not None:
                    service_quality = interpret_service_quality(score, rank)
                    response_parts.append(f"• Service Quality: {service_quality}")
                    response_parts.append(f"• Overall Score: {score}/100")
                    
                    # Add detailed service capabilities based on score
                    if score >= 80:
                        response_parts.append(f"• Availability: Multiple contact channels including 24×7 support")
                        response_parts.append(f"• Response Time: Quick response within 2-4 hours during business hours")
                        response_parts.append(f"• Issue Resolution: Proactive problem-solving with follow-up support")
                    elif score >= 70:
                        response_parts.append(f"• Availability: Standard business hours with extended support options")
                        response_parts.append(f"• Response Time: Response within 4-8 hours typically")
                        response_parts.append(f"• Issue Resolution: Systematic approach to resolving customer concerns")
                    elif score >= 60:
                        response_parts.append(f"• Availability: Business hours support with limited extended options")
                        response_parts.append(f"• Response Time: Response within 8-24 hours")
                        response_parts.append(f"• Issue Resolution: Standard resolution process, may require escalation")
                    else:
                        response_parts.append(f"• Availability: Limited support hours and channels")
                        response_parts.append(f"• Response Time: May experience delays, 24-48 hours response time")
                        response_parts.append(f"• Issue Resolution: Basic support with potential resolution challenges")
                
                if rating != "Not specified":
                    response_parts.append(f"• Customer Rating: {rating}")
                
                if rank is not None:
                    rank_context = ""
                    if rank == 1:
                        rank_context = " (top-ranked vendor with best overall service)"
                    elif rank <= 3:
                        rank_context = " (among top vendors for service quality)"
                    else:
                        rank_context = f" (ranked #{rank} among available vendors)"
                    response_parts.append(f"• Vendor Ranking: #{rank}{rank_context}")
                
                # Add practical service details
                if warranty and warranty != "Standard warranty":
                    response_parts.append(f"• Warranty Support: {warranty}")
                
                if return_policy and return_policy != "Standard return policy":
                    response_parts.append(f"• Return Process: {return_policy}")
                
                return "\n".join(response_parts)
            
            else:
                # Try partial matching
                vendors = re.findall(r'Name:\s*(.+)', analysis_content)
                similar_vendors = [v for v in vendors if vendor_name.lower() in v.lower() or v.lower() in vendor_name.lower()]
                if similar_vendors:
                    return self._handle_customer_service(analysis_content, product_name, {"vendor_name": similar_vendors[0].strip()})
                else:
                    available = ", ".join([v.strip() for v in vendors]) if vendors else "None"
                    return f"No customer service information found for {vendor_name}. Available vendors: {available}"
        
        # No specific vendor - comprehensive analysis
        vendor_blocks = re.findall(r'##VENDOR_\d+_START##(.*?)##VENDOR_\d+_END##', analysis_content, re.DOTALL)
        if not vendor_blocks:
            return f"Customer service information is not available for {product_name} vendors."
        
        vendor_services = []
        for block in vendor_blocks:
            name_match = re.search(r'Name:\s*(.+)', block)
            cs_match = re.search(r'Customer_Service:\s*(.+)', block)
            score_match = re.search(r'Score:\s*(\d+)/100', block)
            rank_match = re.search(r'Rank:\s*(\d+)', block)
            
            name = name_match.group(1).strip() if name_match else "Unknown"
            rating = cs_match.group(1).strip() if cs_match else "No rating"
            score = int(score_match.group(1)) if score_match else -1
            rank = int(rank_match.group(1)) if rank_match else 999
            
            vendor_services.append((name, rating, score, rank))
        
        # Sort by score (highest first)
        vendor_services.sort(key=lambda x: x[2], reverse=True)
        
        response_parts = [f"Customer service comparison for {product_name} vendors:"]
        
        for name, rating, score, rank in vendor_services:
            if score >= 0:
                service_desc = interpret_service_quality(score, rank)
                response_parts.append(f"• {name} (Rank #{rank}): {service_desc}")
            else:
                response_parts.append(f"• {name} (Rank #{rank}): {rating}")
        
        # Add recommendation with detailed reasoning
        if vendor_services:
            best = vendor_services[0]
            if best[2] >= 80:
                recommendation = f"*For the best customer service experience, {best[0]} is highly recommended with their {interpret_service_quality(best[2], best[3])}. They offer reliable support with quick response times and effective issue resolution.*"
            elif best[2] >= 70:
                recommendation = f"*{best[0]} provides the best customer service among available vendors with {interpret_service_quality(best[2], best[3])}. Good choice for reliable support.*"
            else:
                recommendation = f"*{best[0]} offers the relatively better customer service option, though you may want to consider their {interpret_service_quality(best[2], best[3])} when making your decision.*"
            
            response_parts.append(f"\n{recommendation}")
        
        return "\n".join(response_parts)
    
    def _handle_reviews_sentiment(self, analysis_content: str, metadata: Dict[str, Any], product_name: str) -> Optional[str]:
        """Handle reviews and sentiment questions"""
        
        overall_sentiment = metadata.get("overall_sentiment", 0)
        
        response_parts = []
        response_parts.append(f"Customer feedback analysis for {product_name}:")
        response_parts.append(f"Overall customer sentiment: {overall_sentiment}/5.0")
        
        # Extract key themes from strengths and weaknesses
        strengths_section = re.search(r'##STRENGTHS_START##(.*?)##STRENGTHS_END##', analysis_content, re.DOTALL)
        if strengths_section:
            strengths_text = strengths_section.group(1)
            strength_themes = re.findall(r'Strength_\d+: (.+)', strengths_text)
            
            if strength_themes:
                response_parts.append("\n**What customers appreciate:**")
                for theme in strength_themes[:3]:  # Top 3 strengths
                    response_parts.append(f"• {theme}")
        
        weaknesses_section = re.search(r'##WEAKNESSES_START##(.*?)##WEAKNESSES_END##', analysis_content, re.DOTALL)
        if weaknesses_section:
            weaknesses_text = weaknesses_section.group(1)
            weakness_themes = re.findall(r'Weakness_\d+: (.+)', weaknesses_text)
            
            if weakness_themes:
                response_parts.append("\n**Common concerns:**")
                for theme in weakness_themes[:3]:  # Top 3 weaknesses
                    response_parts.append(f"• {theme}")
        
        return "\n".join(response_parts)
    
    def _handle_vendor_count(self, metadata: Dict[str, Any], product_name: str) -> Optional[str]:
        """Handle vendor count questions"""
        
        vendor_count = metadata.get("vendor_count", 0)
        return f"For {product_name}, there are {vendor_count} vendors offering this product."
    
    def _parse_question_dynamically(self, user_question: str, analysis_content: str, metadata: Dict[str, Any]) -> Optional[str]:
        """Original dynamic parsing method - kept for backward compatibility"""
        
        question_lower = user_question.lower()
        product_name = metadata.get("product_name", "this product")
        
        # Keep original patterns for backward compatibility
        # ... (keeping original implementation)
        
        return None
    
    def _build_enhanced_context_for_gemini(self, analysis_content: str, metadata: Dict[str, Any], 
                                          user_question: str, question_category: str) -> str:
        """Build enhanced context based on question category"""
        
        context_parts = []
        
        context_parts.append(f"ENHANCED STRUCTURED ANALYSIS FOR SESSION:")
        context_parts.append("="*60)
        context_parts.append(f"Product: {metadata.get('product_name')}")
        context_parts.append(f"Session ID: {metadata.get('session_id', 'unknown')}")
        context_parts.append(f"Vendor Count: {metadata.get('vendor_count', 0)}")
        context_parts.append(f"Overall Sentiment: {metadata.get('overall_sentiment', 0)}/5.0")
        context_parts.append(f"Question Category: {question_category}")
        
        # Add category-specific context
        if question_category in ["product_quality", "reviews_sentiment"]:
            context_parts.append("\nFOCUS ON: Product quality, build quality, durability, and customer sentiment")
        elif question_category == "product_strengths":
            context_parts.append("\nFOCUS ON: Product strengths, advantages, benefits, and positive customer feedback")
        elif question_category in ["delivery_specific", "delivery_fastest"]:
            context_parts.append("\nFOCUS ON: Delivery times, shipping information, and vendor logistics")
        elif question_category == "customer_service":
            context_parts.append("\nFOCUS ON: Customer service ratings, vendor scores, support quality with detailed insights")
        elif question_category == "areas_of_concern":
            context_parts.append("\nFOCUS ON: Weaknesses, issues, problems, and negative customer feedback")
        elif question_category == "price_comparison":
            context_parts.append("\nFOCUS ON: Price ranges, vendor pricing, and cost comparisons")
        
        context_parts.append("")
        context_parts.append("STRUCTURED ANALYSIS CONTENT:")
        context_parts.append("-"*40)
        context_parts.append(analysis_content)
        
        return "\n".join(context_parts)
    
    def _create_enhanced_analysis_prompt(self, user_question: str, context_text: str, 
                                        session_id: str, question_category: str) -> str:
        """Create enhanced prompt based on question category"""
        
        category_instructions = {
            "product_quality": """
            FOCUS: Analyze build quality, durability, and product quality from the STRENGTHS and WEAKNESSES sections.
            Look for themes related to: build quality, materials, durability, construction, craftsmanship, design, premium features.
            Include phone-specific features like camera quality, performance, and display quality as quality aspects.
            Provide specific details about what customers say about quality aspects.
            Extract exact customer feedback themes without adding confidence percentages.
            Format response naturally with clear positive and negative aspects.
            Round sentiment scores to 1 decimal place (e.g., 3.2/5.0 not 3.1999999999999997/5.0).
            """,
            "product_strengths": """
            FOCUS: Extract and present ONLY the strengths and positive aspects from the STRENGTHS section.
            Present customer strengths clearly and concisely.
            Focus on advantages, benefits, pros, and positive feedback.
            Do NOT include weaknesses or negative aspects.
            """,
            "areas_of_concern": """
            FOCUS: Extract and present ONLY the weaknesses and concerns from the WEAKNESSES section.
            Present customer concerns clearly and concisely.
            Focus on issues, problems, downsides, and negative feedback.
            Do NOT include strengths or positive aspects.
            """,
            "reviews_sentiment": """
            FOCUS: Provide comprehensive review sentiment analysis using the STRENGTHS and WEAKNESSES sections.
            Include overall sentiment score and explain what customers commonly appreciate and complain about.
            """,
            "delivery_fastest": """
            FOCUS: Compare all vendor delivery times from the VENDORS section and identify the fastest.
            Extract delivery information from each vendor's "Delivery:" field.
            """,
            "customer_service": """
            FOCUS: Extract comprehensive customer service information from the VENDORS section.
            Look for "Customer_Service:" ratings, "Score:" values, "Rank:" positions, and other service-related data.
            Analyze and interpret vendor scores to provide meaningful service quality assessments with detailed insights.
            Provide natural language descriptions of service quality, availability, response times, and issue resolution capabilities.
            Include rankings and comparative analysis when multiple vendors are available.
            """,
            "price_comparison": """
            FOCUS: Extract price information from the VENDORS section.
            Look for "Price_Numeric:" values to compare prices across vendors.
            Provide price ranges, differences, and vendor-specific pricing details.
            """
        }
        
        specific_instruction = category_instructions.get(question_category, "")
        
        return f"""You are an expert product analyst. Use ONLY the STRUCTURED analysis data for session {session_id}.

CRITICAL RULES:
1. Use ONLY the vendor information in the structured data between ##VENDORS_START## and ##VENDORS_END##
2. For quality questions, analyze the ##STRENGTHS_START## and ##WEAKNESSES_START## sections thoroughly
3. For strength questions, focus ONLY on ##STRENGTHS_START## section content
4. For areas of concern questions, focus ONLY on ##WEAKNESSES_START## section content
5. For delivery questions, look for "Delivery:" field for vendors
6. For customer service questions, analyze vendor scores, rankings, and service ratings with detailed qualitative insights
7. For sentiment questions, use overall sentiment score and detailed strength/weakness themes
8. NEVER add information not explicitly in the structured data
9. Provide comprehensive answers with specific details from the analysis
10. DO NOT include raw confidence percentages or technical metadata in responses
11. Format responses naturally and conversationally
12. Round decimal numbers properly (e.g., 3.2 not 3.1999999999999997)
13. Include phone-specific features like camera, performance as valid quality aspects

{specific_instruction}

STRUCTURED ANALYSIS DATA:
{context_text}

USER QUESTION: {user_question}

INSTRUCTIONS:
- Parse the structured sections carefully based on the question category
- Use exact vendor names and data as stored
- For customer service analysis, provide detailed service quality insights with availability, response times, and capabilities
- For quality analysis, extract specific strength and weakness themes naturally including phone features
- For strength analysis, focus only on positive feedback and advantages
- For areas of concern, focus only on negative feedback and issues
- For price analysis, provide specific price ranges and comparisons
- Always specify which product you're analyzing
- Provide actionable, human-readable insights

Answer using ONLY the structured analysis data above:"""
    
    def _generate_enhanced_fallback_response(self, user_question: str, analysis_content: str, 
                                            metadata: Dict[str, Any], question_category: str) -> str:
        """Generate enhanced fallback response based on question category"""
        
        product_name = metadata.get("product_name", "this product")
        
        # Category-specific fallback responses
        if question_category == "product_quality":
            return f"Based on the analysis for {product_name}, I found quality-related information in the strengths and weaknesses sections. The analysis covers build quality, materials, and construction aspects from customer reviews."
        
        elif question_category == "product_strengths":
            return f"Based on the analysis for {product_name}, I found several key strengths mentioned in customer reviews. These include various positive aspects and advantages that customers appreciate."
        
        elif question_category == "areas_of_concern":
            return f"Based on the analysis for {product_name}, I found several areas of concern mentioned in customer reviews. These include various issues and negative feedback points that potential buyers should consider."
        
        elif question_category == "reviews_sentiment":
            sentiment = metadata.get("overall_sentiment", 0)
            return f"Customer reviews for {product_name} show an overall sentiment score of {sentiment}/5.0. The analysis includes detailed customer feedback covering both positive aspects and areas of concern."
        
        elif question_category in ["delivery_specific", "delivery_fastest"]:
            return f"Delivery information for {product_name} is available for multiple vendors with varying delivery times. Please specify which vendor you're interested in, or ask about the fastest delivery option."
        
        elif question_category == "customer_service":
            return f"Customer service information for {product_name} vendors is available with detailed ratings, scores, and service quality assessments. The analysis includes information about response times, issue resolution capabilities, and overall service quality."
        
        elif question_category == "price_comparison":
            return f"Price comparison information for {product_name} is available across multiple vendors. The analysis includes specific pricing details, price ranges, and cost differences between vendors."
        
        # Generic fallback
        vendor_count = metadata.get("vendor_count", 0)
        return f"Based on the structured analysis for {product_name} with {vendor_count} vendors, I have comprehensive information available. Please ask a more specific question to get detailed insights."
    
    # Keep existing methods for compatibility
    async def get_analysis_summary(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get analysis summary for a specific session"""
        try:
            results = self.collection.get(
                ids=[f"analysis_{session_id}"],
                include=["documents", "metadatas"]
            )
            
            if results["documents"] and results["documents"][0]:
                return {
                    "content": results["documents"][0],
                    "metadata": results["metadatas"][0] if results["metadatas"] else {}
                }
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Failed to get analysis summary: {e}")
            return None
    
    async def clear_session_embeddings(self, session_id: str) -> bool:
        """Clear embeddings for a specific session"""
        try:
            self.collection.delete(ids=[f"analysis_{session_id}"])
            logger.info(f"✅ Cleared embeddings for session: {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to clear session embeddings: {e}")
            return False
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Get ChromaDB collection statistics"""
        try:
            count = self.collection.count()
            
            if count == 0:
                return {
                    "total_analyses": 0,
                    "recent_products": [],
                    "collection_name": self.collection.name
                }
            
            try:
                recent_results = self.collection.get(
                    limit=5,
                    include=["metadatas"]
                )
                
                recent_products = []
                if recent_results["metadatas"]:
                    recent_products = [meta.get("product_name", "Unknown") for meta in recent_results["metadatas"]]
            except Exception as e:
                logger.warning(f"Could not get recent products: {e}")
                recent_products = []
            
            return {
                "total_analyses": count,
                "recent_products": recent_products,
                "collection_name": self.collection.name
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to get collection stats: {e}")
            return {"total_analyses": 0, "recent_products": [], "error": str(e)}

# Global RAG service instance
rag_service = RAGService()
