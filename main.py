from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

import firebase_config  

# Routers
from auth import router as auth_router
from ai_image import router as ai_router
from chatbot import router as chatbot_router
from products import router as products_router
from orders import router as orders_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup -> run -> shutdown."""
    print("[OK] QuickFix Backend started successfully")
    print("[OK] Firebase connected")
    yield
    print("[--] QuickFix Backend shutting down")


# App
app = FastAPI(
    title="QuickFix Backend API",
    description=(
        "AI-Powered Electrical Socket Detection & E-Commerce Platform.\n\n"
        "Final Year Project - detects socket types from images using YOLOv8 "
        "and recommends matching products to buyers."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth_router)
app.include_router(ai_router)
app.include_router(chatbot_router)
app.include_router(products_router)
app.include_router(orders_router)

# Serve Static Files
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


@app.get("/", tags=["Root"])
def home():
    """Serve the frontend dashboard directly from the API."""
    return FileResponse("index.html")


@app.get("/health", tags=["Root"])
def health_check():
    return {"status": "healthy", "service": "quickfix-backend"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
