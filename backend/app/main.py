from fastapi import FastAPI
from app.auth import router as auth_router

app = FastAPI(
    title="Twiggy Genie API",
    description="Backend API for AI-powered food ordering",
    version="0.1.0"
)

app.include_router(auth_router)


@app.get("/")
def root():
    return {"message": "Welcome to Twiggy Genie"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}