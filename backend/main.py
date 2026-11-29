from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Load environment variables from backend/.env (e.g., GEMINI_API_KEY)
load_dotenv()

app = FastAPI(
    title="Fede AI Assistant API",
    description="Backend service for Fede, the AI logic mentor for Codazc Platform.",
    version="0.1.0",
)

# Enable CORS so the frontend (local dev server or static files) can call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    """Verify that the Fede backend server is running."""
    return {"status": "ok", "assistant": "Fede"}
