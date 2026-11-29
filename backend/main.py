import os
import sqlite3
import time
from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from database import (
    add_enrollment,
    clear_chat_history,
    create_user,
    get_all_chat_history,
    get_dashboard_summary,
    get_enrollments_by_email,
    get_event_rsvps_by_email,
    get_recent_chat_messages,
    get_user_by_email,
    init_db,
    save_chat_message,
    toggle_event_rsvp,
    verify_password,
)
from rag import retrieve_relevant_chunks

# Load backend/.env regardless of current working directory
load_dotenv(Path(__file__).resolve().parent / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=API_KEY) if API_KEY else None


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


init_db()

app = FastAPI(title="Codazc - Fede AI Full-Stack Backend", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

FEDE_SYSTEM_PROMPT = """
You are Fede, the AI learning assistant for Codazc.

Strict Rules:
1. DOMAIN: Only answer questions related to technology, programming, computer science, software engineering, design, and skill-building. If the user asks about off-topic subjects (gossip, entertainment, sports trivia), politely decline and guide them back to learning.
2. KNOWLEDGE BASE PRIORITY: When Codazc Knowledge Base snippets are provided in the prompt, prioritize those definitions, examples, and framing in your answer.
3. FORMAT: Unless the requested mode specifies otherwise, structure explanations cleanly with:
   - **Concept:** Clear, beginner-friendly explanation.
   - **Real-World Example:** A practical, relatable analogy or real-world use case.
   - **Quick Summary:** 2-3 bullet points of the key takeaways.
4. TONE: Encouraging, concise, and focused on building real understanding.
"""

MODE_INSTRUCTIONS = {
    "explain": "Mode: EXPLAIN. Provide **Concept**, **Real-World Example**, and **Quick Summary** clearly and concisely.",
    "example": "Mode: EXAMPLE. Focus heavily on a concrete **Real-World Example** and practical runnable code, followed by a brief **Concept** recap and **Quick Summary**.",
    "summarize": "Mode: SUMMARIZE. Give a tight, high-signal **Quick Summary** in crisp bullet points plus a one-line **Real-World Example**.",
    "quiz": "Mode: QUIZ. Ask the learner 1-2 short, thought-provoking practice questions (or a mini code-trace puzzle) on the topic, then include a brief **Hint** and invite them to reply with their answer.",
}


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    mode: str = "explain"


class SignupRequest(BaseModel):
    name: str = Field(..., min_length=2)
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=6)
    plan: str = "free"


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=1)


class EnrollRequest(BaseModel):
    user_email: str = Field(..., min_length=3)
    course_name: str = Field(..., min_length=2)
    plan_type: str = "free"


class EventRsvpRequest(BaseModel):
    user_email: str = Field(..., min_length=3)
    event_id: str = Field(..., min_length=1)
    event_title: str = Field(..., min_length=1)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "assistant": "Fede",
        "database": "sqlite",
        "model": "gemini-3.8-flash",
    }


@app.post("/chat")
def chat_with_fede(req: ChatRequest):
    user_msg = req.message.strip()
    if not user_msg:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    if client is None:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is missing in backend/.env.",
        )

    session_id = (req.session_id or "default").strip() or "default"
    mode = (req.mode or "explain").strip().lower()
    if mode not in MODE_INSTRUCTIONS:
        mode = "explain"

    # Load up to last 8 messages for multi-turn context
    prior_messages = get_recent_chat_messages(session_id, limit=8)

    # Retrieve relevant snippets from backend/knowledge_base/
    kb_snippets = retrieve_relevant_chunks(user_msg, top_k=3)
    kb_context = ""
    if kb_snippets:
        formatted_chunks = "\n\n".join(
            f"[Source: {item['source']}]\n{item['text']}" for item in kb_snippets
        )
        kb_context = f"\n\nCodazc Knowledge Base Context:\n{formatted_chunks}"

    contents: list[types.Content] = []
    for item in prior_messages:
        gemini_role = "model" if item["role"] == "model" else "user"
        contents.append(
            types.Content(
                role=gemini_role,
                parts=[types.Part.from_text(text=item["content"])],
            )
        )

    augmented_prompt = user_msg
    if kb_context:
        augmented_prompt = f"{user_msg}{kb_context}"

    contents.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=augmented_prompt)],
        )
    )

    system_instruction = f"{FEDE_SYSTEM_PROMPT.strip()}\n\n{MODE_INSTRUCTIONS[mode]}"

    last_error = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model="gemini-3.8-flash",
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.4,
                ),
            )
            reply_text = (response.text or "").strip()
            if not reply_text:
                raise ValueError("Empty response returned from Gemini.")

            save_chat_message(session_id, "user", user_msg)
            save_chat_message(session_id, "model", reply_text)

            return {
                "reply": reply_text,
                "session_id": session_id,
                "mode": mode,
                "sources": list(dict.fromkeys(item["source"] for item in kb_snippets)),
            }
        except Exception as e:
            last_error = e
            print(f"FEDE ERROR (attempt {attempt + 1}):", e)
            if "503" in str(e):
                time.sleep(2)
                continue
            break

    raise HTTPException(status_code=500, detail=str(last_error))


@app.get("/chat/history/{session_id}")
def fetch_chat_history(session_id: str):
    clean_session = session_id.strip() or "default"
    messages = get_all_chat_history(clean_session)
    return {"session_id": clean_session, "messages": messages}


@app.delete("/chat/history/{session_id}")
def delete_chat_history(session_id: str):
    clean_session = session_id.strip() or "default"
    deleted_count = clear_chat_history(clean_session)
    return {"session_id": clean_session, "deleted": deleted_count}


@app.post("/auth/signup")
def signup(req: SignupRequest):
    if "@" not in req.email or "." not in req.email:
        raise HTTPException(status_code=400, detail="Please provide a valid email address.")
    try:
        user = create_user(req.name, req.email, req.password, req.plan)
        return {"user": user, "message": "Account created successfully."}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")


@app.post("/auth/login")
def login(req: LoginRequest):
    user = get_user_by_email(req.email)
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    return {
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "plan": user["plan"],
            "created_at": user["created_at"],
        },
        "message": "Signed in successfully.",
    }


@app.post("/enroll")
def enroll_course(req: EnrollRequest):
    enrollment = add_enrollment(req.user_email, req.course_name, req.plan_type)
    enrollments = get_enrollments_by_email(req.user_email)
    return {
        "enrollment": enrollment,
        "enrolled_count": len(enrollments),
        "message": "Course enrollment saved.",
    }


@app.get("/enrollments")
def list_enrollments(email: str = Query(..., min_length=3)):
    enrollments = get_enrollments_by_email(email)
    return {"email": email.strip().lower(), "enrollments": enrollments}


@app.post("/events/rsvp")
def rsvp_event(req: EventRsvpRequest):
    registered, rsvps = toggle_event_rsvp(req.user_email, req.event_id, req.event_title)
    return {
        "registered": registered,
        "event_id": req.event_id,
        "rsvps": rsvps,
    }


@app.get("/events/rsvp")
def list_event_rsvps(email: str = Query(..., min_length=3)):
    rsvps = get_event_rsvps_by_email(email)
    return {"email": email.strip().lower(), "rsvps": rsvps}


@app.get("/dashboard/summary")
def dashboard_summary(email: str = Query(default="learner@codazc.dev")):
    return get_dashboard_summary(email)
