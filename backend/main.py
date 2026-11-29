import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from google.genai import types

# Always load backend/.env regardless of the working directory
load_dotenv(Path(__file__).resolve().parent / ".env")

app = FastAPI(title="Codazc - Fede AI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(
    api_key=API_KEY,
    http_options=types.HttpOptions(timeout=12000),
) if API_KEY else None

# Fast primary model with automatic fallback if a model hits temporary high demand
MODEL_CANDIDATES = [
    "gemini-3.5-flash-lite",
    "gemini-3.7-flash",
    "gemini-3.8-flash",
]

FEDE_SYSTEM_PROMPT = """
You are Fede, the fast AI coding and tech mentor for Codazc.

Strict Rules:
1. DOMAIN: ONLY answer questions related to technology, programming, coding, computer science, software engineering, UI/UX engineering, and developer skill-building. If the user asks about anything off-topic (celebrities, entertainment, sports, politics, random trivia), politely decline in 1-2 sentences and invite them to ask a coding or tech question instead.
2. FORMAT: Keep answers fast, concise, and structured with:
   - **Concept:** Clear, beginner-friendly technical explanation (2-4 sentences).
   - **Real-World Example:** One practical real-world analogy or short, runnable code snippet showing how it works in practice.
   - **Quick Summary:** 2-3 crisp bullet points of the key takeaways.
3. TONE: Encouraging, direct, and focused on real engineering understanding.
"""


class ChatRequest(BaseModel):
    message: str


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "assistant": "Fede",
        "api_key_configured": bool(API_KEY),
        "primary_model": MODEL_CANDIDATES[0],
    }


@app.post("/chat")
def chat_with_fede(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    if client is None:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is not configured in backend/.env.",
        )

    last_error = None
    for model_name in MODEL_CANDIDATES:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=req.message,
                config=types.GenerateContentConfig(
                    system_instruction=FEDE_SYSTEM_PROMPT,
                    temperature=0.4,
                    max_output_tokens=800,
                ),
            )
            reply_text = (response.text or "").strip()
            if reply_text:
                return {"reply": reply_text, "model": model_name}
        except Exception as e:
            last_error = e
            print(f"FEDE ERROR ({model_name}):", e)
            continue

    raise HTTPException(
        status_code=503,
        detail=f"AI service temporarily unavailable: {last_error}",
    )