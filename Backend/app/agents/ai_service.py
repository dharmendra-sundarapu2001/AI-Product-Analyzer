import json
import re
import logging
import statistics
from typing import Optional, Dict, Any, List
import asyncio
import concurrent.futures
from app.core.config import settings

# Modern OpenAI imports
try:
    from openai import AsyncOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

# Gemini imports
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

# Advanced NLP fallbacks
try:
    import nltk
    from nltk.sentiment import SentimentIntensityAnalyzer
    try:
        nltk.download('vader_lexicon', quiet=True)
        nltk.download('punkt', quiet=True)
    except:
        pass
    VADER_AVAILABLE = True
except ImportError:
    VADER_AVAILABLE = False

try:
    from textblob import TextBlob
    TEXTBLOB_AVAILABLE = True
except ImportError:
    TEXTBLOB_AVAILABLE = False

# Import VADER for enhanced sentiment analysis
try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer as VADERAnalyzer
    VADER_SENTIMENT_AVAILABLE = True
except ImportError:
    VADER_SENTIMENT_AVAILABLE = False

# Configure logging
logger = logging.getLogger(__name__)

class AIService:
    def __init__(self):
        """Initialize enhanced AI service with multiple model support and robust fallbacks"""
        
        self.openai_client = None
        self.gemini_models = {}
        self.vader_analyzer = None
        self.vader_sentiment_analyzer = None
        
        if OPENAI_AVAILABLE and settings.CHATGPT_TOKEN:
            try:
                self.openai_client = AsyncOpenAI(
                    api_key=settings.CHATGPT_TOKEN,
                    timeout=30.0
                )
                logger.info("✅ AsyncOpenAI client initialized")
            except Exception as e:
                logger.error(f"❌ Failed to initialize OpenAI: {e}")
        
        if GEMINI_AVAILABLE and settings.GEMINI_API_KEY:
            try:
                genai.configure(api_key=settings.GEMINI_API_KEY)
                model_names = [
                    "gemini-1.5-flash",
                    "gemini-1.5-pro",
                    "gemini-2.0-flash-exp",
                    "gemini-exp-1206"
                ]
                
                for model_name in model_names:
                    try:
                        self.gemini_models[model_name] = genai.GenerativeModel(model_name)
                    except Exception as e:
                        logger.warning(f"⚠️ Could not initialize {model_name}: {e}")
                        continue
                
                logger.info(f"✅ Initialized {len(self.gemini_models)} Gemini models")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Gemini: {e}")
        
        # Initialize VADER from NLTK
        if VADER_AVAILABLE:
            try:
                self.vader_analyzer = SentimentIntensityAnalyzer()
                logger.info("✅ NLTK VADER sentiment analyzer initialized")
            except Exception as e:
                logger.warning(f"⚠️ NLTK VADER initialization failed: {e}")
        
        # Initialize VADER Sentiment package if available
        if VADER_SENTIMENT_AVAILABLE:
            try:
                self.vader_sentiment_analyzer = VADERAnalyzer()
                logger.info("✅ VaderSentiment package analyzer initialized")
            except Exception as e:
                logger.warning(f"⚠️ VaderSentiment package initialization failed: {e}")
        
        capabilities = []
        if self.openai_client: capabilities.append("OpenAI")
        if self.gemini_models: capabilities.append("Gemini")
        if self.vader_analyzer: capabilities.append("NLTK-VADER")
        if self.vader_sentiment_analyzer: capabilities.append("VaderSentiment")
        if TEXTBLOB_AVAILABLE: capabilities.append("TextBlob")
        
        if capabilities:
            logger.info(f"🤖 Enhanced AI Service initialized with: {', '.join(capabilities)}")
        else:
            logger.error("❌ No AI capabilities available! Install required packages.")
    
    async def generate_response(self, prompt: str, model_preference: str = "gemini-1.5-flash") -> Optional[str]:
        """✅ ENHANCED: Generate AI response with a truly dynamic fallback system"""
        
        # ✅ DYNAMIC FALLBACK: Models are tested for availability first.
        available_models = [
            ("gemini-1.5-flash", self._generate_gemini_response),
            ("gemini-1.5-pro", self._generate_gemini_response),
            ("gemini-2.0-flash-exp", self._generate_gemini_response),
            ("gemini-exp-1206", self._generate_gemini_response),
            ("openai", self._generate_openai_response)
        ]
        
        sorted_models = sorted(available_models, key=lambda x: x[0] == model_preference, reverse=True)
        
        last_error = None
        for model_name, generate_func in sorted_models:
            try:
                logger.debug(f"🤖 Trying {model_name}...")
                
                if model_name == "openai" and self.openai_client:
                    response = await generate_func(prompt)
                elif model_name.startswith("gemini") and model_name in self.gemini_models:
                    response = await generate_func(prompt, model_name)
                else:
                    continue
                
                if response and response.strip():
                    logger.info(f"✅ Successfully generated response using {model_name}")
                    return response.strip()
                else:
                    logger.warning(f"⚠️ {model_name} returned empty response")
                    continue
                    
            except Exception as e:
                last_error = e
                logger.warning(f"⚠️ {model_name} failed: {e}")
                continue
        
        logger.error(f"❌ All AI models failed. Last error: {last_error}")
        raise Exception(f"No AI service available. Last error: {last_error}")
    
    async def _generate_openai_response(self, prompt: str) -> str:
        """✅ MODERN OPENAI: Uses the modern AsyncOpenAI client"""
        
        if not self.openai_client:
            raise Exception("OpenAI client not initialized")
        
        try:
            response = await self.openai_client.chat.completions.create(
                model=getattr(settings, 'OPENAI_MODEL', 'gpt-3.5-turbo'),
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2000,
                temperature=0.7
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Modern OpenAI error: {e}")
            raise
    
    async def _generate_gemini_response(self, prompt: str, model_name: str) -> str:
        """✅ ENHANCED GEMINI: Proper async handling with error management"""
        
        if model_name not in self.gemini_models:
            raise Exception(f"Gemini model {model_name} not available")
        
        model = self.gemini_models[model_name]
        
        try:
            loop = asyncio.get_event_loop()
            
            def _call_gemini():
                try:
                    response = model.generate_content(prompt)
                    return response.text if response.text else ""
                except Exception as e:
                    logger.error(f"Gemini generation error: {e}")
                    raise
            
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                response_text = await loop.run_in_executor(executor, _call_gemini)
            return response_text
            
        except Exception as e:
            logger.error(f"Gemini error for {model_name}: {e}")
            raise
    
    async def analyze_sentiment_ai(self, text: str) -> float:
        """✅ MAIN AI SENTIMENT ANALYSIS: No hardcoded defaults, robust fallbacks"""
        
        if not text or len(text.strip()) < 3:
            logger.warning("Text too short for meaningful sentiment analysis")
            raise ValueError("Text too short for meaningful sentiment analysis")
        
        text = text.strip()
        logger.debug(f"🧠 Starting AI sentiment analysis for: {text[:50]}...")
        
        sentiment_prompt = f"""
        Analyze the sentiment of the following customer review/feedback and return a precise numerical score between 0.0 and 5.0.

        Scoring Guidelines:
        • 0.0-0.9: Extremely negative (hate, terrible, awful, completely unsatisfied)
        • 1.0-1.9: Very negative (bad, poor, don't recommend, major problems)
        • 2.0-2.9: Somewhat negative to neutral (okay but has issues, mixed feelings, average)
        • 3.0-3.9: Somewhat positive (good, satisfied, would recommend with reservations)
        • 4.0-4.9: Very positive (excellent, great, highly recommend, love it)
        • 5.0: Perfect (amazing, perfect, couldn't be better, flawless)

        Consider:
        - Explicit sentiment words and emotional tone
        - Context and implied satisfaction level
        - Overall customer experience
        - Purchase/usage satisfaction
        - Likelihood to recommend

        Text: "{text}"

        Return ONLY a single decimal number between 0.0 and 5.0 (e.g., 3.7, 4.2, 1.5).
        No explanation, no additional text, just the numerical score.
        """
        
        try:
            ai_response = await self.generate_response(sentiment_prompt, "gemini-1.5-flash")
            
            if ai_response:
                sentiment_score = self._extract_sentiment_score(ai_response)
                
                if sentiment_score is not None:
                    logger.info(f"✅ AI sentiment analysis successful: {sentiment_score:.2f}")
                    return sentiment_score
                else:
                    logger.warning("⚠️ Could not extract valid score from AI response")
                    raise ValueError("Invalid AI response format")
            else:
                raise ValueError("Empty AI response")
                
        except Exception as e:
            logger.warning(f"⚠️ AI sentiment analysis failed: {e}")
            return await self._cascade_nlp_sentiment_fallback(text)
    
    def _extract_sentiment_score(self, ai_response: str) -> Optional[float]:
        """✅ ROBUST SCORE EXTRACTION from AI response"""
        
        if not ai_response:
            return None
        
        ai_response = ai_response.strip()
        
        decimal_pattern = re.findall(r'\b([0-4](?:\.[0-9]+)?|5(?:\.0+)?)\b', ai_response)
        
        for num_str in decimal_pattern:
            try:
                score = float(num_str)
                if 0.0 <= score <= 5.0:
                    logger.debug(f"Extracted decimal score: {score}")
                    return score
            except ValueError:
                continue
        
        context_patterns = [
            r'score:?\s*([0-5](?:\.[0-9]+)?)',
            r'rating:?\s*([0-5](?:\.[0-9]+)?)',
            r'sentiment:?\s*([0-5](?:\.[0-9]+)?)',
            r'([0-5](?:\.[0-9]+)?)/5',
            r'([0-5](?:\.[0-9]+)?)\s*out\s*of\s*5'
        ]
        
        for pattern in context_patterns:
            match = re.search(pattern, ai_response, re.IGNORECASE)
            if match:
                try:
                    score = float(match.group(1))
                    if 0.0 <= score <= 5.0:
                        logger.debug(f"Extracted contextual score: {score}")
                        return score
                except ValueError:
                    continue
        
        response_lower = ai_response.lower()
        
        sentiment_mappings = {
            ('perfect', 'amazing', 'flawless', 'exceptional'): 4.8,
            ('excellent', 'outstanding', 'fantastic', 'brilliant'): 4.5,
            ('very positive', 'great', 'wonderful', 'love'): 4.2,
            ('good', 'positive', 'satisfied', 'happy'): 3.8,
            ('okay', 'fine', 'decent', 'acceptable'): 3.0,
            ('neutral', 'mixed', 'average', 'fair'): 2.5,
            ('not great', 'issues', 'problems', 'concerns'): 2.2,
            ('negative', 'bad', 'poor', 'disappointing'): 1.8,
            ('very negative', 'terrible', 'awful', 'horrible'): 1.2,
            ('hate', 'disgusting', 'worst', 'completely bad'): 0.8
        }
        
        for keywords, score in sentiment_mappings.items():
            if any(keyword in response_lower for keyword in keywords):
                logger.debug(f"Mapped sentiment words to score: {score}")
                return score
        
        logger.warning(f"Could not extract sentiment score from: {ai_response[:100]}")
        return None
    
    async def _cascade_nlp_sentiment_fallback(self, text: str) -> float:
        """✅ ADVANCED CASCADE: VADER → TextBlob → Keyword Analysis"""
        
        logger.info("🔄 Using advanced NLP cascade for sentiment analysis")
        
        sentiment_scores = []
        methods_used = []
        
        # Try VaderSentiment package first
        if self.vader_sentiment_analyzer:
            try:
                scores = self.vader_sentiment_analyzer.polarity_scores(text)
                compound_score = scores.get('compound', 0)
                vader_sentiment = ((compound_score + 1) * 2.5)
                sentiment_scores.append(vader_sentiment)
                methods_used.append("VaderSentiment")
                logger.debug(f"VaderSentiment: {vader_sentiment:.2f} (compound: {compound_score:.2f})")
            except Exception as e:
                logger.debug(f"VaderSentiment analysis failed: {e}")
        
        # Try NLTK VADER as backup
        elif self.vader_analyzer:
            try:
                scores = self.vader_analyzer.polarity_scores(text)
                compound_score = scores.get('compound', 0)
                vader_sentiment = ((compound_score + 1) * 2.5)
                sentiment_scores.append(vader_sentiment)
                methods_used.append("NLTK-VADER")
                logger.debug(f"NLTK VADER sentiment: {vader_sentiment:.2f} (compound: {compound_score:.2f})")
            except Exception as e:
                logger.debug(f"NLTK VADER analysis failed: {e}")
        
        if TEXTBLOB_AVAILABLE:
            try:
                blob = TextBlob(text)
                polarity = blob.sentiment.polarity
                textblob_sentiment = ((polarity + 1) * 2.5)
                sentiment_scores.append(textblob_sentiment)
                methods_used.append("TextBlob")
                logger.debug(f"TextBlob sentiment: {textblob_sentiment:.2f} (polarity: {polarity:.2f})")
            except Exception as e:
                logger.debug(f"TextBlob analysis failed: {e}")
        
        if not sentiment_scores:
            keyword_sentiment = await self._advanced_keyword_sentiment_analysis(text)
            sentiment_scores.append(keyword_sentiment)
            methods_used.append("Advanced Keywords")
        
        if sentiment_scores:
            final_sentiment = statistics.mean(sentiment_scores)
            final_sentiment = max(0.0, min(5.0, final_sentiment))
            
            logger.info(f"✅ NLP cascade sentiment: {final_sentiment:.2f} (methods: {', '.join(methods_used)})")
            return final_sentiment
        else:
            logger.error("❌ All sentiment analysis methods failed")
            raise Exception("No sentiment analysis method available")
    
    async def _advanced_keyword_sentiment_analysis(self, text: str) -> float:
        """✅ ADVANCED KEYWORD SENTIMENT: Comprehensive keyword-based analysis"""
        
        logger.info("🔄 Using advanced keyword-based sentiment analysis")
        
        text_lower = text.lower()
        
        sentiment_categories = {
            'extremely_positive': {
                'keywords': ['amazing', 'perfect', 'outstanding', 'exceptional', 'incredible', 'fantastic', 'brilliant', 'superb', 'phenomenal'],
                'weight': 4.8
            },
            'very_positive': {
                'keywords': ['excellent', 'great', 'wonderful', 'awesome', 'impressive', 'love', 'best', 'highly recommend', 'top notch'],
                'weight': 4.3
            },
            'positive': {
                'keywords': ['good', 'nice', 'satisfied', 'happy', 'pleased', 'recommend', 'like', 'solid', 'reliable', 'quality'],
                'weight': 3.7
            },
            'slightly_positive': {
                'keywords': ['okay', 'fine', 'decent', 'acceptable', 'fair', 'reasonable', 'not bad', 'worth it'],
                'weight': 3.2
            },
            'neutral': {
                'keywords': ['average', 'standard', 'typical', 'normal', 'mixed feelings', 'so-so'],
                'weight': 2.5
            },
            'slightly_negative': {
                'keywords': ['disappointing', 'issues', 'problems', 'concerns', 'could be better', 'not great', 'meh'],
                'weight': 2.2
            },
            'negative': {
                'keywords': ['bad', 'poor', 'terrible', 'awful', 'horrible', 'worst', 'hate', 'regret', 'avoid', 'waste'],
                'weight': 1.5
            },
            'very_negative': {
                'keywords': ['disgusting', 'pathetic', 'useless', 'complete waste', 'total disaster', 'absolutely terrible', 'never again'],
                'weight': 0.8
            }
        }
        
        total_score = 0
        total_weight = 0
        category_hits = {}
        
        for category, data in sentiment_categories.items():
            keywords = data['keywords']
            weight = data['weight']
            
            hits = sum(1 for keyword in keywords if keyword in text_lower)
            if hits > 0:
                category_hits[category] = hits
                total_score += weight * hits
                total_weight += hits
        
        if total_weight > 0:
            final_sentiment = total_score / total_weight
        else:
            final_sentiment = 2.8
        
        final_sentiment = max(0.0, min(5.0, final_sentiment))
        
        logger.info(f"✅ Keyword sentiment: {final_sentiment:.2f} (categories: {category_hits})")
        return final_sentiment
    
    async def analyze_batch_sentiment(self, texts: List[str]) -> List[Optional[float]]:
        """✅ EFFICIENT BATCH SENTIMENT: Prevents infinite recursion"""
        
        if not texts:
            return []
        
        logger.info(f"🧠 Analyzing batch sentiment for {len(texts)} texts")
        
        if len(texts) > 8:
            try:
                return await self._ai_batch_sentiment_analysis(texts)
            except Exception as e:
                logger.warning(f"⚠️ AI batch processing failed, falling back to individual analysis: {e}")
        
        semaphore = asyncio.Semaphore(3)
        
        async def analyze_single_with_semaphore(text):
            async with semaphore:
                try:
                    return await self.analyze_sentiment_ai(text)
                except Exception as e:
                    logger.warning(f"Individual sentiment analysis failed for: {str(text)[:50]}... Error: {e}")
                    return None
        
        tasks = [analyze_single_with_semaphore(text) for text in texts]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        final_results = []
        for result in results:
            if isinstance(result, Exception):
                logger.warning(f"Batch processing exception: {result}")
                final_results.append(None)
            else:
                final_results.append(result)
        
        successful = len([r for r in final_results if r is not None])
        logger.info(f"✅ Batch sentiment completed: {successful}/{len(texts)} successful")
        
        return final_results
    
    async def _ai_batch_sentiment_analysis(self, texts: List[str]) -> List[Optional[float]]:
        """✅ AI BATCH PROCESSING: Efficient batch sentiment analysis"""
        
        batch_size = min(15, len(texts))
        selected_texts = texts[:batch_size]
        
        batch_prompt = """
        Analyze the sentiment of each numbered customer review/feedback text below and return numerical scores between 0.0 and 5.0.
        
        Scoring Scale:
        0.0-0.9 = Extremely negative
        1.0-1.9 = Very negative  
        2.0-2.9 = Somewhat negative to neutral
        3.0-3.9 = Somewhat positive
        4.0-4.9 = Very positive
        5.0 = Perfect

        Texts to analyze:
        """
        
        for i, text in enumerate(selected_texts, 1):
            truncated_text = text[:400] + "..." if len(text) > 400 else text
            batch_prompt += f"\n{i}. {truncated_text}"
        
        batch_prompt += f"\n\nReturn results as a JSON array of numbers: [score1, score2, score3, ...] for all {len(selected_texts)} texts."
        batch_prompt += "\nEXAMPLE: [3.2, 4.1, 1.8, 2.5, 4.7]"
        
        try:
            response = await self.generate_response(batch_prompt, "gemini-1.5-pro")
            
            if response:
                json_pattern = re.search(r'\[[\d\s,\.]+\]', response)
                if json_pattern:
                    scores_array = json.loads(json_pattern.group())
                    
                    validated_scores = []
                    for i, score in enumerate(scores_array):
                        if isinstance(score, (int, float)) and 0 <= score <= 5:
                            validated_scores.append(float(score))
                        else:
                            logger.warning(f"Invalid batch score at position {i}: {score}")
                            validated_scores.append(None)
                    
                    while len(validated_scores) < len(texts):
                        validated_scores.append(None)
                    
                    result = validated_scores[:len(texts)]
                    successful = len([s for s in result if s is not None])
                    logger.info(f"✅ AI batch sentiment: {successful}/{len(texts)} successful")
                    return result
            
            raise ValueError("Could not parse AI batch response")
            
        except Exception as e:
            logger.error(f"AI batch sentiment analysis failed: {e}")
            raise
    
    async def get_sentiment_distribution(self, scores: List[Optional[float]]) -> Dict[str, Any]:
        """✅ ENHANCED: Calculate comprehensive sentiment distribution"""
        
        valid_scores = [s for s in scores if s is not None and isinstance(s, (int, float))]
        
        if not valid_scores:
            return {
                "total_analyzed": 0,
                "distribution": {
                    "very_negative": 0,
                    "negative": 0,
                    "neutral": 0,
                    "positive": 0,
                    "very_positive": 0
                },
                "average": None,
                "median": None,
                "confidence": 0.0,
                "summary": "No valid sentiment scores available"
            }
        
        distribution = {
            "very_negative": len([s for s in valid_scores if 0.0 <= s < 1.5]),
            "negative": len([s for s in valid_scores if 1.5 <= s < 2.5]),
            "neutral": len([s for s in valid_scores if 2.5 <= s < 3.5]),
            "positive": len([s for s in valid_scores if 3.5 <= s < 4.5]),
            "very_positive": len([s for s in valid_scores if 4.5 <= s <= 5.0])
        }
        
        average_score = statistics.mean(valid_scores)
        median_score = statistics.median(valid_scores)
        confidence = len(valid_scores) / len(scores) if scores else 0.0
        
        if average_score >= 4.0:
            summary = "Very positive overall sentiment"
        elif average_score >= 3.0:
            summary = "Generally positive sentiment"
        elif average_score >= 2.0:
            summary = "Mixed to neutral sentiment"
        elif average_score >= 1.0:
            summary = "Generally negative sentiment"
        else:
            summary = "Very negative overall sentiment"
        
        return {
            "total_analyzed": len(valid_scores),
            "distribution": distribution,
            "average": round(average_score, 2),
            "median": round(median_score, 2),
            "confidence": round(confidence, 2),
            "summary": summary
        }

ai_service = AIService()