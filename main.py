import os
from dotenv import load_dotenv

# Load env file
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from fastapi import FastAPI
from ps8.api.routes import router

app = FastAPI(
    title="AI for Industrial Knowledge Intelligence",
    description="Unified Asset & Operations Brain API (ET AI Hackathon 2026 - Problem Statement 8)",
    version="1.0.0"
)

# Include routes
app.include_router(router)

@app.get("/")
async def root():
    return {
        "message": "Welcome to the Unified Asset & Operations Brain API",
        "docs": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
