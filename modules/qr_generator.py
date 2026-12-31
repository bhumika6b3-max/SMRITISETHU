"""
Module 3: Public HTTPS QR Code Generation, Validation & High-Resolution Exhibition Placards

Strict Public URL Rules:
  - QR codes ONLY encode verified public HTTPS URLs (never localhost, 127.0.0.1, or private/LAN IPs).
  - Automatically detects the live public HTTPS deployment URL from:
      1. Explicit public HTTPS override (validated)
      2. PUBLIC_BASE_URL environment variable (validated)
      3. Reverse-proxy headers (X-Forwarded-Proto + X-Forwarded-Host) on public HTTPS hosting
      4. Incoming request.host_url when served directly over a public HTTPS domain
  - Generates high-resolution, print-ready QR PNGs (Error Correction H, full ISO quiet zone)
    for both the main SMRITISETU portal ("Scan to Explore SMRITISETHU") and every artifact.
"""

import io
import ipaddress
import os
from datetime import datetime, timezone
from urllib.parse import urlparse
import qrcode
from PIL import Image, ImageDraw
from config import Config


DISALLOWED_HOSTS = {"127.0.0.1", "localhost", "0.0.0.0", "::1"}
DISALLOWED_SUFFIXES = (".local", ".localhost", ".internal", ".lan", ".home", ".arpa")


def is_private_or_local_host(hostname: str) -> bool:
    """Return True if hostname is localhost, a private/reserved IP, or a local-only domain."""
    host = (hostname or "").strip().lower().strip("[]")
    if not host:
        return True
    if host in DISALLOWED_HOSTS or any(host.endswith(suf) for suf in DISALLOWED_SUFFIXES):
        return True

    # Reject raw IP addresses (private, loopback, link-local, or bare IPs unsuitable for permanent HTTPS)
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            return True
        # Even bare public IPs fail standard mobile HTTPS certificate checks; require a real domain
        return True
    except ValueError:
        pass

    # Must contain a valid public domain TLD (e.g., example.com, app.onrender.com)
    if "." not in host:
        return True
    return False


def is_public_https_url(url: str) -> bool:
    """Return True strictly when url is a valid permanent public HTTPS URL."""
    raw = (url or "").strip()
    if not raw:
        return False
    parsed = urlparse(raw)
    if parsed.scheme.lower() != "https":
        return False
    if not parsed.netloc or not parsed.hostname:
        return False
    if is_private_or_local_host(parsed.hostname):
        return False
    return True


def normalize_public_https_url(raw_url: str) -> str:
    """Normalize and validate a permanent public HTTPS base URL; returns '' if invalid or local."""
    raw = (raw_url or "").strip().rstrip("/")
    if not raw:
        return ""
    if "://" not in raw:
        raw = f"https://{raw}"
    parsed = urlparse(raw)
    if parsed.scheme.lower() != "https":
        return ""
    if not parsed.netloc or is_private_or_local_host(parsed.hostname):
        return ""
    return f"https://{parsed.netloc}"


def resolve_base_url(
    request_host_url: str = "",
    custom_base_url: str = "",
    forwarded_proto: str = "",
    forwarded_host: str = "",
    runtime_public_url: str = "",
) -> str:
    """
    Resolve the permanent public HTTPS deployment base URL for QR generation.
    NEVER returns localhost, 127.0.0.1, HTTP, or any private/LAN IP address.
    Returns "" if no valid public HTTPS deployment URL is configured or active yet.
    """
    # 1. Explicit validated custom URL (e.g., curator entry in QR Studio)
    if custom_base_url and custom_base_url.strip():
        candidate = normalize_public_https_url(custom_base_url)
        if candidate:
            return candidate

    # 2. Runtime persisted public HTTPS URL (stored in MongoDB site_settings if set via QR Studio)
    if runtime_public_url and runtime_public_url.strip():
        candidate = normalize_public_https_url(runtime_public_url)
        if candidate:
            return candidate

    # 3. Environment variable PUBLIC_BASE_URL (read live + Config)
    env_public = (os.environ.get("PUBLIC_BASE_URL", "") or Config.PUBLIC_BASE_URL or "").strip()
    if env_public:
        candidate = normalize_public_https_url(env_public)
        if candidate:
            return candidate

    # 4. Reverse-proxy headers on public cloud HTTPS hosting (Render, Railway, Fly.io, Cloudflare, Nginx)
    if forwarded_host:
        proto = (forwarded_proto or "https").split(",")[0].strip().lower()
        host = forwarded_host.split(",")[0].strip()
        if proto == "https":
            candidate = normalize_public_https_url(f"https://{host}")
            if candidate:
                return candidate

    # 5. Direct incoming public HTTPS request URL
    if request_host_url:
        candidate = normalize_public_https_url(request_host_url)
        if candidate:
            return candidate

    # 6. Do NOT fall back to localhost, 127.0.0.1, or private LAN IP
    return ""


