from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.security import HTTPBearer
import uvicorn
import logging
import asyncio
import sys
from contextlib import asynccontextmanager

from app.core.config import settings
from app.api.routes import api_router
from app.db.database import engine, Base

# CRITICAL FIX: Set Windows event loop policy for Playwright compatibility
if sys.platform == 'win32':
    try:
        # Set Windows-compatible event loop policy for Playwright
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        print("✅ Windows Proactor Event Loop Policy set for FastAPI + Playwright compatibility")
    except Exception as e:
        print(f"⚠️ Could not set Windows event loop policy: {e}")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

security = HTTPBearer()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("🚀 Starting up the AI-Powered Product Analysis API...")
    
    try:
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        # List created tables
        table_names = list(Base.metadata.tables.keys())
        
        # Test database connection
        from app.db.database import SessionLocal
        db = SessionLocal()
        try:
            result = db.execute("SELECT 1").fetchone()
            
            # Check if tables exist
            for table_name in table_names:
                try:
                    count_result = db.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()
                except Exception as e:
                    logger.warning(f"⚠️ Could not query table '{table_name}': {e}")
                    
        except Exception as e:
            logger.error(f"❌ Database connection failed: {e}")
            raise
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"❌ Startup failed: {e}")
        raise
    
    logger.info("🎉 Application startup completed!")
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down the application...")
    logger.info("✅ Shutdown completed!")

app = FastAPI(
    title="AI-Powered Product Analysis & Vendor Recommendation Engine",
    description="A comprehensive product analysis system with multi-agent AI orchestration",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_HOSTS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Debug middleware to check Authorization headers
class AuthDebugMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Debug authorization header
        if request.url.path.startswith("/api/products/add"):
            auth_header = request.headers.get("authorization")
            print(f"🔍 DEBUG Middleware: Path: {request.url.path}")
            print(f"🔍 DEBUG Middleware: Authorization header: {auth_header}")
            print(f"🔍 DEBUG Middleware: All headers: {dict(request.headers)}")
        
        response: Response = await call_next(request)
        return response

app.add_middleware(AuthDebugMiddleware)

# Include API routes
app.include_router(api_router, prefix="/api")

@app.get("/")
async def root():
    return {"message": "AI-Powered Product Analysis API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="localhost",
        port=8000,
        reload=True
    )
