# 🎓 Genius Tutor

> Transform any complex concept into simple **ELI5** explanations, interactive **Mind Maps**, engaging **Socratic dialogues**, or educational **Rap Battles**.

[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-State_Machine-orange?style=flat)](https://github.com/langchain-ai/langgraph)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=flat&logo=react)](https://reactjs.org/)
[![Vite](https://img.shields.io/badge/Vite-5.0-646CFF?style=flat&logo=vite)](https://vitejs.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.4-38B2AC?style=flat&logo=tailwind-css)](https://tailwindcss.com/)
[![Hugging Face](https://img.shields.io/badge/Hugging_Face-Router_API-FFD21E?style=flat&logo=huggingface)](https://huggingface.co/)

---

## 🌟 Overview

**Genius Tutor** is an AI-powered educational application designed to make learning complex topics effortless and fun. Powered by **FastAPI**, **LangGraph**, and **Hugging Face (Llama-3.1-8B-Instruct)** on the backend, and a modern **React (Vite) + Tailwind CSS** frontend, Genius Tutor converts up to 500 words of technical text or concepts into four customized learning modes.

---

## ✨ Features & Learning Modes

| Mode | Visual / Output Format | Description |
| :--- | :--- | :--- |
| **💡 ELI5** | Card view with analogy badge | High-level plain English explanation paired with a real-world analogy suitable for a 5-year-old. |
| **🗺️ Mind Map** | Interactive Mermaid.js diagram | Structured visual breakdown of subtopics and bullet points with zoom, pan, and PNG export support. |
| **💬 Socratic** | Chat bubble conversation | An 8-message debate between Socrates and Theaetetus who challenge each other and concede when wrong — extendable 6 messages at a time via **Continue the debate**. |
| **🎤 Rap Battle** | Dual-column lyrics card | A two-sided educational rap battle between distinct personas debating trade-offs or key mechanisms. |
| **🎯 Feynman Check** | Score ring + feedback cards | The reverse mode: *you* explain the concept, and the model grades it — score out of 100, what you got right, what's missing, and one follow-up question aimed at the weakest point. |

---

## 🏗️ Architecture & Technical Highlights

```
genius-tutor/
├── backend/                  # Python FastAPI + LangGraph Backend
│   ├── graph/                # State machine: router, state, & mode execution nodes
│   ├── models/               # Pydantic v2 validation models & Mermaid serializer
│   ├── prompts/              # Customized prompt builders for each learning mode
│   ├── fallbacks/            # Pre-cached JSON responses for fail-safe demo execution
│   ├── utils/                # Hugging Face Router API client & robust JSON repair engine
│   ├── main.py               # FastAPI entrypoint & POST /transform handler
│   └── requirements.txt
├── frontend/                 # React 18 + Vite + Tailwind CSS SPA
│   ├── src/
│   │   ├── components/       # MindMapViewer, RapBattle, SocraticChat, OutputCard, etc.
│   │   ├── App.jsx           # Main page lifecycle & state
│   │   └── api.js            # POST /transform HTTP client with request cancellation
│   ├── package.json
│   └── vite.config.js
└── README.md                 # Root documentation
```

### Key Technical Innovations
- **LangGraph State Routing**: Central state machine that routes requests dynamically to isolated generation nodes.
- **Fail-Safe Fallback System**: If API tokens are missing or rate limits occur, the backend seamlessly serves cached fallbacks to guarantee uninterrupted live demos.
- **Resilient JSON Repair Engine**: Dynamically fixes truncated JSON arrays/objects, escapes unescaped control characters, and handles LLM output variations automatically.
- **Fast Frontend**: React SPA with live word counting (500-word limit), keyboard shortcuts (`Ctrl/Cmd + Enter`), mode switching with in-flight request abortion, and zero submit button friction.

---

## 🚀 Quick Start Guide

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** & `npm`
- (Optional) **Hugging Face API Token** (free tier at [huggingface.co](https://huggingface.co/settings/tokens))

---

### 1️⃣ Backend Setup

```bash
# Navigate to the backend directory
cd backend

# Create and activate a virtual environment
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
```

Edit `backend/.env` to add your Hugging Face API key:
```env
HF_API_KEY=hf_your_actual_hugging_face_token
HF_MODEL=meta-llama/Llama-3.1-8B-Instruct
DEMO_MODE=false
```

Start the FastAPI server:
```bash
uvicorn main:app --reload --port 8000
```
The API server will run at `http://localhost:8000`. You can inspect the interactive OpenAPI docs at `http://localhost:8000/docs`.

---

### 2️⃣ Frontend Setup

In a new terminal window:

```bash
# Navigate to the frontend directory
cd frontend

# Install npm packages
npm install

# (Optional) Configure custom API URL if backend runs elsewhere
cp .env.example .env
```

Start the frontend development server:
```bash
npm run dev
```
Open your browser and navigate to `http://localhost:5173`.

---

## 📡 API Specification

### `POST /transform`
Transforms input text into the specified learning mode.

#### Request Body
```json
{
  "text": "Database sharding splits large datasets across multiple database servers to improve scalability.",
  "mode": "eli5"
}
```
*Supported `mode` values:* `"eli5"`, `"mindmap"`, `"socratic"`, `"rap"`, `"feynman"`.

`mode: "feynman"` additionally requires `user_explanation` — the student's own words, which
`text` is graded against:

```json
{
  "text": "Blockchain sharding",
  "mode": "feynman",
  "user_explanation": "Sharding cuts the chain into pieces so more transactions fit at once.",
}
```

It responds with `{ "score": 0-100, "correct_points": [...], "gaps": [...], "follow_up_question": "..." }`.

#### Response Example (`mode: "eli5"`)
```json
{
  "mode": "eli5",
  "data": {
    "explanation": "Sharding is like splitting a super heavy book into smaller chapters so four people can read it at the same time.",
    "analogy": "Imagine a single huge toy box versus giving each kid their own small box."
  },
  "fallback_used": false
}
```

### `POST /transform/continue`
Extends an in-progress Socratic dialogue by 6 more messages (the **Continue the debate** button).

#### Request Body
```json
{
  "concept": "Whether artificial intelligence can truly understand meaning",
  "existing_dialogue": [
    { "role": "socrates", "content": "..." },
    { "role": "theaetetus", "content": "..." }
  ]
}
```

The response uses the same envelope as `/transform`, and `data.dialogue` holds the **full**
conversation (existing turns plus the new ones), so the client replaces its state wholesale.
If generation fails, the dialogue comes back unchanged with `"fallback_used": true` rather
than splicing unrelated cached turns into a live debate.

### `GET /health`
Liveness probe returning `{"status": "ok"}`.

---

## 🧪 Testing & Verification

You can verify the backend manually or using curl:

```bash
curl -X POST "http://localhost:8000/transform" \
     -H "Content-Type: application/json" \
     -d '{"text": "Photosynthesis", "mode": "eli5"}'
```

Or run the verification script in `backend/`:
```bash
cd backend
bash verify.sh
```

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.
