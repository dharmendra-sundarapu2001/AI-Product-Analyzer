from fastapi import APIRouter
from app.api.endpoints import product_analysis, conversation, auth, product_management

api_router = APIRouter()

api_router.include_router(
    auth.router, 
    prefix="/auth", 
    tags=["Authentication"]
)

api_router.include_router(
    product_analysis.router, 
    prefix="/analysis", 
    tags=["Product Analysis"]
)

api_router.include_router(
    conversation.router, 
    prefix="/conversation", 
    tags=["Conversation"]
)

api_router.include_router(
    product_management.router, 
    tags=["Product Management"]
)
