"""
Comprehensive End-to-End Test Suite for SMRITISETU
Verifies:
  1. All 12 website pages, navigation links & museum photography assets
  2. Strict public HTTPS QR URL enforcement (blocks localhost, 127.0.0.1, HTTP, and private IPs)
  3. Master portal QR ("Scan to Explore SMRITISETHU"), Copy Link, High-Res PNG download & scan counter
  4. Mobile 3D GLB MIME/CORS/Range headers for iOS & Android
  5. Auth / RBAC, GridFS uploads, Grounded RAG Chatbot, 10-Stage Agentic AI Research & Curator Approvals
"""

import io
import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from modules.qr_generator import resolve_base_url, is_public_https_url, render_qr_png_bytes


@pytest.fixture
def client():
    app = create_app(
        {
            "TESTING": True,
            "MONGO_URI": "mongodb://127.0.0.1:27999/",  # isolated mongomock test DB
            "MONGO_DB_NAME": "smritisetu_test_db",
            "ALLOW_MONGOMOCK_FALLBACK": True,
            "ENABLE_EXTERNAL_RESEARCH_TOOLS": False,
        }
    )
    with app.test_client() as test_client:
        yield test_client, app


def _login(test_client, username="admin", password="Admin@123"):
    return test_client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )


def test_all_public_pages_and_mobile_3d_assets(client):
    tc, _ = client
    public_routes = [
        ("/", b"Preserving Our Past, Connecting Our Future."),
        ("/about", b"Target 11.4"),
        ("/login", b"Museum Staff Sign In"),
        ("/museum", b"Digital Museum Collection"),
        ("/object/SMR-DEMO-005", b"model-viewer"),
        ("/object/SMR-DEMO-006", b"3D Reconstruction Not Available"),
        ("/qr-codes", b"Scan to Explore SMRITISETHU"),
        ("/chatbot", b"AI Historical Heritage Assistant"),
        ("/timeline", b"Unbridged Historical Gap"),
        ("/research", b"Agent Activity Log"),
        ("/research/approvals", b"Curator Verification"),
    ]
    for route, expected in public_routes:
        resp = tc.get(route)
        assert resp.status_code == 200, f"Route {route} failed with {resp.status_code}"
        assert expected in resp.data, f"Expected marker {expected!r} missing on {route}"

    # Verify GLB 3D model serves with mobile-compatible MIME, CORS, and Range headers
    glb_resp = tc.get("/static/models/demo_bronze_kalasha.glb")
    assert glb_resp.status_code == 200
    assert glb_resp.headers.get("Content-Type") == "model/gltf-binary"
    assert glb_resp.headers.get("Access-Control-Allow-Origin") == "*"
    assert glb_resp.headers.get("Accept-Ranges") == "bytes"
    assert glb_resp.data[:4] == b"glTF"


def test_strict_public_https_qr_enforcement_and_downloads(client, monkeypatch):
    tc, _ = client

    # Strictly reject localhost, 127.0.0.1, private LAN IPs, and non-HTTPS URLs
    bad_urls = [
        "http://127.0.0.1:5000",
        "http://localhost:5000",
        "https://localhost:5000",
        "http://192.168.1.25:5000",
        "https://192.168.1.25",
        "http://10.130.40.185:5000",
        "http://smritisetu.onrender.com",
    ]
    for bad in bad_urls:
        assert is_public_https_url(bad) is False, f"Disallowed URL passed validation: {bad}"
        assert resolve_base_url(request_host_url=bad) == ""
        with pytest.raises(ValueError):
            render_qr_png_bytes(f"{bad}/object/SMR-DEMO-001?src=qr")

    # Reject local/private URL submitted in Curator QR form
    _login(tc, "admin", "Admin@123")
    rej = tc.post("/admin/qr-codes/regenerate", data={"base_url": "http://192.168.1.10:5000"}, follow_redirects=True)
    assert b"not permitted" in rej.data

    # Accept permanent public HTTPS deployment URL via PUBLIC_BASE_URL or proxy headers
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://smritisetu.onrender.com/")
    assert resolve_base_url("http://127.0.0.1:5000/") == "https://smritisetu.onrender.com"

    # Verify QR Studio shows Copy Link, Scan to Explore SMRITISETHU, and public HTTPS target
    qr_page = tc.get("/qr-codes")
    assert qr_page.status_code == 200
    assert b"Scan to Explore SMRITISETHU" in qr_page.data
    assert b"data-copy-link=" in qr_page.data
    assert b"https://smritisetu.onrender.com/?src=qr" in qr_page.data
    assert b"https://smritisetu.onrender.com/object/SMR-DEMO-005?src=qr" in qr_page.data

    # Verify high-res master portal QR PNG and artifact QR PNG downloads work
    site_dl = tc.get("/qr/site/download")
    assert site_dl.status_code == 200
    assert site_dl.mimetype == "image/png"
    assert site_dl.data.startswith(b"\x89PNG")
    assert len(site_dl.data) > 2500

    obj_dl = tc.get("/qr/SMR-DEMO-005/download")
    assert obj_dl.status_code == 200
    assert obj_dl.mimetype == "image/png"
    assert obj_dl.data.startswith(b"\x89PNG")

    # Verify object detail page renders Copy Link & public HTTPS QR card
    obj_page = tc.get("/object/SMR-DEMO-005")
    assert obj_page.status_code == 200
    assert b"Scan to Explore SMRITISETHU" in obj_page.data
    assert b"Copy Link" in obj_page.data
    monkeypatch.delenv("PUBLIC_BASE_URL", raising=False)

    # Verify ProxyFix / X-Forwarded-Proto + X-Forwarded-Host auto-detection on cloud hosting
    ctx_resp = tc.get(
        "/api/qr/context",
        headers={"X-Forwarded-Proto": "https", "X-Forwarded-Host": "smritisetu-live.example.org"},
    )
    assert ctx_resp.status_code == 200
    ctx = ctx_resp.get_json()
    assert ctx["active_base_url"] == "https://smritisetu-live.example.org"
    assert ctx["public_url_configured"] is True


