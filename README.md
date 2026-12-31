# SMRITISETU – Smart Museum and Digital Heritage Preservation Platform

**SMRITISETU** is a responsive, AI-powered digital museum and cultural heritage preservation platform built with **Python Flask**, **MongoDB (PyMongo + GridFS)**, **Interactive 3D (`<model-viewer>` / GLB & GLTF)**, **QR Code Exhibition Placards**, a **Grounded RAG Heritage Assistant**, and an **Agentic AI Historical Gap Analysis & Curator Approval System**.

Built in alignment with **United Nations Sustainable Development Goal 11 — Target 11.4** (*Strengthen efforts to protect and safeguard the world's cultural and natural heritage*).

---

## Key Capabilities & Modules

1. **Admin & Museum Management Dashboard (`/admin/dashboard`)**
   - Secure bcrypt password hashing and role-based access control (`admin` and `curator`).
   - Full CRUD for historical objects, image & 3D `.glb`/`.gltf` uploads (stored via MongoDB GridFS), exhibition status management (`Physical Exhibition` vs `Digital Vault Only`), preservation tracking, analytics charts, visitor feedback log, and confirmation-protected Archive/Delete actions.
2. **Digital Museum Collection (`/museum`)**
   - Search by name, unique ID, historical period, geographical location, category, and materials.
   - Multi-facet filtering (Category, Period, Display Status, Evidence Classification, 3D Model availability, Bookmarked Only) and sorting.
3. **QR Code Generation, Printing & Live Scanning (`/qr-codes`)**
   - Automatically generates unique high-contrast QR codes linking directly to `/object/<object_id>?src=qr`.
   - Download individual PNGs, print single or batch museum exhibition placards, customize public/LAN base URL for mobile scanning, and scan QR codes right inside the browser (no separate mobile app needed).
4. **Interactive 3D Historical Object Visualization (`/object/<object_id>`)**
   - Supports `.glb` and `.gltf` models with touch/mouse rotation, zoom, preset camera angles (Front/Side/Top/Reset), fullscreen mode, and interactive annotated feature hotspots.
   - **Strict Ethical Fallback**: If a verified 3D model is unavailable, original archival photographs are displayed alongside a clear message stating that a 3D reconstruction is not available — never presenting an AI-generated guess as an original artifact.
5. **Historical Information Preservation & Evidence Classification**
   - Five-tier transparent evidence taxonomy: **Verified**, **Strongly Supported**, **Probable**, **Uncertain**, **Unknown**.
   - Preserves verified facts, primary & secondary sources, estimated date ranges, archaeological evidence, researcher observations, conflicting historical interpretations, and unknown/missing information.
6. **AI Heritage Chatbot – Grounded RAG (`/chatbot` & embedded on every object page)**
   - Workflow: `User Question -> MongoDB Vector Retrieval -> Context-Grounded Synthesis -> Cited Answer`.
   - Separates Verified Facts from Conflicting Theories and Unknowns, links directly to MongoDB source records, refuses to hallucinate, and adapts to **English**, **Telugu (తెలుగు)**, and **Hindi (हिन्दी)**.
   - Works out-of-the-box in **MongoDB Strict Extractive RAG** mode, and seamlessly upgrades to **OpenAI** or **Gemini** LLM RAG when an API key is configured in `.env`.
7. **Agentic AI – Historical Research & Gap Identification (`/research`)**
   - 6-step auditable AI research agent inspecting MongoDB for missing dates, unprovenanced origins, missing primary sources, conflicting claims, and chronological discontinuities (>60-year voids).
   - Generates priority research queues, suggested archival/scientific directions, and exportable reports (`.md`, `.json`, Print/PDF).
8. **Historical Timeline & Curator Approval Workflow (`/timeline`, `/research/approvals`)**
   - Renders Verified periods, Uncertain periods, and explicit dashed **Historical Gap** breaks without fabricating continuous narratives.
   - All AI proposals and newly submitted references stay in `pending_review` until an authorized Curator or Admin verifies citations and approves publication.

---

## Project Structure

```text
SMRITISETHU/
├── app.py                     # Main Flask app (12 website pages + REST APIs + GridFS media streaming)
├── config.py                  # Environment-driven configuration & evidence taxonomy
├── requirements.txt           # Python dependencies
├── .env.example               # Environment template
├── database/
│   ├── mongodb.py             # PyMongo + GridFS manager (with optional dev mongomock fallback)
│   └── seed_data.py           # Clearly-labeled fictional demonstration records & initial staff accounts
├── modules/
│   ├── authentication.py      # bcrypt auth & RBAC decorators
│   ├── museum.py              # CRUD, upload validation, search/filter/sort, analytics
│   ├── qr_generator.py        # Unique QR PNG generation & scan tracking
│   ├── rag.py                 # MongoDB live indexer & TF-IDF / OpenAI vector retriever
│   ├── chatbot.py             # Grounded multilingual RAG chatbot + MongoDB conversation log
│   ├── gap_analysis.py        # Object completeness audit, conflict registry & gap detection
│   ├── historical_agent.py    # 6-step Agentic AI researcher & curator approval workflow
│   └── asset_generator.py     # Generates valid demo .glb 3D models & archival plates
├── templates/                 # All 12 responsive Jinja2 HTML pages + base layout
├── static/
│   ├── css/style.css          # Museum theme (dark brown, beige, gold, cream), print & high-contrast styles
│   ├── js/                    # i18n (EN/TE/HI), 3D viewer, RAG chat, QR studio, bookmarks & accessibility
│   ├── images/                # Archival demonstration plates
│   ├── models/                # Valid binary GLB 3D demonstration models
│   └── qr_codes/              # Generated QR PNG files
└── tests/
    └── test_app.py            # Automated end-to-end pytest suite
```

---

## Setup & Installation

### 1. Prerequisites
- **Python 3.10+**
- **MongoDB** (Local MongoDB Community Server *or* a free **MongoDB Atlas** cluster URI).
  - *Note:* If local MongoDB is not running yet, SMRITISETU includes a development `mongomock` fallback (`ALLOW_MONGOMOCK_FALLBACK=true` in `.env`) so you can immediately evaluate the full UI and features. For persistent production storage, start `mongod` or configure your MongoDB Atlas `MONGO_URI` and set `ALLOW_MONGOMOCK_FALLBACK=false`.

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and update as needed:
```env
SECRET_KEY=your-strong-random-secret
PORT=5000
MONGO_URI=mongodb://localhost:27017/
MONGO_DB_NAME=smritisetu_museum
ALLOW_MONGOMOCK_FALLBACK=true

# QR Mobile Scanning Base URL:
# - Production HTTPS: set PUBLIC_BASE_URL=https://your-domain.org
# - Local Wi-Fi mobile testing: leave PUBLIC_BASE_URL blank with QR_PREFER_LAN_IP=true
#   (automatically detects your laptop's active LAN IPv4 address — never hardcoded!)
PUBLIC_BASE_URL=
QR_PREFER_LAN_IP=true

# Approved external scholarly research tool (Crossref read-only DOI lookup; graceful offline fallback)
ENABLE_EXTERNAL_RESEARCH_TOOLS=true

# Optional: Add OpenAI or Gemini API key for LLM-powered RAG & Research synthesis
OPENAI_API_KEY=
GEMINI_API_KEY=
```

### 4. Permanent Public HTTPS Deployment & Mobile Data QR Scanning
SMRITISETU strictly generates QR codes **only for permanent public `https://` URLs** — never `localhost`, `127.0.0.1`, or private LAN IP addresses — so every student scanning with any phone on **mobile data or any Wi-Fi network** opens the complete 3D website directly.

1. **Deploy Publicly with Permanent HTTPS (Render / Railway / Custom Domain)**:
   - Push this folder to GitHub and deploy using the included [render.yaml](render.yaml) blueprint or [Procfile](Procfile) (`gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120`).
   - Once deployed (e.g., `https://smritisetu.onrender.com`), set `PUBLIC_BASE_URL=https://smritisetu.onrender.com` in your cloud service's environment variables (SMRITISETU also auto-detects the public `https://` domain from `X-Forwarded-Proto`/`X-Forwarded-Host` via Werkzeug `ProxyFix`).
2. **Generate, Copy & Download Public QR Codes**:
   - Visit `/qr-codes` to access the high-resolution **"Scan to Explore SMRITISETHU"** portal QR code and individual artifact QR placards, complete with **Copy Public Link**, **Download High-Res PNG**, and **Print Poster**.
   - All `.glb`/`.gltf` 3D models are served with `model/gltf-binary`, `Accept-Ranges: bytes`, and CORS headers for reliable iOS Safari & Android Chrome 3D interaction over mobile data.

### 5. Run the Application
```bash
python app.py
```
Open your browser at **http://127.0.0.1:5000**.

### 5. Demonstration Staff Accounts
| Role | Username | Password | Capabilities |
|---|---|---|---|
| **Administrator** | `admin` | `Admin@123` | Full management, Add/Edit/Archive/Delete objects, QR studio, Run AI Agent, Approve findings |
| **Senior Curator** | `curator` | `Curator@123` | Add/Edit/Archive objects, QR studio, Run AI Agent, Submit & Approve research findings |

> **Transparency Note:** The 8 initial sample artifacts (`SMR-DEMO-001` through `SMR-DEMO-008`) are **clearly labeled Fictional Demonstration Records** created solely for demonstrating 3D viewing, photo-only fallback, QR scanning, RAG citations, and AI gap analysis. They are not genuine excavated museum specimens.

---

## Running Tests
```bash
pytest -v
```
