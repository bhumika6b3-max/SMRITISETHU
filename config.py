import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    APP_NAME = "SMRITISETU"
    APP_TAGLINE = "Smart Museum and Digital Heritage Preservation Platform"
    SECRET_KEY = os.environ.get("SECRET_KEY", "smritisetu-heritage-dev-key-change-in-production")

    # MongoDB configuration (local MongoDB or MongoDB Atlas URI)
    MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
    MONGO_DB_NAME = os.environ.get("MONGO_DB_NAME", "smritisetu_museum")
    MONGO_CONNECT_TIMEOUT_MS = int(os.environ.get("MONGO_CONNECT_TIMEOUT_MS", "2500"))
    ALLOW_MONGOMOCK_FALLBACK = os.environ.get("ALLOW_MONGOMOCK_FALLBACK", "true").lower() == "true"

    # Server Port & Permanent Public HTTPS Deployment URL for QR codes
    # Set PUBLIC_BASE_URL in .env or cloud hosting env vars (e.g., https://smritisetu.onrender.com).
    # Localhost, 127.0.0.1, HTTP, and private/LAN IP addresses are strictly disallowed for QR codes.
    PORT = int(os.environ.get("PORT", "5000"))
    PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").strip().rstrip("/")

    # Approved external scholarly metadata tool toggle (read-only Crossref lookup; graceful offline fallback)
    ENABLE_EXTERNAL_RESEARCH_TOOLS = os.environ.get("ENABLE_EXTERNAL_RESEARCH_TOOLS", "true").lower() == "true"

    # AI / LLM API Keys (optional; system works in strict extractive RAG / fallback mode without keys)
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()
    OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    OPENAI_EMBEDDING_MODEL = os.environ.get("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

    # File upload settings
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB max upload for GLB/GLTF models & high-res photos
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
    ALLOWED_MODEL_EXTENSIONS = {"glb", "gltf"}

    STATIC_DIR = os.path.join(BASE_DIR, "static")
    IMAGES_DIR = os.path.join(STATIC_DIR, "images")
    MODELS_DIR = os.path.join(STATIC_DIR, "models")
    QR_DIR = os.path.join(STATIC_DIR, "qr_codes")
    UPLOADS_FALLBACK_DIR = os.path.join(BASE_DIR, "instance", "gridfs_fallback")

    # Security & session cookies
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Evidence classification taxonomy (Module 5)
    EVIDENCE_LEVELS = [
        {
            "key": "Verified",
            "label": "Verified",
            "description": "Supported by reliable historical or archaeological evidence.",
            "badge_class": "badge-verified",
            "rank": 5,
        },
        {
            "key": "Strongly Supported",
            "label": "Strongly Supported",
            "description": "Supported by multiple credible primary or secondary sources.",
            "badge_class": "badge-strong",
            "rank": 4,
        },
        {
            "key": "Probable",
            "label": "Probable",
            "description": "Supported by partial historical or material evidence.",
            "badge_class": "badge-probable",
            "rank": 3,
        },
        {
            "key": "Uncertain",
            "label": "Uncertain",
            "description": "Insufficient or contested evidence available.",
            "badge_class": "badge-uncertain",
            "rank": 2,
        },
        {
            "key": "Unknown",
            "label": "Unknown",
            "description": "No reliable historical information currently available.",
            "badge_class": "badge-unknown",
            "rank": 1,
        },
    ]

    EXHIBITION_STATUSES = [
        "Physical Exhibition",
        "Digital Vault Only",
        "Under Conservation",
        "On Loan",
        "Archived",
    ]

    PRESERVATION_CONDITIONS = [
        "Excellent",
        "Good",
        "Fair",
        "Fragile",
        "Critical",
        "Under Conservation",
    ]

    CATEGORIES = [
        "Sculpture",
        "Manuscript & Epigraphy",
        "Numismatics & Seals",
        "Ceramics & Terracotta",
        "Metallurgy & Weaponry",
        "Architectural Fragment",
        "Textiles & Ornaments",
        "Ritual & Ceremonial",
    ]
