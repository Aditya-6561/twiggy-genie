from fastapi import FastAPI

app = FastAPI(
    title="Twiggy Genie API",
    description="Backend API for AI-powered food ordering",
    version="0.1.0"
)


@app.get("/")
def root():
    return {"message": "Welcome to Twiggy Genie"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}