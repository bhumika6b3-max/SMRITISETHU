"""
SMRITISETU – Smart Museum and Digital Heritage Preservation Platform
Main Flask Application (Pages + RESTful APIs + GridFS Media Streaming + Public HTTPS QR Codes)
"""

import io
import json
import mimetypes
import os
from datetime import datetime, timezone
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
    send_file,
    Response,
    abort,
)
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config
from database.mongodb import get_db
from database.seed_data import seed_database
from modules.authentication import (
    authenticate_user,
    login_user_session,
    logout_user_session,
    get_current_user,
    login_required,
    role_required,
)
from modules.museum import (
    list_objects,
    get_object_by_id,
    create_object,
    update_object,
    archive_object,
    delete_object,
    get_filter_options,
    get_dashboard_analytics,
)
from modules.qr_generator import (
    resolve_base_url,
    get_persisted_public_url,
    save_persisted_public_url,
    purge_non_public_qr_files,
    get_qr_network_context,
    generate_site_qr,
    generate_object_qr,
    ensure_all_qr_codes,
    render_qr_png_bytes,
    is_public_https_url,
    record_qr_scan,
)
from modules.chatbot import ask_heritage_assistant
from modules.gap_analysis import build_gap_analysis
from modules.historical_agent import (
    run_research_agent,
    submit_research_finding,
    review_research_finding,
)

# Register 3D model MIME types globally so static .glb/.gltf files load reliably on iOS & Android
mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("model/gltf+json", ".gltf")


def _current_request_base_url(db, custom_base_url: str = "") -> str:
    return resolve_base_url(
        request_host_url=request.host_url,
        custom_base_url=custom_base_url,
        forwarded_proto=request.headers.get("X-Forwarded-Proto", ""),
        forwarded_host=request.headers.get("X-Forwarded-Host", ""),
        runtime_public_url=get_persisted_public_url(db),
    )


