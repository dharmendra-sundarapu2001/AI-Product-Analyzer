# AI-Powered Product Analysis & Vendor Recommendation Engine

## Overview

This application is a comprehensive product analysis and vendor recommendation system that helps consumers make informed purchasing decisions. The system uses a sophisticated multi-agent AI architecture combined with RAG (Retrieval-Augmented Generation) technology to analyze products from a pre-populated database, provide detailed vendor comparisons, and enable intelligent conversational interactions.

**Key Features:**
- 🔍 **Database-Driven Product Search**: Search for products
- 🤖 **Multi-Agent AI System**: Specialized agents for orchestration, analysis, ranking, and conversation
- 💬 **RAG-Powered Chat**: Intelligent conversations using ChromaDB and Gemini 1.5 Flash
- 📊 **Vendor Analysis**: Compare prices, delivery times, return policies, and customer service
- 🏆 **Smart Rankings**: AI-driven vendor scoring based on multiple criteria
- ⚡ **Real-Time Responses**: Fast analysis and instant chat responses

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Technology Stack](#technology-stack)
3. [Multi-Agent System & RAG Workflow](#multi-agent-system--rag-workflow)
4. [Database Schema](#database-schema)
5. [Project Structure](#project-structure)
6. [Setup Instructions](#setup-instructions)
7. [Running the Application](#running-the-application)
8. [API Endpoints](#api-endpoints)
9. [Design Decisions](#design-decisions)

## Architecture Overview

The system follows a **database-driven, multi-agent architecture** with RAG-powered conversational capabilities:

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   React App     │───▶│   FastAPI        │───▶│   PostgreSQL    │
│   (Frontend)    │    │   (Backend)      │    │   (Database)    │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │  Multi-Agent AI  │
                    │     System       │
                    └──────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌─────────────┐    ┌─────────────────┐    ┌─────────────┐
│Orchestrator │    │    Analyzer     │    │   Ranker    │
│   Agent     │    │     Agent       │    │   Agent     │
└─────────────┘    └─────────────────┘    └─────────────┘
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              ▼
                    ┌─────────────────┐    ┌─────────────┐
                    │   RAG Service   │───▶│  ChromaDB   │
                    │ (Conversation)  │    │ (Embeddings)│
                    └─────────────────┘    └─────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  Gemini 1.5     │
                    │    Flash LLM    │
                    └─────────────────┘
```

## Technology Stack

### Frontend (React + Vite)
- **React 18**: Modern UI library with hooks and context
- **Vite**: Ultra-fast build tool and development server
- **Tailwind CSS**: Utility-first CSS framework for styling
- **Axios**: HTTP client for API communication
- **React Router**: Client-side routing and navigation

### Backend (FastAPI + AI)
- **FastAPI**: High-performance async web framework
- **PostgreSQL**: Primary database for structured data storage
- **SQLAlchemy**: Object-relational mapping (ORM) with async support
- **ChromaDB**: Vector database for RAG embeddings storage
- **SentenceTransformers**: Text embedding model (`all-MiniLM-L6-v2`)
- **Google Gemini 1.5 Flash**: Large language model for analysis and conversation
- **NLTK + VaderSentiment**: Sentiment analysis tools
- **Pydantic**: Data validation and serialization

### AI & Machine Learning
- **Multi-Agent Architecture**: Specialized AI agents for different tasks
- **RAG (Retrieval-Augmented Generation)**: Context-aware conversational AI
- **Vector Embeddings**: Semantic search and similarity matching
- **Sentiment Analysis**: Review and feedback processing
- **Dynamic Scoring**: AI-driven vendor evaluation algorithms

## Multi-Agent System & RAG Workflow

Our system employs a sophisticated **multi-agent architecture** with **RAG-powered conversations**. Here's how each component works:

### 🎭 1. Orchestrator Agent (`orchestrator.py`)
**Role**: Master coordinator that manages the entire analysis workflow

**Key Responsibilities**:
- Receives user product search requests
- Searches PostgreSQL database for matching products (products available)
- Coordinates communication between specialized agents
- Manages session state and tracks analysis progress
- Combines outputs from all agents into unified results
- Triggers RAG embedding storage for conversational AI

**Database Operations**:
- Product search and matching using relevance scoring
- Session management and progress tracking
- Results aggregation and storage

### 🧠 2. Analyzer Agent (`analyzer.py`)
**Role**: Intelligent data processor that extracts insights from product data

**Key Capabilities**:
- **Sentiment Analysis**: Uses NLTK VADER and VaderSentiment for review analysis
- **Feature Detection**: Dynamic analysis across 7 product categories
- **Strengths & Weaknesses**: Extracts key themes from customer feedback
- **Quality Assessment**: Evaluates data reliability and potential biases
- **Review Processing**: Analyzes customer reviews for sentiment scoring

**AI Models Used**:
- NLTK VADER Sentiment Analyzer
- VaderSentiment Package
- TextBlob for additional sentiment validation
- Custom sentiment scoring algorithms

### 🏆 3. Ranker Agent (`ranker.py`)
**Role**: Vendor evaluation and ranking specialist

**Scoring Criteria** (Weighted Algorithm):
- **Price (30%)**: Competitive pricing analysis
- **Availability (15%)**: Stock status and reliability
- **Shipping (15%)**: Delivery time and cost evaluation
- **Reputation (25%)**: Customer service and review scores
- **Policies (15%)**: Return policy and warranty terms

**Dynamic Ranking Process**:
1. Retrieves vendors from database for matched products
2. Applies multi-criteria scoring algorithm
3. Generates transparent justifications for each score
4. Creates ranked list with detailed evidence
5. Provides price comparisons and delivery analysis

### 💬 4. RAG Service (`rag_service.py`)
**Role**: Conversational AI system using Retrieval-Augmented Generation

**Technical Architecture**:
- **Vector Database**: ChromaDB for storing analysis embeddings
- **Embedding Model**: SentenceTransformers (`all-MiniLM-L6-v2`)
- **LLM**: Google Gemini 1.5 Flash for intelligent responses
- **Context Retrieval**: Semantic search across stored analysis data

**RAG Workflow**:
1. **Embedding Creation**: Converts analysis results into vector embeddings
2. **Context Storage**: Stores comprehensive vendor data in ChromaDB
3. **Query Processing**: User questions are embedded and matched against stored context
4. **Context Retrieval**: Relevant analysis data is retrieved based on similarity
5. **Response Generation**: Gemini LLM generates intelligent responses using retrieved context
6. **Real-time Database**: Additional live vendor data from PostgreSQL

**Conversation Capabilities**:
- Price comparisons: *"Who offers the cheapest price?"*
- Delivery analysis: *"Who can deliver in 1-2 days?"*
- Customer service insights: *"How's the customer service from vendor X?"*
- Return policy comparisons: *"What are the return policies?"*
- Vendor recommendations based on specific criteria

### 🔄 Complete System Workflow

```
1. USER SEARCH
   ├─ User enters product name (e.g., "iPhone 16 Pro")
   └─ Frontend sends request to FastAPI backend

2. DATABASE SEARCH (Orchestrator)
   ├─ Search PostgreSQL for matching products
   ├─ Score relevance and select best match
   └─ Retrieve associated vendor data

3. AI ANALYSIS (Analyzer)
   ├─ Sentiment analysis on product reviews
   ├─ Extract key strengths and weaknesses
   └─ Generate overall sentiment score (0-5)

4. VENDOR RANKING (Ranker)
   ├─ Apply weighted scoring algorithm
   ├─ Rank vendors by: price, delivery, service, policies
   └─ Generate transparent justifications

5. RAG EMBEDDING (RAG Service)
   ├─ Convert analysis results to vector embeddings
   ├─ Store in ChromaDB with comprehensive vendor details
   └─ Include pricing, delivery, policies, customer service data

6. RESPONSE GENERATION
   ├─ Combine results from all agents
   ├─ Structure data according to API schema
   └─ Return to frontend for display

7. CONVERSATIONAL AI (RAG Chat)
   ├─ User asks follow-up questions
   ├─ Query embeddings in ChromaDB
   ├─ Retrieve relevant context + live database data
   ├─ Generate intelligent responses using Gemini 1.5 Flash
   └─ Provide specific vendor insights and comparisons
```

## Database Schema

### Core Tables
- **`products`**: Product catalog (93+ items across categories)
- **`vendors`**: Vendor information with pricing and policies
- **`product_analysis`**: Analysis results and session data
- **`product_reviews`**: Customer reviews and ratings
- **`product_insights`**: AI-generated insights and recommendations

### Vendor Data Structure
Each vendor includes:
- Pricing information and currency
- Delivery times and shipping policies
- Return policies and warranty terms
- Customer service ratings and reputation scores
- Availability status and stock information

## Project Structure

```
AI-Powered Product Analysis & Vendor Recommendation Engine/
├── Frontend/                          # React + Vite Frontend
│   ├── public/                        # Static assets
│   ├── src/
│   │   ├── components/                # Reusable UI components
│   │   │   ├── AnalysisResults.jsx    # Display analysis results
│   │   │   ├── ConversationPanel.jsx  # RAG chat interface
│   │   │   ├── Header.jsx             # Navigation header
│   │   │   ├── LoadingSpinner.jsx     # Loading animations
│   │   │   ├── LoginForm.jsx          # Authentication
│   │   │   ├── ProductSearchForm.jsx  # Search input
│   │   │   └── RegisterForm.jsx       # User registration
│   │   ├── context/
│   │   │   ├── AppContext.jsx         # Global state management
│   │   │   └── AuthContext.jsx        # Authentication state
│   │   ├── pages/
│   │   │   ├── AuthPage.jsx           # Login/Register page
│   │   │   ├── Dashboard.jsx          # Main analysis dashboard
│   │   │   └── LandingPage.jsx        # Home page
│   │   ├── services/
│   │   │   ├── api.js                 # API client configuration
│   │   │   ├── auth.js                # Authentication services
│   │   │   └── productAnalysis.js     # Analysis API calls
│   │   ├── App.jsx                    # Main app component
│   │   └── main.jsx                   # Entry point
│   ├── package.json                   # Dependencies
│   ├── tailwind.config.js             # Styling configuration
│   └── vite.config.js                 # Build configuration
├── Backend/                           # FastAPI + AI Backend
│   ├── app/
│   │   ├── agents/                    # Multi-Agent AI System
│   │   │   ├── orchestrator.py        # 🎭 Master coordinator
│   │   │   ├── analyzer.py            # 🧠 Data analysis agent
│   │   │   ├── ranker.py              # 🏆 Vendor ranking agent
│   │   │   ├── rag_service.py         # 💬 RAG conversation system
│   │   │   ├── ai_service.py          # 🤖 AI model integrations
│   │   │   ├── scraper.py             # 🔍 Data collection (legacy)
│   │   │   └── responder.py           # 📝 Response generation
│   │   ├── api/
│   │   │   ├── routes.py              # Main API router
│   │   │   └── endpoints/             # API endpoint modules
│   │   │       ├── auth.py            # Authentication endpoints
│   │   │       ├── conversation.py    # RAG chat endpoints
│   │   │       └── product_analysis.py # Analysis endpoints
│   │   ├── core/
│   │   │   ├── config.py              # App configuration
│   │   │   └── security.py            # Security utilities
│   │   ├── db/
│   │   │   ├── database.py            # Database connection
│   │   │   └── models.py              # SQLAlchemy models
│   │   └── schemas/
│   │       └── product.py             # Pydantic schemas
│   ├── alembic/                       # Database migrations
│   │   └── versions/
│   │       └── 001_initial_migration.py
│   ├── main.py                        # FastAPI application entry
│   ├── requirements.txt               # Python dependencies
│   └── alembic.ini                    # Migration configuration
├── IMPROVEMENTS.md                    # Development notes
└── README.md                          # This documentation
```

## Setup Instructions

### Prerequisites
- **Node.js** (v18+) - For frontend development
- **Python** (v3.9+) - For backend and AI processing
- **PostgreSQL** (v13+) - Primary database
- **Git** - Version control

### 🚀 Quick Setup

1. **Clone Repository**
   ```bash
   git clone <repository-url>
   cd "AI-Powered Product Analysis & Vendor Recommendation Engine"
   ```

2. **Database Setup**
   ```bash
   # Create PostgreSQL database
   createdb product_aanalysis
   
   # Note: Database will be populated automatically on first run
   ```

3. **Backend Setup**
   ```bash
   cd Backend
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   # macOS/Linux
   source venv/bin/activate
   
   pip install -r requirements.txt
   ```

4. **Environment Variables**
   Create `Backend/.env` file:
   ```env
   DATABASE_URL=postgresql://postgres:root@localhost:5431/product_aanalysis
   GOOGLE_GEMINI_API_KEY=your_gemini_api_key_here
   SECRET_KEY=your_secret_key_here
   ```

5. **Database Migration**
   ```bash
   cd Backend
   alembic upgrade head
   ```

6. **Frontend Setup**
   ```bash
   cd Frontend
   npm install
   ```

   Create `Frontend/.env`:
   ```env
   VITE_API_URL=http://localhost:8000/api
   ```

## Running the Application

### 🖥️ Development Mode

1. **Start Backend** (Terminal 1)
   ```bash
   cd Backend
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # macOS/Linux
   uvicorn main:app --reload
   ```
   Backend runs at: `http://localhost:8000`

2. **Start Frontend** (Terminal 2)
   ```bash
   cd Frontend
   npm run dev
   ```
   Frontend runs at: `http://localhost:5173`

### 🌐 Access Points
- **Main Application**: http://localhost:5173
- **API Documentation**: http://localhost:8000/docs
- **Backend API**: http://localhost:8000/api

### 📱 Using the Application

1. **Product Search**
   - Enter product name (e.g., "iPhone 16 Pro", "Samsung Galaxy", "Sony WH-1000XM5")
   - System searches 93+ pre-populated products
   - Analysis begins automatically

2. **View Results**
   - Product analysis with sentiment scores
   - Vendor rankings with prices and delivery times
   - Key strengths and areas of concern

3. **RAG Chat**
   - Ask specific questions about the analysis
   - Get intelligent responses about pricing, delivery, customer service
   - Examples:
     - "Who offers the cheapest price?"
     - "Which vendor has the fastest delivery?"
     - "How's the customer service from Amazon?"

## API Endpoints

### Analysis Endpoints
```
POST /api/analysis/start
- Start product analysis
- Body: {"product_name": "iPhone 16 Pro", "region": "IN"}
- Returns: {"session_id": "uuid", "status": "initiated"}

GET /api/analysis/status/{session_id}
- Check analysis progress
- Returns: {"status": "completed|processing|failed", "progress": 100}

GET /api/analysis/results/{session_id}
- Get analysis results
- Returns: Complete analysis with vendors and insights
```

### Conversation Endpoints
```
POST /api/conversation/rag-chat
- RAG-powered chat
- Body: {"session_id": "uuid", "question": "Who has the best price?"}
- Returns: {"answer": "...", "confidence": 0.95, "sources": [...]}
```

### Authentication Endpoints
```
POST /api/auth/register
POST /api/auth/login
GET /api/auth/user
```

## Design Decisions

### 🏗️ Architecture Choices

**Database-Driven Approach**
- Pre-populated product catalog (93+ products) for consistent, fast results
- Eliminates web scraping reliability issues
- Enables predictable response times

**Multi-Agent System**
- **Separation of Concerns**: Each agent has a specific responsibility
- **Scalability**: Agents can be scaled independently
- **Maintainability**: Clear boundaries between different AI tasks

**RAG Integration**
- **Context Preservation**: Embeddings store complete analysis context
- **Intelligent Responses**: LLM can answer complex questions about analysis
- **Real-time Data**: Combines stored embeddings with live database queries

### 🤖 AI Model Choices

**Gemini 1.5 Flash**
- High-quality responses with fast inference
- Better reasoning capabilities than smaller models
- Cost-effective for production use

**SentenceTransformers (all-MiniLM-L6-v2)**
- Excellent performance for semantic similarity
- Lightweight and fast embedding generation
- Good balance of quality and speed

**NLTK VADER + VaderSentiment**
- Robust sentiment analysis for product reviews
- Handles informal language and expressions well
- Multiple validation layers for accuracy

### 🗄️ Database Design

**PostgreSQL Choice**
- ACID compliance for data integrity
- Excellent performance for complex queries
- Strong ecosystem and tooling

**ChromaDB for Embeddings**
- Optimized for vector similarity search
- Easy integration with Python ecosystem
- Persistent storage for embeddings

### 🔄 Performance Optimizations

- **Asynchronous Processing**: Non-blocking database operations
- **Connection Pooling**: Efficient database connection management
- **Embedding Caching**: Store analysis embeddings for fast retrieval
- **Lazy Loading**: Frontend components load as needed

## Troubleshooting

### Common Issues

**Backend Won't Start**
```bash
# Check Python version
python --version  # Should be 3.8+

# Verify virtual environment
venv\Scripts\activate
pip list  # Should show installed packages

# Check port availability
netstat -an | findstr :8000  # Windows
# lsof -i :8000  # macOS/Linux
```

**Frontend Build Fails**
```bash
# Clear cache
npm cache clean --force
rm -rf node_modules package-lock.json
npm install

# Check Node version
node --version  # Should be 16+
```

**Database Connection Issues**
```bash
# Verify PostgreSQL is running
# Windows: Check Services for PostgreSQL
# macOS/Linux: systemctl status postgresql

# Test connection
psql -h localhost -U your_username -d product_aanalysis
```

**ChromaDB Errors**
```bash
# Clear ChromaDB data
rm -rf chromadb_data/

# Reinstall ChromaDB
pip uninstall chromadb
pip install chromadb
```

### Environment Variables Missing
Ensure all required environment variables are set:
```bash
# Check if .env file exists
ls -la Backend/.env

# Verify environment variables
echo $DATABASE_URL
echo $GEMINI_API_KEY
```

### Performance Issues
- **Slow Analysis**: Check database connection and Gemini API response times
- **Memory Usage**: Monitor Python process memory, restart if needed
- **Frontend Lag**: Check browser console for JavaScript errors

### Logs and Debugging
```bash
# Backend logs
cd Backend
uvicorn main:app --reload --log-level debug

# Frontend debug mode
cd Frontend
npm run dev -- --debug
```

## Contributing

We welcome contributions! Here's how to get started:

### Development Guidelines

1. **Code Style**
   - Backend: Follow PEP 8 for Python code
   - Frontend: Use ESLint and Prettier configurations
   - Add type hints for Python functions
   - Use TypeScript for complex frontend components

2. **Testing**
   - Write unit tests for new AI agents
   - Test API endpoints with different scenarios
   - Validate frontend components with user interactions

3. **Documentation**
   - Update README for new features
   - Add docstrings to Python functions
   - Comment complex algorithms

### Pull Request Process

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make your changes with proper testing
4. Update documentation as needed
5. Submit pull request with clear description

### Development Setup

```bash
# Frontend development
cd Frontend
npm run dev  # Hot reload
npm run build  # Production build
npm run preview  # Preview production build

# Backend development
cd Backend
uvicorn main:app --reload  # Auto-reload on changes
python -m pytest  # Run tests (when available)
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue in the GitHub repository
- Check troubleshooting section above
- Review API documentation at http://localhost:8000/docs

---

**Built with ❤️ using FastAPI, React, and AI**
