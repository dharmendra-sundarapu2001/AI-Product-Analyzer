import json
import logging
from typing import Dict, List, Any, Tuple
import statistics
import asyncio
from datetime import datetime
from app.agents.ai_service import ai_service
from app.schemas.product import VendorRanking, OfferDetails

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VendorRankingAgent:
    def __init__(self):
        # ✅ Configurable scoring criteria (can be adjusted dynamically)
        self.scoring_criteria = {
            "price": 0.30, 
            "availability": 0.15,
            "shipping": 0.15,
            "reputation": 0.25,
            "policies": 0.15
        }
        logger.info("🏆 Enhanced Dynamic Vendor Ranking Agent initialized")
        logger.info(f"📊 Scoring criteria: {self.scoring_criteria}")
    
    async def rank_vendors(self, scraped_data: Dict[str, Any], analysis_data: Dict[str, Any], product_name: str = "") -> List[Dict[str, Any]]:
        """Main method to rank vendors based on multiple criteria - fully dynamic"""
        
        logger.info(f"🏆 RANKING AGENT: Starting dynamic vendor ranking")
        logger.info(f"📊 Scoring criteria: {self.scoring_criteria}")
        logger.info(f"🕐 Started at: {datetime.now()}")
        
        # Store product name for exact model matching
        self.product_name = product_name
        logger.info(f"🔍 Product being ranked: {product_name}")
        
        try:
            vendor_data = self._extract_vendor_data(scraped_data)
            
            if not vendor_data:
                logger.warning(f"⚠️ No vendor data found for ranking")
                return []
            
            vendor_names = list(vendor_data.keys())
            logger.info(f"🏪 Found {len(vendor_names)} vendors to evaluate: {vendor_names}")
            
            scored_vendors = []
            for vendor_name, vendor_info in vendor_data.items():
                try:
                    logger.info(f"📊 Scoring vendor: {vendor_name}")
                    score_breakdown = await self._score_vendor(vendor_name, vendor_info, analysis_data)
                    
                    vendor_ranking = {
                        "name": vendor_name,
                        "score": score_breakdown["total_score"],
                        "justification": score_breakdown["justification"],
                        "offer": self._format_offer_details(vendor_info),
                        "source": vendor_info.get("source", "Dynamic web scraping"),
                        "score_breakdown": score_breakdown["criteria_scores"],
                        "url": vendor_info.get("url") or self._generate_dynamic_vendor_url(vendor_name),
                        "metadata": {
                            "products_found": len(vendor_info.get("listings", [])),
                            "price_points": len(vendor_info.get("prices", [])),
                            "rating_count": len(vendor_info.get("ratings", [])),
                            "data_quality": self._assess_vendor_data_quality(vendor_info)
                        }
                    }
                    
                    scored_vendors.append(vendor_ranking)
                    logger.info(f"✅ Vendor {vendor_name} scored: {score_breakdown['total_score']:.2f}/100")
                    
                except Exception as e:
                    logger.error(f"❌ Error scoring vendor {vendor_name}: {e}")
                    fallback_ranking = self._generate_fallback_vendor_ranking(vendor_name, vendor_info)
                    scored_vendors.append(fallback_ranking)
            
            scored_vendors.sort(key=lambda x: x["score"], reverse=True)
            
            for i, vendor in enumerate(scored_vendors):
                vendor["rank"] = i + 1
            
            logger.info(f"🎉 RANKING AGENT COMPLETED")
            
            if scored_vendors:
                top_vendor = scored_vendors[0]
                logger.info(f"🏆 Top vendor: {top_vendor['name']} (Score: {top_vendor['score']:.2f})")
            else:
                logger.info("No vendors ranked")
            
            logger.info(f"📊 Ranked {len(scored_vendors)} vendors total")
            logger.info(f"🕐 Completed at: {datetime.now()}")
            
            validated_vendors = self._validate_vendor_rankings(scored_vendors)
            
            return validated_vendors
            
        except Exception as e:
            logger.error(f"❌ Critical error in vendor ranking: {e}")
            return []
    
    def _generate_fallback_vendor_ranking(self, vendor_name: str, vendor_info: Dict) -> Dict[str, Any]:
        """Generate fallback ranking when scoring fails"""
        return {
            "name": vendor_name,
            "score": 50.0,
            "justification": "Fallback scoring due to data processing error",
            "offer": self._format_offer_details(vendor_info),
            "source": vendor_info.get("source", "Dynamic web scraping"),
            "score_breakdown": {
                "price": 50.0,
                "availability": 50.0, 
                "shipping": 50.0,
                "reputation": 50.0,
                "policies": 50.0
            },
            "url": vendor_info.get("url") or self._generate_dynamic_vendor_url(vendor_name),
            "metadata": {
                "products_found": len(vendor_info.get("listings", [])),
                "price_points": len(vendor_info.get("prices", [])),
                "rating_count": len(vendor_info.get("ratings", [])),
                "data_quality": "fallback"
            },
            "rank": 999
        }
    
    def _validate_vendor_rankings(self, scored_vendors: List[Dict]) -> List[Dict]:
        """Validate vendor rankings structure before returning"""
        validated = []
        
        for vendor in scored_vendors:
            try:
                required_fields = ["name", "score", "justification", "offer", "source"]
                
                if all(field in vendor for field in required_fields):
                    if isinstance(vendor["score"], (int, float)) and 0 <= vendor["score"] <= 100:
                        validated.append(vendor)
                    else:
                        logger.warning(f"⚠️ Invalid score for vendor {vendor.get('name', 'Unknown')}: {vendor.get('score')}")
                        vendor["score"] = max(0, min(100, float(vendor.get("score", 50))))
                        validated.append(vendor)
                else:
                    logger.warning(f"⚠️ Missing required fields for vendor: {vendor}")
                    
            except Exception as e:
                logger.error(f"❌ Error validating vendor ranking: {e}")
        
        logger.info(f"✅ Validated {len(validated)} out of {len(scored_vendors)} vendor rankings")
        return validated
    
    def _extract_vendor_data(self, scraped_data: Dict[str, Any]) -> Dict[str, Dict]:
        """Extract and consolidate vendor information from scraped data - fully dynamic with product matching"""
        
        vendor_data = {}
        
        product_listings = scraped_data.get("product_listings", [])
        if not isinstance(product_listings, list):
            logger.warning(f"⚠️ product_listings is not a list: {type(product_listings)}")
            product_listings = []
        
        # ENHANCED: Get the original product name for matching
        original_product = scraped_data.get("metadata", {}).get("product_name", "")
        search_keywords = original_product.lower().split() if original_product else []
        
        for listing in product_listings:
            if not isinstance(listing, dict):
                continue
                
            vendor_name = listing.get("vendor")
            if not vendor_name or not isinstance(vendor_name, str):
                continue
            
            # ENHANCED: Filter products based on relevance to original search
            listing_title = listing.get("title", "").lower()
            if search_keywords:
                # Calculate relevance score - must contain at least 50% of keywords
                matching_keywords = sum(1 for keyword in search_keywords if keyword in listing_title)
                relevance_score = matching_keywords / len(search_keywords) if search_keywords else 0
                
                # Only include products that are reasonably relevant (at least 50% keyword match)
                if relevance_score < 0.5:
                    logger.debug(f"⚠️ Skipping irrelevant product: {listing_title[:50]}... (relevance: {relevance_score:.2f})")
                    continue
                else:
                    logger.debug(f"✅ Including relevant product: {listing_title[:50]}... (relevance: {relevance_score:.2f})")
            
            if vendor_name not in vendor_data:
                vendor_data[vendor_name] = {
                    "listings": [],
                    "prices": [],
                    "ratings": [],
                    "source": listing.get("source", ""),
                    "url": listing.get("url", ""),
                    "availability": listing.get("availability", ""),
                    "shipping_info": listing.get("shipping_info", ""),
                    "policies": listing.get("policies", ""),
                    "categories": set(),
                    "currency": listing.get("currency", "INR"),
                    "currency_symbol": listing.get("currency_symbol", "₹"),
                    "discovery_method": listing.get("discovery_method", "unknown")
                }
            
            vendor_data[vendor_name]["listings"].append(listing)
            
            price = listing.get("price")
            if price is not None and isinstance(price, (int, float)) and price > 0:
                vendor_data[vendor_name]["prices"].append(price)
                logger.debug(f"✅ Added price ₹{price} from relevant product: {listing_title[:30]}...")
            
            rating = listing.get("rating")
            if rating is not None and isinstance(rating, (int, float)) and 0 <= rating <= 5:
                vendor_data[vendor_name]["ratings"].append(rating)
            
            if listing.get("availability") and not vendor_data[vendor_name]["availability"]:
                vendor_data[vendor_name]["availability"] = str(listing["availability"])
            
            if not vendor_data[vendor_name]["url"] and listing.get("url"):
                vendor_data[vendor_name]["url"] = str(listing["url"])
            
            if listing.get("category"):
                vendor_data[vendor_name]["categories"].add(str(listing["category"]))
        
        # FIXED: Handle vendor_offers as both dict (new format) and list (legacy)
        vendor_offers = scraped_data.get("vendor_offers", {})
        if isinstance(vendor_offers, list):
            logger.debug("Converting legacy vendor_offers list format to dict")
            vendor_offers = {f"vendor_{i}": offer for i, offer in enumerate(vendor_offers)}
        elif not isinstance(vendor_offers, dict):
            logger.warning(f"⚠️ vendor_offers is neither list nor dict: {type(vendor_offers)}")
            vendor_offers = {}
            
        # Process vendor offers to extract exact pricing and vendor-specific details
        for vendor_name, offer_data in vendor_offers.items():
            if not isinstance(offer_data, dict):
                continue
                
            # Extract vendor name from offer data or use key
            actual_vendor_name = offer_data.get("vendor", vendor_name)
            
            # Ensure this vendor exists in our data
            if actual_vendor_name in vendor_data:
                # Extract exact prices from this vendor's products
                vendor_products = offer_data.get("products", [])
                exact_prices = []
                
                for product in vendor_products:
                    if isinstance(product, dict) and product.get("price"):
                        price = product["price"]
                        if isinstance(price, (int, float)) and price > 0:
                            exact_prices.append(price)
                            logger.debug(f"✅ Extracted exact price ₹{price} from {actual_vendor_name}")
                
                # Update vendor data with exact prices (replace aggregated prices)
                if exact_prices:
                    vendor_data[actual_vendor_name]["prices"] = exact_prices
                    logger.info(f"📊 Updated {actual_vendor_name} with {len(exact_prices)} exact prices: {exact_prices}")
                
                # Update additional vendor details
                if offer_data.get("total_products"):
                    vendor_data[actual_vendor_name]["total_products"] = offer_data["total_products"]
                
                if offer_data.get("method_used"):
                    vendor_data[actual_vendor_name]["extraction_method"] = offer_data["method_used"]
                    
                if offer_data.get("url") and not vendor_data[actual_vendor_name]["url"]:
                    vendor_data[actual_vendor_name]["url"] = offer_data["url"]
                
                # Extract reviews for this vendor
                vendor_reviews = offer_data.get("reviews", [])
                if vendor_reviews:
                    vendor_data[actual_vendor_name]["review_count"] = len(vendor_reviews)
                    # Calculate average sentiment from reviews
                    sentiments = [r.get("sentiment_score", 0) for r in vendor_reviews if r.get("sentiment_score")]
                    if sentiments:
                        vendor_data[actual_vendor_name]["avg_review_sentiment"] = sum(sentiments) / len(sentiments)
        
        logger.info(f"📋 Extracted data for {len(vendor_data)} vendors dynamically")
        return vendor_data
    
    async def _score_vendor(self, vendor_name: str, vendor_info: Dict, analysis_data: Dict) -> Dict[str, Any]:
        """Score a vendor based on multiple criteria - fully dynamic scoring"""
        
        criteria_scores = {}
        justifications = []
        
        try:
            price_score, price_justification = self._score_price(vendor_info, analysis_data)
            criteria_scores["price"] = price_score
            justifications.append(f"Price: {price_justification}")
            
            availability_score, availability_justification = self._score_availability(vendor_info)
            criteria_scores["availability"] = availability_score
            justifications.append(f"Availability: {availability_justification}")
            
            shipping_score, shipping_justification = self._score_shipping(vendor_info)
            criteria_scores["shipping"] = shipping_score
            justifications.append(f"Shipping: {shipping_justification}")
            
            reputation_score, reputation_justification = await self._score_reputation_dynamically(vendor_name, vendor_info, analysis_data)
            criteria_scores["reputation"] = reputation_score
            justifications.append(f"Reputation: {reputation_justification}")
            
            policies_score, policies_justification = self._score_policies(vendor_info)
            criteria_scores["policies"] = policies_score
            justifications.append(f"Policies: {policies_justification}")
            
            total_score = sum(
                criteria_scores[criterion] * weight 
                for criterion, weight in self.scoring_criteria.items()
            )
            
            return {
                "total_score": round(total_score, 1),
                "criteria_scores": criteria_scores,
                "justification": "; ".join(justifications)
            }
            
        except Exception as e:
            logger.error(f"❌ Error scoring vendor {vendor_name}: {e}")
            return {
                "total_score": 50.0,
                "criteria_scores": {
                    "price": 50.0,
                    "availability": 50.0, 
                    "shipping": 50.0,
                    "reputation": 50.0,
                    "policies": 50.0
                },
                "justification": f"Fallback scoring due to error: {str(e)[:100]}"
            }
    
    def _score_price(self, vendor_info: Dict, analysis_data: Dict) -> Tuple[float, str]:
        """Score vendor based on price competitiveness - fully dynamic"""
        
        try:
            vendor_prices = vendor_info.get("prices", [])
            if not vendor_prices or not isinstance(vendor_prices, list):
                return 50.0, "Price not available"
            valid_prices = [p for p in vendor_prices if isinstance(p, (int, float)) and p > 0]
            if not valid_prices:
                return 50.0, "Price not available"
            actual_price = min(valid_prices)  # Use minimum price for consistency with UI display
            vendor_currency = vendor_info.get("currency", "INR")
            currency_symbol = vendor_info.get("currency_symbol", 
                "₹" if vendor_currency == "INR" else 
                "$" if vendor_currency == "USD" else 
                "£" if vendor_currency == "GBP" else 
                "€" if vendor_currency == "EUR" else 
                vendor_currency)
            market_prices = analysis_data.get("price_analysis", {})
            market_avg = market_prices.get("avg_price")
            if market_avg and isinstance(market_avg, (int, float)):
                if actual_price <= market_avg:
                    score = 100.0
                    justification = f"Best price at {currency_symbol}{actual_price:,.0f} {vendor_currency} (market leader)"
                elif actual_price <= market_avg * 1.05:
                    score = 80.0
                    justification = f"Competitive price at {currency_symbol}{actual_price:,.0f} {vendor_currency} (near market average)"
                elif actual_price <= market_avg * 1.15:
                    score = 65.0
                    justification = f"Above average price at {currency_symbol}{actual_price:,.0f} {vendor_currency}"
                elif actual_price <= market_avg * 1.30:
                    score = 45.0
                    justification = f"High price at {currency_symbol}{actual_price:,.0f} {vendor_currency}"
                else:
                    score = 25.0
                    justification = f"Very high price at {currency_symbol}{actual_price:,.0f} {vendor_currency}"
            else:
                score = 70.0
                justification = f"Price at {currency_symbol}{actual_price:,.0f} {vendor_currency}"
            return score, justification
        except Exception as e:
            logger.error(f"❌ Error in price scoring: {e}")
            return 50.0, "Price scoring error"
    
    def _score_availability(self, vendor_info: Dict) -> Tuple[float, str]:
        """Score vendor based on product availability - enhanced dynamic detection"""
        
        try:
            availability_info = str(vendor_info.get("availability", "")).lower()
            
            if any(phrase in availability_info for phrase in ["in stock", "available now", "ready to ship", "immediate delivery"]):
                return 100.0, "In stock and ready"
            elif any(phrase in availability_info for phrase in ["limited stock", "few left", "low inventory", "limited quantity"]):
                return 75.0, "Limited availability"
            elif any(phrase in availability_info for phrase in ["out of stock", "unavailable", "sold out", "not available"]):
                return 0.0, "Out of stock"
            elif any(phrase in availability_info for phrase in ["pre-order", "backorder", "coming soon", "expected"]):
                return 50.0, "Pre-order/backorder"
            elif any(phrase in availability_info for phrase in ["temporary", "restocking", "will be back"]):
                return 40.0, "Temporarily unavailable"
            else:
                if availability_info.strip():
                    return 60.0, f"Status: {availability_info[:50]}"
                else:
                    return 55.0, "Availability status unknown"
                    
        except Exception as e:
            logger.error(f"❌ Error in availability scoring: {e}")
            return 50.0, "Availability scoring error"
    
    def _score_shipping(self, vendor_info: Dict) -> Tuple[float, str]:
        """Score vendor based on shipping options - enhanced dynamic detection"""
        
        try:
            shipping_info = str(vendor_info.get("shipping_info", "")).lower()
            
            if any(phrase in shipping_info for phrase in ["free shipping", "free delivery", "no shipping cost", "complimentary shipping"]):
                score = 100.0
                justification = "Free shipping available"
            elif any(phrase in shipping_info for phrase in ["same day", "next day", "overnight", "express"]):
                score = 90.0
                justification = "Fast shipping available"
            elif any(phrase in shipping_info for phrase in ["2-day", "2 day", "48 hour", "priority"]):
                score = 85.0
                justification = "2-day shipping available"
            elif any(phrase in shipping_info for phrase in ["3-5 days", "standard", "regular", "ground"]):
                score = 70.0
                justification = "Standard shipping"
            elif any(phrase in shipping_info for phrase in ["5-7 days", "business days", "week"]):
                score = 60.0
                justification = "Longer shipping time"
            elif any(phrase in shipping_info for phrase in ["international", "worldwide", "global"]):
                score = 55.0
                justification = "International shipping available"
            else:
                if shipping_info.strip():
                    score = 50.0
                    justification = f"Shipping: {shipping_info[:50]}"
                else:
                    score = 45.0
                    justification = "Shipping information not specified"
            
            return score, justification
            
        except Exception as e:
            logger.error(f"❌ Error in shipping scoring: {e}")
            return 50.0, "Shipping scoring error"
    
    async def _score_reputation(self, vendor_name: str, vendor_info: Dict, analysis_data: Dict) -> Tuple[float, str]:
        """Score vendor based on reputation and customer feedback - enhanced dynamic approach"""
        
        try:
            vendor_ratings = vendor_info.get("ratings", [])
            if vendor_ratings and isinstance(vendor_ratings, list):
                valid_ratings = [r for r in vendor_ratings if isinstance(r, (int, float)) and 0 <= r <= 5]
                if valid_ratings:
                    avg_rating = statistics.mean(valid_ratings)
                    rating_count = len(valid_ratings)
                    confidence_multiplier = min(1.0, rating_count / 10.0)
                    rating_score = (avg_rating / 5.0) * 100 * confidence_multiplier
                    
                    return rating_score, f"Customer rating: {avg_rating:.1f}/5.0 ({rating_count} reviews)"
            
            try:
                reputation_score = await self._ai_analyze_vendor_reputation(vendor_name, analysis_data)
                return reputation_score["score"], reputation_score["justification"]
            except Exception as e:
                logger.debug(f"AI reputation analysis failed for {vendor_name}: {e}")
            
            return self._dynamic_reputation_score(vendor_name, vendor_info)
            
        except Exception as e:
            logger.error(f"❌ Error in reputation scoring: {e}")
            return 50.0, "Reputation scoring error"
    
    async def _ai_analyze_vendor_reputation(self, vendor_name: str, analysis_data: Dict) -> Dict[str, Any]:
        """Use AI to analyze vendor reputation - enhanced with context"""
        
        prompt = f"""
        Analyze the reputation of "{vendor_name}" as an online retailer/marketplace.
        
        Consider these factors:
        - Customer service quality and responsiveness
        - Return/refund policy fairness and ease
        - Shipping reliability and speed
        - Overall trustworthiness and transparency
        - Market presence and brand recognition
        - Website security and payment safety
        - Product authenticity guarantee
        
        Provide a score from 0-100 where:
        - 90-100: Excellent reputation, market leader
        - 75-89: Good reputation, trusted retailer
        - 60-74: Average reputation, standard service
        - 45-59: Below average, some concerns
        - 0-44: Poor reputation, significant issues
        
        Return a JSON response:
        {{
            "score": 75.5,
            "justification": "Brief explanation of the score based on known reputation factors"
        }}
        
        Return only valid JSON.
        """
        
        try:
            response = await ai_service.generate_response(prompt, "gemini-1.5-flash")
            result = json.loads(response)
            
            score = float(result.get("score", 65.0))
            justification = result.get("justification", "AI reputation assessment")
            
            return {
                "score": max(0, min(100, score)),
                "justification": justification
            }
            
        except Exception as e:
            logger.debug(f"Error in AI reputation analysis: {e}")
            raise e
    
    def _dynamic_reputation_score(self, vendor_name: str, vendor_info: Dict) -> Tuple[float, str]:
        """Fully dynamic reputation scoring without hardcoded vendor names"""
        
        try:
            vendor_name_lower = str(vendor_name).lower()
            
            if any(pattern in vendor_name_lower for pattern in ["official", "direct", "manufacturer", "factory"]):
                score = 75.0
                reason = "Official/direct seller pattern - potentially authentic products"
            elif any(pattern in vendor_name_lower for pattern in ["express", "fast", "quick", "rapid", "speed"]):
                score = 70.0
                reason = "Fast service pattern - emphasis on delivery speed"
            elif any(pattern in vendor_name_lower for pattern in ["tech", "electronics", "digital", "computer", "gadget"]):
                score = 72.0
                reason = "Technology specialist pattern - focused expertise"
            elif any(pattern in vendor_name_lower for pattern in ["premium", "luxury", "elite", "pro", "professional"]):
                score = 74.0
                reason = "Premium positioning pattern - higher service standards"
            elif any(pattern in vendor_name_lower for pattern in ["discount", "deal", "cheap", "value", "budget"]):
                score = 62.0
                reason = "Value-focused pattern - price over service emphasis"
            elif any(pattern in vendor_name_lower for pattern in ["mart", "market", "store", "shop", "retail"]):
                score = 68.0
                reason = "General retail pattern - standard market positioning"
            elif any(pattern in vendor_name_lower for pattern in ["global", "international", "worldwide", "world"]):
                score = 66.0
                reason = "Global reach pattern - international presence"
            elif any(pattern in vendor_name_lower for pattern in ["local", "neighborhood", "community", "family"]):
                score = 69.0
                reason = "Local business pattern - community-focused service"
            else:
                data_quality = self._assess_vendor_data_quality(vendor_info)
                if data_quality == "high":
                    score = 70.0
                    reason = "Unknown vendor with comprehensive data - good information transparency"
                elif data_quality == "medium":
                    score = 65.0
                    reason = "Unknown vendor with moderate data - average transparency"
                else:
                    score = 60.0
                    reason = "Unknown vendor with limited data - basic information available"
            
            return score, reason
            
        except Exception as e:
            logger.error(f"❌ Error in dynamic reputation scoring: {e}")
            return 60.0, "Dynamic reputation scoring error"
    
    def _score_policies(self, vendor_info: Dict) -> Tuple[float, str]:
        """Score vendor based on return/refund policies - enhanced dynamic detection"""
        
        try:
            policies_info = str(vendor_info.get("policies", "")).lower()
            
            if any(phrase in policies_info for phrase in ["free returns", "free return shipping"]):
                if any(phrase in policies_info for phrase in ["30 day", "60 day", "90 day", "extended"]):
                    return 100.0, "Excellent return policy with free returns"
                else:
                    return 85.0, "Free returns available"
            elif any(phrase in policies_info for phrase in ["easy returns", "hassle-free", "simple returns"]):
                return 80.0, "Easy return process"
            elif any(phrase in policies_info for phrase in ["returns accepted", "return policy", "refund policy"]):
                if any(phrase in policies_info for phrase in ["restocking fee", "return shipping cost"]):
                    return 60.0, "Returns accepted with fees"
                else:
                    return 70.0, "Return policy available"
            elif any(phrase in policies_info for phrase in ["exchange only", "store credit", "no refund"]):
                return 45.0, "Limited return options"
            elif any(phrase in policies_info for phrase in ["no returns", "final sale", "all sales final"]):
                return 20.0, "No returns accepted"
            elif any(phrase in policies_info for phrase in ["warranty", "guarantee", "protection plan"]):
                return 75.0, "Product warranty/guarantee available"
            else:
                if policies_info.strip():
                    return 55.0, f"Policy: {policies_info[:50]}"
                else:
                    return 50.0, "Return policy not specified"
                    
        except Exception as e:
            logger.error(f"❌ Error in policies scoring: {e}")
            return 50.0, "Policies scoring error"
    
    def _format_offer_details(self, vendor_info: Dict) -> Dict[str, Any]:
        """Format vendor offer details with EXACT model matching and enhanced product-specific data"""
        
        try:
            prices = vendor_info.get("prices", [])
            ratings = vendor_info.get("ratings", [])
            categories = vendor_info.get("categories", set())
            
            valid_prices = [p for p in prices if isinstance(p, (int, float)) and p > 0]
            valid_ratings = [r for r in ratings if isinstance(r, (int, float)) and 0 <= r <= 5]
            
            detected_currency = vendor_info.get("currency", "INR")
            currency_symbol = vendor_info.get("currency_symbol", 
                "₹" if detected_currency == "INR" else 
                "$" if detected_currency == "USD" else 
                "£" if detected_currency == "GBP" else 
                "€" if detected_currency == "EUR" else 
                detected_currency)
            
            # UNIVERSAL SOLUTION: Smart price selection with EXACT model matching for ANY product
            listings = vendor_info.get("listings", [])
            exact_match_prices = []
            partial_match_prices = []
            accessory_prices = []
            
            # Get the search context - works for ANY product
            search_product = self.product_name.lower() if hasattr(self, 'product_name') else ""
            search_keywords = search_product.split() if search_product else []
            
            logger.info(f"🔍 UNIVERSAL product filtering. Search: '{search_product}'")
            logger.info(f"🔍 Search keywords: {search_keywords}")
            
            # Extract core product identifiers (brand, model, specs) - UNIVERSAL approach
            core_identifiers = self._extract_core_product_identifiers(search_keywords)
            logger.info(f"🔍 Core identifiers: {core_identifiers}")
            
            # Process each listing for EXACT vs PARTIAL vs ACCESSORY match
            for listing in listings:
                title = listing.get("title", "").lower()
                price = listing.get("price")
                
                if not price or not isinstance(price, (int, float)) or price <= 0:
                    continue
                
                # 1. UNIVERSAL ACCESSORY FILTERING (works for all product types)
                if self._is_accessory(title):
                    accessory_prices.append(price)
                    logger.debug(f"🔧 ACCESSORY filtered: {title[:50]}... - ₹{price}")
                    continue
                
                # 2. UNIVERSAL EXACT MATCH SCORING (works for any product)
                match_score = self._calculate_product_match_score(title, core_identifiers)
                
                if match_score >= 0.8:  # 80%+ match = EXACT match
                    exact_match_prices.append(price)
                    logger.info(f"✅ EXACT match ({match_score:.2f}): {title[:50]}... - ₹{price}")
                elif match_score >= 0.5:  # 50-79% match = PARTIAL match
                    partial_match_prices.append(price)
                    logger.warning(f"⚠️ PARTIAL match ({match_score:.2f}): {title[:50]}... - ₹{price}")
                else:  # <50% match = Different product
                    logger.debug(f"❌ LOW match ({match_score:.2f}): {title[:50]}... - ₹{price}")
            
            # UNIVERSAL PRICE SELECTION PRIORITY (works for any product)
            # 1. Prefer EXACT matches (80%+ similarity)
            if exact_match_prices:
                exact_vendor_price = min(exact_match_prices)
                logger.info(f"🎯 Selected EXACT match price: ₹{exact_vendor_price} from {len(exact_match_prices)} exact matches")
                price_source = "exact_match"
            
            # 2. Fallback to PARTIAL matches (50-79% similarity) 
            elif partial_match_prices:
                exact_vendor_price = min(partial_match_prices)
                logger.warning(f"⚠️ Selected PARTIAL match price: ₹{exact_vendor_price} (no exact matches found)")
                price_source = "partial_match"
            
            # 3. Final fallback to any valid price
            elif valid_prices:
                exact_vendor_price = min(valid_prices)
                logger.error(f"❌ Selected FALLBACK price: ₹{exact_vendor_price} (no good matches)")
                price_source = "fallback"
            
            else:
                exact_vendor_price = None
                price_source = "none"
                logger.error(f"❌ NO valid prices found for vendor - Product '{search_product}' not available")
                
                # Return "Not Available" response when no exact product is found
                return {
                    "vendor_name": vendor_info.get("vendor_name", "Unknown Vendor"),
                    "price": None,
                    "formatted_price": f"Not Available - '{self.product_name}' not found",
                    "price_range": None,
                    "currency": "INR",
                    "symbol": "₹",
                    "product_title": f"{self.product_name} - Not Available",
                    "product_image": None,
                    "product_url": vendor_info.get("url"),
                    "exact_matches": 0,
                    "partial_matches": 0, 
                    "accessories_filtered": len(accessory_prices),
                    "price_source": "not_available",
                    "availability": "Not Available",
                    "shipping": "N/A",
                    "policies": "N/A",
                    "url": str(vendor_info.get("source_url") or vendor_info.get("url", "Not available")),
                    "ratings": {"average": None, "count": 0, "range": None},
                    "categories": [],
                    "product_count": len(vendor_info.get("listings", [])),
                    "discovery_method": str(vendor_info.get("discovery_method", "web_scraping")),
                    "extraction_method": vendor_info.get("extraction_method", "static_parsing"),
                    "review_count": 0,
                    "avg_review_sentiment": 0.0,
                }
            
            # Get best match product from exact model matches if available
            best_match_product = None
            if listings:
                # Prefer exact matches
                if exact_match_prices:
                    exact_products = [l for l in listings if l.get("price") in exact_match_prices]
                    target_products = [p for p in exact_products if p.get("price") == exact_vendor_price]
                    best_match_product = target_products[0] if target_products else exact_products[0]
                else:
                    # Fallback to any product with selected price
                    target_products = [p for p in listings if p.get("price") == exact_vendor_price]
                    best_match_product = target_products[0] if target_products else listings[0]
            
            offer_details = {
                # CRITICAL: Exact vendor price (filtered for exact model)
                "price": exact_vendor_price,
                "formatted_price": f"{currency_symbol}{exact_vendor_price:,.0f}" if exact_vendor_price else "Price not available",
                
                # Enhanced price analysis
                "price_range": {
                    "min": min(exact_match_prices) if exact_match_prices else min(valid_prices) if valid_prices else None,
                    "max": max(exact_match_prices) if exact_match_prices else max(valid_prices) if valid_prices else None,
                    "avg": statistics.mean(exact_match_prices) if exact_match_prices else statistics.mean(valid_prices) if valid_prices else None
                } if (exact_match_prices or valid_prices) else None,
                
                "currency": detected_currency,
                "symbol": currency_symbol,
                
                # Product specifics for UI display
                "product_title": best_match_product.get("title") if best_match_product else None,
                "product_image": best_match_product.get("image_url") if best_match_product else None,
                "product_url": best_match_product.get("product_url") if best_match_product else vendor_info.get("url"),
                
                # Enhanced filtering analytics
                "exact_matches": len(exact_match_prices),
                "partial_matches": len(partial_match_prices),
                "accessories_filtered": len(accessory_prices),
                "price_source": price_source,
                
                # Vendor details
                "availability": str(vendor_info.get("availability", "Check availability")),
                "shipping": str(vendor_info.get("shipping_info", "Standard shipping")),
                "policies": str(vendor_info.get("policies", "Standard return policy")),
                "url": str(vendor_info.get("source_url") or vendor_info.get("url", "Not available")),
                
                # Rating information
                "ratings": {
                    "average": round(statistics.mean(valid_ratings), 1) if valid_ratings else None,
                    "count": len(valid_ratings),
                    "range": {"min": min(valid_ratings), "max": max(valid_ratings)} if valid_ratings else None
                },
                
                # Additional vendor metadata
                "categories": list(categories) if categories else [],
                "product_count": len(vendor_info.get("listings", [])),
                "discovery_method": str(vendor_info.get("discovery_method", "web_scraping")),
                "extraction_method": vendor_info.get("extraction_method", "static_parsing"),
                "review_count": vendor_info.get("review_count", 0),
                "avg_review_sentiment": round(vendor_info.get("avg_review_sentiment", 0.0), 2),
                
                # UI-specific data
                "vendor_logo": f"https://logo.clearbit.com/{vendor_info.get('url', '').replace('https://', '').replace('http://', '').split('/')[0]}" if vendor_info.get('url') else None,
                "vendor_domain": vendor_info.get('url', '').replace('https://', '').replace('http://', '').split('/')[0] if vendor_info.get('url') else None
            }
            
            return offer_details
            
        except Exception as e:
            logger.error(f"❌ Error formatting offer details: {e}")
            return {
                "price": None,
                "formatted_price": "Price not available",
                "currency": "INR",
                "symbol": "₹",
                "availability": "Unknown",
                "shipping": "Not specified",
                "policies": "Not specified",
                "url": "Not available",
                "product_count": 0
            }
    
    def _generate_dynamic_vendor_url(self, vendor_name: str) -> str:
        """Generate a likely vendor URL dynamically (best guess)"""
        
        try:
            clean_name = str(vendor_name).lower().replace(' ', '').replace('&', 'and')
            clean_name = ''.join(c for c in clean_name if c.isalnum())
            return f"https://www.{clean_name}.com"
            
        except Exception as e:
            logger.error(f"❌ Error generating vendor URL: {e}")
            return "https://www.unknown-vendor.com"
    
    def _assess_vendor_data_quality(self, vendor_info: Dict) -> str:
        """Assess the quality and completeness of vendor data"""
        
        try:
            score = 0
            max_score = 7
            
            if vendor_info.get("prices"):
                score += 1
            if vendor_info.get("ratings"):
                score += 1
            if vendor_info.get("availability"):
                score += 1
            if vendor_info.get("shipping_info"):
                score += 1
            if vendor_info.get("policies"):
                score += 1
            if vendor_info.get("url"):
                score += 1
            if len(vendor_info.get("listings", [])) > 1:
                score += 1
            
            quality_ratio = score / max_score
            if quality_ratio >= 0.7:
                return "high"
            elif quality_ratio >= 0.4:
                return "medium"
            else:
                return "low"
                
        except Exception as e:
            logger.error(f"❌ Error assessing data quality: {e}")
            return "unknown"

    async def _score_reputation_dynamically(self, vendor_name: str, vendor_info: Dict, analysis_data: Dict) -> Tuple[float, str]:
        """✅ NEW: A more dynamic and context-aware reputation scoring method."""

        try:
            # 1. Use AI-powered reputation analysis as a primary source
            try:
                ai_reputation = await self._ai_analyze_vendor_reputation(vendor_name, analysis_data)
                return ai_reputation["score"], ai_reputation["justification"]
            except Exception as e:
                logger.debug(f"AI reputation analysis failed for {vendor_name}: {e}. Falling back to heuristics.")

            # 2. Heuristic-based scoring when AI fails or for local relevance
            vendor_name_lower = vendor_name.lower()
            reputation_signals = {
                "positive": {
                    "keywords": ["official", "direct", "trusted", "certified", "premium", "pro", "specialist"],
                    "score": 85.0,
                    "reason": "Indicates an official or specialty store with a strong brand presence."
                },
                "neutral_good": {
                    "keywords": ["store", "mart", "market", "retail"],
                    "score": 70.0,
                    "reason": "Indicates a general retailer with standard market reputation."
                },
                "caution": {
                    "keywords": ["discount", "outlet", "wholesale", "bargain"],
                    "score": 60.0,
                    "reason": "May prioritize low prices over premium service or authenticity."
                }
            }

            # Check for strong signals first
            for signal_type, signal_data in reputation_signals.items():
                if any(k in vendor_name_lower for k in signal_data["keywords"]):
                    return signal_data["score"], signal_data["reason"]

            # 3. Last-resort scoring based on data quality
            data_quality = self._assess_vendor_data_quality(vendor_info)
            if data_quality == "high":
                return 75.0, "Strong data quality suggests a reputable and transparent vendor."
            elif data_quality == "medium":
                return 65.0, "Moderate data quality indicates a typical market presence."
            else:
                return 55.0, "Limited data quality for an unknown vendor. Proceed with caution."

        except Exception as e:
            logger.error(f"❌ Critical error in dynamic reputation scoring: {e}")
            return 50.0, "Reputation scoring failed due to an internal error."
    
    def _extract_core_product_identifiers(self, search_keywords: List[str]) -> Dict[str, List[str]]:
        """Extract core product identifiers from search keywords - UNIVERSAL for any product."""
        identifiers = {
            'brands': [],
            'models': [],
            'specifications': [],
            'colors': [],
            'sizes': []
        }
        
        # Common brands (can be extended for any product category)
        known_brands = [
            # Electronics brands
            'apple', 'samsung', 'lg', 'sony', 'panasonic', 'whirlpool', 'bosch', 'ifb',
            'godrej', 'haier', 'voltas', 'carrier', 'daikin', 'croma', 'mi', 'xiaomi',
            'realme', 'oppo', 'vivo', 'oneplus', 'nokia', 'motorola', 'huawei',
            # Fashion brands
            'nike', 'adidas', 'puma', 'reebok', 'under armour', 'new balance',
            'levi', 'tommy', 'calvin klein', 'h&m', 'zara', 'uniqlo',
            # Home brands
            'ikea', 'urban ladder', 'pepperfry', 'nilkamal', 'durian'
        ]
        
        # Model indicators (numbers, pro, max, plus, etc.)
        model_indicators = []
        spec_indicators = []
        color_indicators = []
        size_indicators = []
        
        for keyword in search_keywords:
            keyword_lower = keyword.lower()
            
            # Brand detection
            if keyword_lower in known_brands:
                identifiers['brands'].append(keyword_lower)
            
            # Model detection (contains numbers or model words)
            elif any(char.isdigit() for char in keyword) or keyword_lower in ['pro', 'max', 'plus', 'ultra', 'mini', 'lite']:
                identifiers['models'].append(keyword_lower)
            
            # Specification detection (storage, memory, size)
            elif any(spec in keyword_lower for spec in ['gb', 'tb', 'kg', 'l', 'inch', 'cm', 'ton', 'hp', 'watts', 'star']):
                identifiers['specifications'].append(keyword_lower)
            
            # Color detection
            elif keyword_lower in ['white', 'black', 'red', 'blue', 'green', 'yellow', 'pink', 'purple', 'gray', 'grey', 
                                 'silver', 'gold', 'titanium', 'rose', 'space', 'midnight', 'starlight', 'natural', 'desert']:
                identifiers['colors'].append(keyword_lower)
            
            # Size indicators
            elif keyword_lower in ['xs', 's', 'm', 'l', 'xl', 'xxl', 'small', 'medium', 'large', 'extra']:
                identifiers['sizes'].append(keyword_lower)
        
        return identifiers
    
    def _is_accessory(self, title: str) -> bool:
        """Universal accessory detection for any product category."""
        accessory_keywords = [
            # Phone/Electronics accessories
            'case', 'cover', 'screen protector', 'tempered glass', 'charger', 'cable', 'adapter',
            'stand', 'holder', 'mount', 'clip', 'pouch', 'grip', 'wireless charger', 'power bank',
            'headphone', 'earphone', 'speaker', 'dock', 'kit', 'protection', 'film',
            # Fashion accessories
            'belt', 'cap', 'hat', 'gloves', 'scarf', 'tie', 'socks', 'bag', 'wallet', 'watch strap',
            # Shoe accessories
            'shoe laces', 'shoe cleaner', 'insoles', 'shoe care', 'shoe horn',
            # Home accessories
            'cushion', 'pillow', 'mat', 'rug', 'curtain', 'blind'
        ]
        
        return any(accessory in title.lower() for accessory in accessory_keywords)
    
    def _calculate_product_match_score(self, title: str, core_identifiers: Dict[str, List[str]]) -> float:
        """Calculate how well a product title matches the searched product - UNIVERSAL scoring."""
        title_lower = title.lower()
        total_score = 0.0
        max_possible_score = 0.0
        
        # Brand matching (30% weight)
        brand_weight = 0.3
        max_possible_score += brand_weight
        if core_identifiers['brands']:
            brand_matches = sum(1 for brand in core_identifiers['brands'] if brand in title_lower)
            brand_score = min(brand_matches / len(core_identifiers['brands']), 1.0) * brand_weight
            total_score += brand_score
        
        # Model matching (35% weight) - Most important for exact products
        model_weight = 0.35
        max_possible_score += model_weight
        if core_identifiers['models']:
            model_matches = sum(1 for model in core_identifiers['models'] if model in title_lower)
            model_score = min(model_matches / len(core_identifiers['models']), 1.0) * model_weight
            total_score += model_score
        
        # Specification matching (20% weight)
        spec_weight = 0.2
        max_possible_score += spec_weight
        if core_identifiers['specifications']:
            spec_matches = sum(1 for spec in core_identifiers['specifications'] if spec in title_lower)
            spec_score = min(spec_matches / len(core_identifiers['specifications']), 1.0) * spec_weight
            total_score += spec_score
        
        # Color matching (10% weight)
        color_weight = 0.1
        max_possible_score += color_weight
        if core_identifiers['colors']:
            color_matches = sum(1 for color in core_identifiers['colors'] if color in title_lower)
            color_score = min(color_matches / len(core_identifiers['colors']), 1.0) * color_weight
            total_score += color_score
        
        # Size matching (5% weight)
        size_weight = 0.05
        max_possible_score += size_weight
        if core_identifiers['sizes']:
            size_matches = sum(1 for size in core_identifiers['sizes'] if size in title_lower)
            size_score = min(size_matches / len(core_identifiers['sizes']), 1.0) * size_weight
            total_score += size_score
        
        # Normalize score to 0-1 range
        final_score = total_score / max_possible_score if max_possible_score > 0 else 0.0
        
        return min(final_score, 1.0)  # Cap at 1.0

# Global enhanced ranking agent instance
ranking_agent = VendorRankingAgent()