def create_app(test_config: dict = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    # Respect X-Forwarded-Proto / X-Forwarded-Host from public HTTPS reverse proxies (Render, Railway, Cloudflare, Nginx)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # Initialize MongoDB (real PyMongo + GridFS, or dev mongomock fallback if configured)
    db_manager = get_db(
        force_new=bool(test_config),
        uri=app.config.get("MONGO_URI"),
        db_name=app.config.get("MONGO_DB_NAME"),
        allow_fallback=app.config.get("ALLOW_MONGOMOCK_FALLBACK", True),
    )
    app.db_manager = db_manager
    seed_database(db_manager)

    # Never leave stale localhost/private-IP QR codes on disk; generate public HTTPS QRs when configured
    purge_non_public_qr_files(db_manager.db)
    default_public = resolve_base_url(
        custom_base_url=app.config.get("PUBLIC_BASE_URL", ""),
        runtime_public_url=get_persisted_public_url(db_manager.db),
    )
    if is_public_https_url(default_public):
        generate_site_qr(db_manager.db, default_public)
        ensure_all_qr_codes(db_manager.db, default_public, force_sync_base=True)

    # Ensure an initial Agentic AI gap analysis report exists in MongoDB on fresh launch
    if db_manager.db.gap_analysis_reports.count_documents({}) == 0:
        run_research_agent(db_manager.db, triggered_by="system_startup", create_proposals=False)

    @app.after_request
    def add_mobile_asset_headers(response):
        """Ensure 3D models (.glb/.gltf), images, CSS, and JS load smoothly on mobile browsers over HTTPS."""
        path = request.path.lower()
        if path.endswith(".glb"):
            response.headers["Content-Type"] = "model/gltf-binary"
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Accept-Ranges"] = "bytes"
            response.headers.setdefault("Cache-Control", "public, max-age=86400")
        elif path.endswith(".gltf"):
            response.headers["Content-Type"] = "model/gltf+json"
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Accept-Ranges"] = "bytes"
            response.headers.setdefault("Cache-Control", "public, max-age=86400")
        elif path.startswith("/media/"):
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Accept-Ranges"] = "bytes"
            response.headers.setdefault("Cache-Control", "public, max-age=3600")
        elif path.startswith("/static/"):
            response.headers.setdefault("Cache-Control", "public, max-age=3600")
        return response

    @app.context_processor
    def inject_globals():
        return {
            "app_name": Config.APP_NAME,
            "app_tagline": Config.APP_TAGLINE,
            "current_user": get_current_user(),
            "evidence_levels": Config.EVIDENCE_LEVELS,
            "exhibition_statuses": Config.EXHIBITION_STATUSES,
            "preservation_conditions": Config.PRESERVATION_CONDITIONS,
            "categories_list": Config.CATEGORIES,
            "db_health": app.db_manager.health_info(),
            "current_year": datetime.now(timezone.utc).year,
        }

    # =========================================================================
    # PAGE 1: HOME PAGE
    # =========================================================================
    @app.route("/")
    def index():
        db = app.db_manager.db
        analytics = get_dashboard_analytics(db)
        featured = list_objects(db, sort_by="popular")[:6]
        timeline_preview = list(db.historical_timeline.find({}).sort("order_index", 1))
        for t in timeline_preview:
            t["_id"] = str(t["_id"])
        return render_template(
            "index.html",
            analytics=analytics,
            featured_objects=featured,
            timeline_preview=timeline_preview,
        )

    # =========================================================================
    # PAGE 2: ABOUT US (SDG 11.4 & HERITAGE PRESERVATION)
    # =========================================================================
    @app.route("/about")
    def about_page():
        analytics = get_dashboard_analytics(app.db_manager.db)
        return render_template("about.html", analytics=analytics)

    # =========================================================================
    # PAGE 3: ADMIN / CURATOR LOGIN & LOGOUT
    # =========================================================================
    @app.route("/login", methods=["GET", "POST"])
    def login_page():
        if get_current_user():
            return redirect(url_for("admin_dashboard"))
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user = authenticate_user(app.db_manager.db, username, password)
            if user:
                login_user_session(user)
                flash(f"Welcome back, {user['full_name']}.", "success")
                next_url = request.args.get("next") or request.form.get("next")
                if next_url and next_url.startswith("/"):
                    return redirect(next_url)
                return redirect(url_for("admin_dashboard"))
            flash("Invalid username/email or password. Please try again.", "danger")
        return render_template("login.html")

    @app.route("/logout", methods=["GET", "POST"])
    def logout():
        logout_user_session()
        flash("You have been securely signed out.", "info")
        return redirect(url_for("index"))

    # =========================================================================
    # PAGE 4: ADMIN & MUSEUM MANAGEMENT DASHBOARD
    # =========================================================================
    @app.route("/admin/dashboard")
    @role_required("admin", "curator")
    def admin_dashboard():
        db = app.db_manager.db
        analytics = get_dashboard_analytics(db)
        objects = list_objects(db, include_archived=True, sort_by="newest")
        feedback_items = list(db.visitor_feedback.find({}).sort("created_at", -1).limit(15))
        for fb in feedback_items:
            fb["_id"] = str(fb["_id"])
        recent_reports = list(db.gap_analysis_reports.find({}).sort("created_at", -1).limit(5))
        for r in recent_reports:
            r["_id"] = str(r["_id"])
        return render_template(
            "dashboard.html",
            analytics=analytics,
            objects=objects,
            feedback_items=feedback_items,
            recent_reports=recent_reports,
        )

    # =========================================================================
    # PAGE 5: ADD & EDIT HISTORICAL OBJECT
    # =========================================================================
    @app.route("/admin/objects/new", methods=["GET", "POST"])
    @role_required("admin", "curator")
    def add_object_page():
        if request.method == "POST":
            user = get_current_user()
            image_files = request.files.getlist("images")
            model_file = request.files.get("model_3d")
            obj, errors = create_object(app.db_manager, request.form, image_files, model_file, user["username"])
            if errors:
                for err in errors:
                    flash(err, "danger")
                return render_template("add_object.html", mode="create", obj=request.form)

            base_url = _current_request_base_url(app.db_manager.db)
            if is_public_https_url(base_url):
                generate_object_qr(app.db_manager.db, obj, base_url)
                flash(
                    f"Historical object '{obj['name']}' ({obj['object_id']}) registered and public HTTPS QR code generated!",
                    "success",
                )
            else:
                flash(
                    f"Historical object '{obj['name']}' ({obj['object_id']}) registered. "
                    "Set PUBLIC_BASE_URL to your permanent HTTPS deployment URL to generate its public QR code.",
                    "success",
                )
            return redirect(url_for("object_details_page", object_id=obj["object_id"]))
        return render_template("add_object.html", mode="create", obj=None)

    @app.route("/admin/objects/<object_id>/edit", methods=["GET", "POST"])
    @role_required("admin", "curator")
    def edit_object_page(object_id):
        obj = get_object_by_id(app.db_manager.db, object_id)
        if not obj:
            abort(404)
        if request.method == "POST":
            user = get_current_user()
            image_files = request.files.getlist("images")
            model_file = request.files.get("model_3d")
            updated, errors = update_object(
                app.db_manager, object_id, request.form, image_files, model_file, user["username"]
            )
            if errors:
                for err in errors:
                    flash(err, "danger")
                return render_template("add_object.html", mode="edit", obj=obj)
            base_url = _current_request_base_url(app.db_manager.db)
            if is_public_https_url(base_url):
                generate_object_qr(app.db_manager.db, updated, base_url)
            flash(f"Updated '{updated['name']}' ({object_id}) successfully.", "success")
            return redirect(url_for("object_details_page", object_id=object_id))
        return render_template("add_object.html", mode="edit", obj=obj)

    @app.route("/admin/objects/<object_id>/archive", methods=["POST"])
    @role_required("admin", "curator")
    def archive_object_route(object_id):
        action = request.form.get("action", "archive")
        do_archive = action != "restore"
        ok = archive_object(app.db_manager.db, object_id, archive=do_archive)
        if ok:
            flash(
                f"Object {object_id} {'archived' if do_archive else 'restored to Digital Vault'}.",
                "info",
            )
        else:
            flash("Object not found.", "danger")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/objects/<object_id>/delete", methods=["POST"])
    @role_required("admin")
    def delete_object_route(object_id):
        ok = delete_object(app.db_manager, object_id)
        if ok:
            flash(f"Object {object_id} and associated archive records permanently deleted.", "warning")
        else:
            flash("Object not found.", "danger")
        return redirect(url_for("admin_dashboard"))

    # =========================================================================
    # PAGE 6: DIGITAL MUSEUM COLLECTION
    # =========================================================================
    @app.route("/museum")
    def museum_page():
        db = app.db_manager.db
        search = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        period = request.args.get("period", "").strip()
        exhibition_status = request.args.get("status", "").strip()
        evidence_level = request.args.get("evidence", "").strip()
        preservation = request.args.get("condition", "").strip()
        has_3d = request.args.get("has_3d", "").strip()
        sort_by = request.args.get("sort", "newest").strip()

        objects = list_objects(
            db,
            search=search,
            category=category,
            period=period,
            exhibition_status=exhibition_status,
            evidence_level=evidence_level,
            preservation_condition=preservation,
            has_3d=has_3d,
            sort_by=sort_by,
        )
        filters = get_filter_options(db)
        analytics = get_dashboard_analytics(db)
        return render_template(
            "museum.html",
            objects=objects,
            filters=filters,
            analytics=analytics,
            active_filters={
                "q": search,
                "category": category,
                "period": period,
                "status": exhibition_status,
                "evidence": evidence_level,
                "condition": preservation,
                "has_3d": has_3d,
                "sort": sort_by,
            },
        )

    # =========================================================================
    # PAGE 7: OBJECT DETAILS (3D VIEWER + QR LANDING + EMBEDDED RAG CHATBOT)
    # =========================================================================
    @app.route("/object/<object_id>")
    def object_details_page(object_id):
        db = app.db_manager.db
        obj = get_object_by_id(db, object_id, increment_view=True)
        if not obj:
            abort(404)

        scanned_via_qr = request.args.get("src") == "qr"
        if scanned_via_qr:
            record_qr_scan(db, object_id)

        base_url = _current_request_base_url(db)
        if is_public_https_url(base_url):
            qr_doc = db.qr_codes.find_one({"object_id": object_id})
            qr_path = os.path.join(Config.QR_DIR, f"QR_{object_id}.png")
            expected_url = f"{base_url}/object/{object_id}?src=qr"
            if not qr_doc or not os.path.exists(qr_path) or qr_doc.get("target_url") != expected_url:
                qr_doc = generate_object_qr(db, obj, base_url)
            else:
                qr_doc["_id"] = str(qr_doc["_id"])
                qr_doc["mobile_scannable"] = True
                qr_doc.setdefault("instruction", "Scan to Explore SMRITISETHU")
        else:
            qr_doc = generate_object_qr(db, obj, "")

        related = [
            o
            for o in list_objects(db, period=obj.get("period", ""))
            if o["object_id"] != object_id
        ][:3]
        if not related:
            related = [o for o in list_objects(db, sort_by="popular") if o["object_id"] != object_id][:3]

        return render_template(
            "object_details.html",
            obj=obj,
            qr_doc=qr_doc,
            related_objects=related,
            scanned_via_qr=scanned_via_qr,
        )

    # =========================================================================
    # PAGE 8: QR CODE STUDIO (PUBLIC HTTPS ONLY — DOWNLOAD, COPY LINK, PRINT)
    # =========================================================================
    @app.route("/qr-codes")
    @app.route("/admin/qr-codes")
    def qr_codes_page():
        db = app.db_manager.db
        qr_ctx = get_qr_network_context(
            db=db,
            request_host_url=request.host_url,
            forwarded_proto=request.headers.get("X-Forwarded-Proto", ""),
            forwarded_host=request.headers.get("X-Forwarded-Host", ""),
        )
        site_qr = generate_site_qr(db, qr_ctx["active_base_url"])
        qr_list = ensure_all_qr_codes(db, qr_ctx["active_base_url"], force_sync_base=True)
        return render_template(
            "qr_codes.html",
            qr_list=qr_list,
            site_qr=site_qr,
            base_url=qr_ctx["active_base_url"],
            qr_ctx=qr_ctx,
        )

    @app.route("/admin/qr-codes/regenerate", methods=["POST"])
    @role_required("admin", "curator")
    def regenerate_qr_codes():
        db = app.db_manager.db
        custom_base = (request.form.get("base_url") or "").strip()
        target_object_id = (request.form.get("object_id") or "").strip()

        if custom_base:
            try:
                base_url = save_persisted_public_url(db, custom_base)
            except ValueError as exc:
                flash(str(exc), "danger")
                return redirect(url_for("qr_codes_page"))
        else:
            base_url = _current_request_base_url(db)
            if not is_public_https_url(base_url):
                flash(
                    "Cannot generate QR codes without a permanent public HTTPS deployment URL. "
                    "Enter your public https:// domain (no localhost, 127.0.0.1, or private IPs).",
                    "danger",
                )
                return redirect(url_for("qr_codes_page"))

        generate_site_qr(db, base_url)
        if target_object_id:
            obj = get_object_by_id(db, target_object_id)
            if obj:
                generate_object_qr(db, obj, base_url)
                flash(f"Regenerated public HTTPS QR code for {target_object_id} ({base_url}).", "success")
        else:
            objs = list_objects(db, include_archived=False)
            for o in objs:
                generate_object_qr(db, o, base_url)
            flash(
                f"Generated master portal QR + {len(objs)} artifact QR codes for permanent public URL: {base_url}",
                "success",
            )
        return redirect(url_for("qr_codes_page"))

    @app.route("/qr/site/download")
    def download_site_qr_code():
        db = app.db_manager.db
        base_url = _current_request_base_url(db)
        if not is_public_https_url(base_url):
            flash(
                "Configure a permanent public HTTPS deployment URL first before downloading the public QR code.",
                "warning",
            )
            return redirect(url_for("qr_codes_page"))
        png_bytes = render_qr_png_bytes(f"{base_url}/?src=qr", box_size=18)
        return send_file(
            io.BytesIO(png_bytes),
            mimetype="image/png",
            as_attachment=True,
            download_name="SMRITISETU_Explore_Public_QR.png",
        )

    @app.route("/qr/<object_id>/download")
    def download_qr_code(object_id):
        db = app.db_manager.db
        obj = get_object_by_id(db, object_id)
        if not obj:
            abort(404)
        base_url = _current_request_base_url(db)
        if not is_public_https_url(base_url):
            flash(
                "Configure a permanent public HTTPS deployment URL first before downloading QR codes "
                "(localhost and private IP QR codes are disabled).",
                "warning",
            )
            return redirect(url_for("qr_codes_page"))
        png_bytes = render_qr_png_bytes(f"{base_url}/object/{object_id}?src=qr", box_size=16)
        return send_file(
            io.BytesIO(png_bytes),
            mimetype="image/png",
            as_attachment=True,
            download_name=f"SMRITISETU_QR_{object_id}.png",
        )

    @app.route("/api/qr/context")
    def api_qr_context():
        return jsonify(
            get_qr_network_context(
                db=app.db_manager.db,
                request_host_url=request.host_url,
                forwarded_proto=request.headers.get("X-Forwarded-Proto", ""),
                forwarded_host=request.headers.get("X-Forwarded-Host", ""),
            )
        )

    # =========================================================================
    # PAGE 9: AI HERITAGE CHATBOT
    # =========================================================================
    @app.route("/chatbot")
    def chatbot_page():
        db = app.db_manager.db
        objects = list_objects(db, sort_by="name_asc")
        preselected_id = request.args.get("object_id", "").strip()
        ai_mode = (
            f"OpenAI ({Config.OPENAI_MODEL})"
            if Config.OPENAI_API_KEY
            else (f"Gemini ({Config.GEMINI_MODEL})" if Config.GEMINI_API_KEY else "MongoDB Strict Extractive RAG")
        )
        return render_template(
            "chatbot.html",
            objects=objects,
            preselected_id=preselected_id,
            ai_mode=ai_mode,
        )

    # =========================================================================
    # PAGE 10: HISTORICAL TIMELINE & GAP VISUALIZATION
    # =========================================================================
    @app.route("/timeline")
    def timeline_page():
        db = app.db_manager.db
        entries = list(db.historical_timeline.find({}).sort("order_index", 1))
        obj_map = {o["object_id"]: o for o in list_objects(db)}
        for entry in entries:
            entry["_id"] = str(entry["_id"])
            entry["linked_objects"] = [obj_map[oid] for oid in entry.get("linked_object_ids", []) if oid in obj_map]
        discontinuities = build_gap_analysis(db)["timeline_discontinuities"]
        return render_template("timeline.html", timeline_entries=entries, discontinuities=discontinuities)

    # =========================================================================
    # PAGE 11: RESEARCH DASHBOARD (AGENTIC AI HISTORICAL GAP ANALYSIS)
    # =========================================================================
    @app.route("/research")
    def research_dashboard_page():
        db = app.db_manager.db
        latest_report = db.gap_analysis_reports.find_one({}, sort=[("created_at", -1)])
        if latest_report and "agent_activity_log" in latest_report and "ai_mode" in latest_report:
            latest_report["_id"] = str(latest_report["_id"])
        else:
            latest_report = run_research_agent(db, triggered_by="auto_upgrade", create_proposals=False)

        past_reports = list(db.gap_analysis_reports.find({}).sort("created_at", -1).limit(8))
        for r in past_reports:
            r["_id"] = str(r["_id"])

        objects = list_objects(db, sort_by="name_asc")
        pending_count = db.research_findings.count_documents({"status": "pending_review"})
        return render_template(
            "research.html",
            report=latest_report,
            past_reports=past_reports,
            objects=objects,
            pending_count=pending_count,
        )

    # =========================================================================
    # PAGE 12: RESEARCH APPROVAL PAGE (CURATOR VERIFICATION WORKFLOW)
    # =========================================================================
    @app.route("/research/approvals")
    def research_approvals_page():
        db = app.db_manager.db
        status_filter = request.args.get("status", "").strip()
        query = {"status": status_filter} if status_filter else {}
        findings = list(db.research_findings.find(query).sort("created_at", -1))
        for f in findings:
            f["_id"] = str(f["_id"])

        objects = list_objects(db, sort_by="name_asc")
        timeline_entries = list(db.historical_timeline.find({}).sort("order_index", 1))
        for t in timeline_entries:
            t["_id"] = str(t["_id"])

        counts = {
            "pending": db.research_findings.count_documents({"status": "pending_review"}),
            "approved": db.research_findings.count_documents({"status": "approved"}),
            "rejected": db.research_findings.count_documents({"status": "rejected"}),
        }
        return render_template(
            "approvals.html",
            findings=findings,
            objects=objects,
            timeline_entries=timeline_entries,
            counts=counts,
            status_filter=status_filter,
        )

    # =========================================================================
    # MEDIA STREAMING (MONGODB GRIDFS)
    # =========================================================================
    @app.route("/media/<file_id>")
    def serve_gridfs_media(file_id):
        try:
            grid_file = app.db_manager.get_media(file_id)
            data = grid_file.read()
            filename = getattr(grid_file, "filename", file_id) or file_id
            mimetype = getattr(grid_file, "content_type", None)
            if not mimetype or mimetype == "application/octet-stream":
                if filename.lower().endswith(".glb"):
                    mimetype = "model/gltf-binary"
                elif filename.lower().endswith(".gltf"):
                    mimetype = "model/gltf+json"
                else:
                    mimetype = mimetypes.guess_type(filename)[0] or "application/octet-stream"
            return send_file(
                io.BytesIO(data),
                mimetype=mimetype,
                download_name=filename,
            )
        except Exception:
            abort(404)

    # =========================================================================
    # RESTFUL APIs
    # =========================================================================
    @app.route("/api/health")
    def api_health():
        return jsonify({"app": Config.APP_NAME, "database": app.db_manager.health_info()})

    @app.route("/api/objects")
    def api_list_objects():
        objects = list_objects(
            app.db_manager.db,
            search=request.args.get("q", ""),
            category=request.args.get("category", ""),
            period=request.args.get("period", ""),
            exhibition_status=request.args.get("status", ""),
            evidence_level=request.args.get("evidence", ""),
            preservation_condition=request.args.get("condition", ""),
            has_3d=request.args.get("has_3d", ""),
            sort_by=request.args.get("sort", "newest"),
        )
        return jsonify({"count": len(objects), "objects": objects})

    @app.route("/api/objects/<object_id>")
    def api_get_object(object_id):
        obj = get_object_by_id(app.db_manager.db, object_id)
        if not obj:
            return jsonify({"error": "Object not found"}), 404
        return jsonify(obj)

    @app.route("/api/analytics")
    def api_analytics():
        return jsonify(get_dashboard_analytics(app.db_manager.db))

    @app.route("/api/chatbot", methods=["POST"])
    def api_chatbot():
        data = request.get_json(silent=True) or request.form
        question = (data.get("question") or "").strip()
        object_id = (data.get("object_id") or "").strip() or None
        session_id = (data.get("session_id") or "").strip() or None
        language = (data.get("language") or "en").strip().lower()
        if language not in ("en", "te", "hi"):
            language = "en"

        result = ask_heritage_assistant(
            app.db_manager.db,
            question=question,
            object_id=object_id,
            session_id=session_id,
            language=language,
        )
        if "error" in result:
            return jsonify(result), 400
        return jsonify(result)

    @app.route("/api/chatbot/history")
    def api_chatbot_history():
        session_id = request.args.get("session_id", "").strip()
        if not session_id:
            return jsonify({"messages": []})
        msgs = list(
            app.db_manager.db.chatbot_conversations.find({"session_id": session_id}).sort("created_at", 1).limit(30)
        )
        for m in msgs:
            m["_id"] = str(m["_id"])
        return jsonify({"messages": msgs})

    @app.route("/api/research/run", methods=["POST"])
    @role_required("admin", "curator")
    def api_run_research_agent():
        user = get_current_user()
        data = request.get_json(silent=True) or request.form
        create_proposals = str(data.get("create_proposals", "true")).lower() != "false"
        target_object_id = (data.get("target_object_id") or "").strip() or None
        report = run_research_agent(
            app.db_manager.db,
            triggered_by=user["username"],
            create_proposals=create_proposals,
            target_object_id=target_object_id,
        )
        if request.is_json:
            return jsonify(report)
        flash(
            f"Agentic AI Research Report {report['report_id']} ({report['scope']}) completed — "
            f"{report['proposals_queued']} AI proposal(s) queued for curator verification.",
            "success",
        )
        return redirect(url_for("research_dashboard_page"))

    @app.route("/api/research/reports/<report_id>/export")
    def api_export_report(report_id):
        fmt = request.args.get("format", "json").lower()
        report = app.db_manager.db.gap_analysis_reports.find_one({"report_id": report_id})
        if not report:
            abort(404)
        report["_id"] = str(report["_id"])

        if fmt == "markdown" or fmt == "md":
            m = report.get("summary_metrics", {})
            ai_mode = report.get("ai_mode", {})
            lines = [
                f"# SMRITISETU Historical Gap Analysis Report ({report['report_id']})",
                f"- **Scope:** {report.get('scope', 'Full Museum Archive')}",
                f"- **Generated At:** {report.get('created_at', '')}",
                f"- **Triggered By:** {report.get('triggered_by', '')}",
                f"- **AI Execution Mode:** {ai_mode.get('mode_label', 'Local Archive Agent')}",
                f"- **Integrity Statement:** {report.get('integrity_statement', '')}",
                "",
                "## Executive Brief",
                report.get("executive_brief", ""),
                "",
                "## Summary Metrics",
                f"- Objects Analyzed: {m.get('objects_analyzed', 0)}",
                f"- Average Metadata Completeness: {m.get('avg_metadata_completeness', 0)}%",
                f"- Average Evidence Confidence: {m.get('avg_evidence_confidence', 0)}/100",
                f"- Critical Priority Objects: {m.get('critical_priority_objects', 0)}",
                f"- High Priority Objects: {m.get('high_priority_objects', 0)}",
                f"- Conflicting Historical Claims: {m.get('conflicting_claims_detected', 0)}",
                f"- Explicit Timeline Gaps: {m.get('explicit_timeline_gaps', 0)}",
                f"- Chronological Voids (>60 yrs): {m.get('computed_chronological_voids', 0)}",
                "",
                "## Agent Activity Log",
            ]
            for log in report.get("agent_activity_log", []):
                lines.append(
                    f"- **[{log.get('timestamp', '')}] Stage {log.get('stage', '')} (`{log.get('tool_name', '')}`)**: "
                    f"{log.get('outcome', '')}"
                )
            lines.append("")
            lines.append("## Priority Research Queue")
            for item in report.get("priority_queue", []):
                lines.append(
                    f"### {item['object_id']} — {item['name']} (Priority: {item['priority_tier']} {item['priority_score']}/100)"
                )
                lines.append(
                    f"- Evidence Classification: {item['evidence_classification']} "
                    f"(Confidence: {item.get('evidence_confidence_score', 'N/A')}/100)"
                )
                lines.append(f"- Missing Fields: {', '.join(item['missing_fields']) or 'None'}")
                if item.get("conflicting_interpretations"):
                    lines.append(f"- Conflicting Claims: {item['conflicting_interpretations']}")
                lines.append(f"- Recommendations: {'; '.join(item['recommendations'])}")
                lines.append("")

            lines.append("## Visible Historical Timeline Gaps (Unbridged)")
            for g in report.get("timeline_discontinuities", {}).get("explicit_timeline_gaps", []):
                lines.append(f"- **{g['period_name']}** ({g['date_range']}): {g.get('missing_information', '')}")

            md_text = "\n".join(lines)
            return Response(
                md_text,
                mimetype="text/markdown; charset=utf-8",
                headers={"Content-Disposition": f"attachment; filename=SMRITISETU_{report_id}.md"},
            )

        return Response(
            json.dumps(report, indent=2),
            mimetype="application/json",
            headers={"Content-Disposition": f"attachment; filename=SMRITISETU_{report_id}.json"},
        )

    @app.route("/api/research/findings", methods=["POST"])
    @role_required("admin", "curator")
    def api_submit_finding():
        user = get_current_user()
        data = request.get_json(silent=True) or request.form
        if not (data.get("target_id") and data.get("proposed_content")):
            if request.is_json:
                return jsonify({"error": "Target ID and proposed content are required."}), 400
            flash("Please select a target and provide research notes/evidence.", "danger")
            return redirect(request.referrer or url_for("research_approvals_page"))

        finding = submit_research_finding(app.db_manager.db, data, submitted_by=user["username"])
        if request.is_json:
            return jsonify(finding), 201
        flash(
            f"Research finding {finding['finding_id']} submitted for curator verification before publishing.",
            "success",
        )
        return redirect(url_for("research_approvals_page"))

    @app.route("/api/research/findings/<finding_id>/review", methods=["POST"])
    @role_required("admin", "curator")
    def api_review_finding(finding_id):
        user = get_current_user()
        data = request.get_json(silent=True) or request.form
        decision = (data.get("decision") or "").strip().lower()
        notes = (data.get("curator_notes") or "").strip()

        result, err = review_research_finding(
            app.db_manager.db,
            finding_id=finding_id,
            decision=decision,
            curator_username=user["username"],
            curator_notes=notes,
        )
        if err:
            if request.is_json:
                return jsonify({"error": err}), 400
            flash(err, "danger")
            return redirect(url_for("research_approvals_page"))

        if request.is_json:
            return jsonify(result)
        msg = f"Finding {finding_id} marked as {decision.upper()}."
        if result.get("published_target"):
            msg += f" Verified data published to {result['published_target']}."
        flash(msg, "success" if decision == "approved" else "warning")
        return redirect(url_for("research_approvals_page"))

    @app.route("/api/feedback", methods=["POST"])
    def api_submit_feedback():
        data = request.get_json(silent=True) or request.form
        comment = (data.get("comment") or "").strip()
        if not comment:
            if request.is_json:
                return jsonify({"error": "Feedback comment cannot be empty."}), 400
            flash("Please write a short feedback message before submitting.", "warning")
            return redirect(request.referrer or url_for("index"))

        try:
            rating = max(1, min(5, int(data.get("rating", 5))))
        except ValueError:
            rating = 5

        doc = {
            "visitor_name": (data.get("visitor_name") or "Anonymous Visitor").strip()[:80],
            "object_id": (data.get("object_id") or "").strip(),
            "rating": rating,
            "comment": comment[:1000],
            "language": (data.get("language") or "en").strip()[:8],
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        res = app.db_manager.db.visitor_feedback.insert_one(doc)
        doc["_id"] = str(res.inserted_id)
        if request.is_json:
            return jsonify({"status": "saved", "feedback": doc}), 201
        flash("Thank you! Your visitor feedback has been recorded for our museum curators.", "success")
        return redirect(request.referrer or url_for("index"))

    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Resource not found"}), 404
        return (
            render_template(
                "base.html",
                error_title="404 — Artifact or Page Not Found",
                error_message="The requested historical record or page could not be located in the SMRITISETU vault.",
            ),
            404,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=Config.PORT, debug=True)