def get_persisted_public_url(db) -> str:
    """Read curator-saved public HTTPS deployment URL from MongoDB site_settings (if set)."""
    if db is None:
        return ""
    doc = db.site_settings.find_one({"key": "public_base_url"})
    if not doc:
        return ""
    return normalize_public_https_url(doc.get("value", ""))


def save_persisted_public_url(db, url: str) -> str:
    """Validate and persist a permanent public HTTPS deployment URL in MongoDB site_settings."""
    clean = normalize_public_https_url(url)
    if not clean:
        raise ValueError(
            "Please enter a valid public HTTPS deployment URL (for example: https://your-smritisetu-site.onrender.com). "
            "Localhost, 127.0.0.1, HTTP, and private IP addresses are not permitted."
        )
    db.site_settings.update_one(
        {"key": "public_base_url"},
        {"$set": {"key": "public_base_url", "value": clean, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True,
    )
    return clean


def purge_non_public_qr_files(db):
    """Remove any legacy/stale QR PNG files and DB records containing localhost or private IPs."""
    if db is not None:
        for doc in list(db.qr_codes.find({})):
            if not is_public_https_url(doc.get("target_url", "")):
                db.qr_codes.delete_one({"_id": doc["_id"]})
                fname = doc.get("filename")
                if fname:
                    fpath = os.path.join(Config.QR_DIR, fname)
                    if os.path.exists(fpath):
                        try:
                            os.remove(fpath)
                        except OSError:
                            pass


def get_qr_network_context(
    db=None,
    request_host_url: str = "",
    forwarded_proto: str = "",
    forwarded_host: str = "",
) -> dict:
    """Return transparent public HTTPS QR deployment status."""
    env_public = (os.environ.get("PUBLIC_BASE_URL", "") or Config.PUBLIC_BASE_URL or "").strip()
    saved_public = get_persisted_public_url(db) if db is not None else ""
    active_url = resolve_base_url(
        request_host_url=request_host_url,
        forwarded_proto=forwarded_proto,
        forwarded_host=forwarded_host,
        runtime_public_url=saved_public,
    )
    ready = is_public_https_url(active_url)

    return {
        "active_base_url": active_url,
        "public_base_url_env": env_public,
        "saved_public_url": saved_public,
        "mode": "production_https" if ready else "awaiting_public_url",
        "mode_label": (
            "Public HTTPS Active (Works on Mobile Data & Any Wi-Fi)"
            if ready
            else "Public HTTPS URL Required (Local/Private URLs Blocked)"
        ),
        "mobile_scannable": ready,
        "public_url_configured": ready,
        "instruction_text": "Scan to Explore SMRITISETHU",
    }


def _render_high_res_qr_image(target_url: str, box_size: int = 16) -> Image.Image:
    """
    Create a crisp, high-resolution, print-ready museum QR image:
      - Error Correction Level H (30% damage recovery)
      - Full ISO 4-module quiet zone for instant Android & iOS native camera detection
      - High-contrast Deep Royal Navy (#0B162C) on pure crisp Warm Ivory (#FFFDF9)
      - Subtle antique gold outer border positioned safely outside the quiet zone
    """
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=box_size,
        border=4,
    )
    qr.add_data(target_url)
    qr.make(fit=True)

    qr_img = qr.make_image(fill_color="#0B162C", back_color="#FFFDF9").convert("RGB")
    pad = 24
    framed = Image.new("RGB", (qr_img.width + pad * 2, qr_img.height + pad * 2), "#FFFDF9")
    framed.paste(qr_img, (pad, pad))
    draw = ImageDraw.Draw(framed)
    draw.rectangle([4, 4, framed.width - 5, framed.height - 5], outline="#C9A227", width=4)
    draw.rectangle([12, 12, framed.width - 13, framed.height - 13], outline="#172B4D", width=1)
    return framed


def render_qr_png_bytes(target_url: str, box_size: int = 16) -> bytes:
    """Generate high-resolution QR PNG bytes in memory after strict public HTTPS validation."""
    if not is_public_https_url(target_url):
        raise ValueError("Refusing to generate QR code for non-public or non-HTTPS URL.")
    img = _render_high_res_qr_image(target_url, box_size=box_size)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def generate_site_qr(db, base_url: str) -> dict:
    """Generate the master SMRITISETU public portal QR code ('Scan to Explore SMRITISETHU')."""
    clean_base = normalize_public_https_url(base_url)
    if not clean_base:
        return {
            "object_id": "SITE-PORTAL",
            "object_name": "SMRITISETU Digital Museum",
            "target_url": "",
            "base_url": "",
            "image_url": "",
            "filename": "",
            "mobile_scannable": False,
            "instruction": "Scan to Explore SMRITISETHU",
            "generated_at": "",
        }

    os.makedirs(Config.QR_DIR, exist_ok=True)
    target_url = f"{clean_base}/?src=qr"
    filename = "QR_SMRITISETU_PORTAL.png"
    filepath = os.path.join(Config.QR_DIR, filename)
    static_url = f"/static/qr_codes/{filename}"

    framed = _render_high_res_qr_image(target_url, box_size=18)
    framed.save(filepath, format="PNG", optimize=True)

    now = datetime.now(timezone.utc).isoformat()
    doc = {
        "object_id": "SITE-PORTAL",
        "object_name": "SMRITISETU Digital Museum",
        "target_url": target_url,
        "base_url": clean_base,
        "image_url": static_url,
        "filename": filename,
        "mobile_scannable": True,
        "instruction": "Scan to Explore SMRITISETHU",
        "generated_at": now,
    }
    if db is not None:
        db.qr_codes.update_one({"object_id": "SITE-PORTAL"}, {"$set": doc}, upsert=True)
    return doc


def generate_object_qr(db, obj: dict, base_url: str) -> dict:
    """
    Generate a high-resolution museum QR code PNG encoding the permanent public HTTPS artifact URL.
    Never generates a QR code for localhost, 127.0.0.1, or any private IP.
    """
    object_id = obj["object_id"]
    clean_base = normalize_public_https_url(base_url)
    existing = db.qr_codes.find_one({"object_id": object_id}) if db is not None else None
    scan_count = int(existing.get("scan_count", 0)) if existing else 0

    if not clean_base:
        return {
            "object_id": object_id,
            "object_name": obj.get("name", object_id),
            "target_url": "",
            "base_url": "",
            "image_url": "",
            "filename": "",
            "scan_count": scan_count,
            "mobile_scannable": False,
            "instruction": "Scan to Explore SMRITISETHU",
            "generated_at": "",
        }

    os.makedirs(Config.QR_DIR, exist_ok=True)
    target_url = f"{clean_base}/object/{object_id}?src=qr"
    filename = f"QR_{object_id}.png"
    filepath = os.path.join(Config.QR_DIR, filename)
    static_url = f"/static/qr_codes/{filename}"

    framed = _render_high_res_qr_image(target_url, box_size=16)
    framed.save(filepath, format="PNG", optimize=True)

    now = datetime.now(timezone.utc).isoformat()
    qr_doc = {
        "object_id": object_id,
        "object_name": obj.get("name", object_id),
        "target_url": target_url,
        "base_url": clean_base,
        "image_url": static_url,
        "filename": filename,
        "scan_count": scan_count,
        "mobile_scannable": True,
        "instruction": "Scan to Explore SMRITISETHU",
        "generated_at": now,
    }
    if db is not None:
        db.qr_codes.update_one({"object_id": object_id}, {"$set": qr_doc}, upsert=True)
    return qr_doc


def ensure_all_qr_codes(db, base_url: str, force_sync_base: bool = True) -> list:
    """
    Ensure every active object has a high-resolution QR code PNG matching the permanent public HTTPS URL.
    If no valid public HTTPS base_url is configured, returns metadata with mobile_scannable=False
    and never generates localhost or private-IP QR codes.
    """
    clean_base = normalize_public_https_url(base_url)
    objects = list(db.historical_objects.find({"archived": {"$ne": True}}))
    results = []

    if not clean_base:
        purge_non_public_qr_files(db)
        for obj in objects:
            oid = obj["object_id"]
            results.append(
                {
                    "object_id": oid,
                    "object_name": obj.get("name", oid),
                    "target_url": "",
                    "base_url": "",
                    "image_url": "",
                    "filename": "",
                    "scan_count": 0,
                    "period": obj.get("period", ""),
                    "exhibition_status": obj.get("exhibition_status", ""),
                    "evidence_classification": obj.get("evidence_classification", ""),
                    "has_3d": bool(obj.get("model_3d_url")),
                    "mobile_scannable": False,
                    "instruction": "Scan to Explore SMRITISETHU",
                    "generated_at": "",
                }
            )
        results.sort(key=lambda r: r.get("object_id", ""))
        return results

    for obj in objects:
        oid = obj["object_id"]
        existing = db.qr_codes.find_one({"object_id": oid})
        filepath = os.path.join(Config.QR_DIR, f"QR_{oid}.png")
        expected_url = f"{clean_base}/object/{oid}?src=qr"
        needs_regen = (
            not existing
            or not os.path.exists(filepath)
            or (force_sync_base and existing.get("target_url") != expected_url)
        )
        if needs_regen:
            qr_doc = generate_object_qr(db, obj, clean_base)
        else:
            qr_doc = existing
            qr_doc["_id"] = str(qr_doc["_id"])
        qr_doc["period"] = obj.get("period", "")
        qr_doc["exhibition_status"] = obj.get("exhibition_status", "")
        qr_doc["evidence_classification"] = obj.get("evidence_classification", "")
        qr_doc["has_3d"] = bool(obj.get("model_3d_url"))
        qr_doc["mobile_scannable"] = True
        qr_doc["instruction"] = "Scan to Explore SMRITISETHU"
        results.append(qr_doc)
    results.sort(key=lambda r: r.get("object_id", ""))
    return results


def record_qr_scan(db, object_id: str):
    db.qr_codes.update_one(
        {"object_id": object_id},
        {
            "$inc": {"scan_count": 1},
            "$set": {"last_scanned_at": datetime.now(timezone.utc).isoformat()},
        },
    )
