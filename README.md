# Codazc Platform

An AI-driven logic mentoring platform designed for engineering students, paired with **Fede**, its dedicated AI coding and logic assistant.

## Overview

- **Codazc Platform (`frontend/`)**: Multi-page web application featuring the landing experience, platform exploration, course catalog, interactive workspace, student dashboard, project showcase, community events, login/signup, and enrollment flows.
- **Fede AI Assistant (`backend/`)**: Lightweight Python FastAPI backend scaffolded to power Fede's AI mentoring endpoints and custom `knowledge_base/` notes.

## Folder Structure

```text
Codazc-Platform/
├── frontend/
│   ├── assets/                 # Images, logos, and static media
│   ├── index.html              # Home page
│   ├── explore.html            # Platform & Fede AI overview
│   ├── courses.html            # Courses and learning tracks
│   ├── workspace.html          # Coding workspace & playground
│   ├── dashboard.html          # Student dashboard
│   ├── projects.html           # Projects showcase
│   ├── events.html             # Events and workshops
│   ├── login.html              # Login / Sign Up page
│   ├── free-enroll.html        # Free enrollment flow
│   ├── premium-enroll.html     # Premium enrollment flow
│   ├── main.js                 # Frontend scripts
│   └── style.css               # Custom stylesheets
├── backend/
│   ├── knowledge_base/         # Notes and reference files for Fede
│   │   └── .gitkeep
│   ├── .env.example            # Environment variable template
│   ├── main.py                 # FastAPI app with CORS and /health endpoint
│   └── requirements.txt        # Python dependencies
├── .gitignore
└── README.md
```

## Local Setup

### 1. Frontend

The frontend consists of static HTML, CSS, and JavaScript files and requires no build step.

**Option A — Serve via Python HTTP server (recommended):**

```bash
cd frontend
python -m http.server 5500
```

Then open [http://localhost:5500](http://localhost:5500) in your browser.

**Option B — VS Code Live Server:**

Open `frontend/index.html` in VS Code and click **Go Live** (Live Server extension).

---

### 2. Backend (Fede AI Assistant)

**Prerequisites:** Python 3.9+ installed.

1. Navigate to the `backend/` directory:

   ```bash
   cd backend
   ```

2. Create and activate a virtual environment:

   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Configure environment variables:

   Copy `backend/.env.example` to `backend/.env` and add your Gemini API key:

   ```bash
   # Windows PowerShell
   Copy-Item .env.example .env

   # macOS / Linux
   cp .env.example .env
   ```

   Edit `backend/.env`:
   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key
   ```

5. Start the FastAPI server:

   ```bash
   uvicorn main:app --reload
   ```

6. Verify the backend is running:

   Open [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) (or interactive docs at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)). Expected response:

   ```json
   {"status": "ok", "assistant": "Fede"}
   ```
