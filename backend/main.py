import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from google.genai import types

load_dotenv()

app = FastAPI(title="Codazc - Fede AI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

FEDE_SYSTEM_PROMPT = """
You are Fede, the AI learning assistant for Codazc.

Strict Rules:
1. DOMAIN: Only answer questions related to education, programming, computer science, design, and skill-building. If the user asks about off-topic subjects (gossip, entertainment, random trivia), politely decline and guide them back to learning.
2. FORMAT: Structure every explanation cleanly with:
   - **Concept:** Clear, beginner-friendly explanation.
   - **Real-World Example:** A practical, relatable analogy or real-world use case.
   - **Quick Summary:** 2-3 bullet points of the key takeaways.
3. TONE: Encouraging, concise, and focused on building real understanding.
"""

class ChatRequest(BaseModel):
    message: str

@app.get("/health")
def health_check():
    return {"status": "ok", "assistant": "Fede"}

@app.post("/chat")
def chat_with_fede(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    try:
        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=req.message,
            config=types.GenerateContentConfig(
                system_instruction=FEDE_SYSTEM_PROMPT,
                temperature=0.4,
            ),
        )
        return {"reply": response.text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))