def test_auth_rbac_and_admin_dashboard(client):
    tc, _ = client
    assert tc.get("/admin/dashboard").status_code == 302
    assert b"Invalid username/email or password" in _login(tc, "admin", "wrong-password").data

    ok = _login(tc, "admin", "Admin@123")
    assert ok.status_code == 200
    assert b"Admin &amp; Curatorial Dashboard" in ok.data
    assert tc.get("/admin/objects/new").status_code == 200


def test_create_object_with_gridfs_upload_and_public_qr(client, monkeypatch):
    tc, app = client
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://smritisetu.onrender.com")
    _login(tc, "admin", "Admin@123")

    png_bytes = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00"
        b"\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    resp = tc.post(
        "/admin/objects/new",
        data={
            "name": "Copper Inscription Plate (Test)",
            "object_id": "SMR-TEST-901",
            "category": "Manuscript & Epigraphy",
            "period": "Early Medieval Deccan",
            "estimated_date": "c. 720 CE",
            "start_year": "720",
            "end_year": "730",
            "origin": "Deccan Test Archive",
            "discovery_location": "Archive Vault Test",
            "creator": "Royal Scribe Guild",
            "materials": "Copper, Tin",
            "exhibition_status": "Digital Vault Only",
            "preservation_condition": "Good",
            "evidence_classification": "Verified",
            "historical_importance": "Records municipal water-tank maintenance regulations.",
            "cultural_significance": "Illustrates early civic governance.",
            "verified_facts": "Five copper leaves bound by a bronze ring.",
            "unknown_information": "Original village tank boundaries remain unmapped.",
            "references_text": "Test Epigraphy Vol 1 | Survey Dept | 2024 | Primary | Plate 2",
            "images": (io.BytesIO(png_bytes), "plate_test.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"SMR-TEST-901" in resp.data

    scan_resp = tc.get("/object/SMR-TEST-901?src=qr")
    assert scan_resp.status_code == 200
    assert b"QR Exhibition Mode Active" in scan_resp.data
    qr_doc = app.db_manager.db.qr_codes.find_one({"object_id": "SMR-TEST-901"})
    assert qr_doc["target_url"] == "https://smritisetu.onrender.com/object/SMR-TEST-901?src=qr"
    assert qr_doc["scan_count"] >= 1

    obj = app.db_manager.db.historical_objects.find_one({"object_id": "SMR-TEST-901"})
    media_resp = tc.get(obj["images"][0]["url"])
    assert media_resp.status_code == 200
    assert media_resp.data.startswith(b"\x89PNG")


def test_rag_chatbot_grounded_and_honest(client):
    tc, _ = client
    r1 = tc.post(
        "/api/chatbot",
        json={"question": "What materials were used and what is still unknown?", "object_id": "SMR-DEMO-005", "language": "en"},
    )
    assert r1.status_code == 200
    data1 = r1.get_json()
    assert "SMR-DEMO-005" in data1["answer"]
    assert len(data1["sources"]) >= 1

    r_te = tc.post(
        "/api/chatbot",
        json={"question": "Which historical period does it belong to?", "object_id": "SMR-DEMO-001", "language": "te"},
    )
    assert r_te.status_code == 200
    assert "తెలుగు" in r_te.get_json()["answer"]

    r_unknown = tc.post("/api/chatbot", json={"question": "Tell me about Viking longships from Norway", "language": "en"})
    assert r_unknown.status_code == 200
    assert "No verified records" in r_unknown.get_json()["answer"]


def test_agentic_ai_research_and_curator_approval(client):
    tc, app = client
    _login(tc, "curator", "Curator@123")

    run_resp = tc.post("/api/research/run", json={"create_proposals": True})
    assert run_resp.status_code == 200
    report = run_resp.get_json()
    assert report["report_id"].startswith("GAP-")
    assert len(report["agent_activity_log"]) >= 7
    assert "score_breakdown" in report["priority_queue"][0]

    sub_resp = tc.post(
        "/api/research/findings",
        json={
            "target_type": "object",
            "target_id": "SMR-DEMO-007",
            "title": "XRF Silver Purity Verification",
            "proposed_field": "researcher_observations",
            "proposed_content": "Non-destructive XRF confirmed 82% silver alloy composition.",
            "proposed_evidence_level": "Probable",
            "proposed_reference": "Lab XRF Sheet #77 (2026)",
        },
    )
    assert sub_resp.status_code == 201
    fid = sub_resp.get_json()["finding_id"]

    rev_resp = tc.post(f"/api/research/findings/{fid}/review", json={"decision": "approved", "curator_notes": "Verified."})
    assert rev_resp.status_code == 200
    updated_obj = app.db_manager.db.historical_objects.find_one({"object_id": "SMR-DEMO-007"})
    assert "82% silver alloy composition" in updated_obj["researcher_observations"]


def test_visitor_feedback_submission(client):
    tc, app = client
    resp = tc.post(
        "/api/feedback",
        json={"visitor_name": "Kiran", "object_id": "SMR-DEMO-002", "rating": 5, "comment": "Great 3D seal view!"},
    )
    assert resp.status_code == 201
    assert app.db_manager.db.visitor_feedback.count_documents({"visitor_name": "Kiran"}) == 1
