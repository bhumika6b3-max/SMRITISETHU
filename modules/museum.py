"""
Module: Museum Collection Management, Media Upload Validation, Search/Filter/Sort & Analytics
"""

import re
import uuid
from datetime import datetime, timezone
from werkzeug.utils import secure_filename
from config import Config


EVIDENCE_RANK_MAP = {item["key"]: item["rank"] for item in Config.EVIDENCE_LEVELS}


def allowed_file(filename: str, allowed_set: set) -> bool:
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in allowed_set


def generate_unique_object_id(db) -> str:
    year = datetime.now(timezone.utc).year
    for _ in range(25):
        suffix = uuid.uuid4().hex[:5].upper()
        candidate = f"SMR-{year}-{suffix}"
        if not db.historical_objects.find_one({"object_id": candidate}):
            return candidate
    return f"SMR-{year}-{uuid.uuid4().hex[:8].upper()}"


def sanitize_object_id(raw_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "", (raw_id or "").strip().upper())
    return cleaned[:32]


def _parse_int(val, default=None):
    if val is None or str(val).strip() == "":
        return default
    try:
        return int(str(val).strip())
    except ValueError:
        return default


def _parse_lines(raw_text: str) -> list:
    if not raw_text:
        return []
    return [line.strip() for line in raw_text.splitlines() if line.strip()]


def _parse_csv(raw_text: str) -> list:
    if not raw_text:
        return []
    return [part.strip() for part in raw_text.split(",") if part.strip()]


def _parse_references_text(raw_text: str) -> list:
    """
    Parse line-delimited references formatted as:
    Title | Author | Year | Primary/Secondary | Citation
    (Or plain title/citation text).
    """
    refs = []
    for line in _parse_lines(raw_text):
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 2:
            refs.append(
                {
                    "title": parts[0],
                    "author": parts[1] if len(parts) > 1 and parts[1] else "Archival Source",
                    "year": parts[2] if len(parts) > 2 else "",
                    "source_type": parts[3] if len(parts) > 3 and parts[3] in ("Primary", "Secondary") else "Secondary",
                    "citation": parts[4] if len(parts) > 4 else "",
                }
            )
        else:
            refs.append(
                {
                    "title": line,
                    "author": "Archival Source",
                    "year": "",
                    "source_type": "Secondary",
                    "citation": line,
                }
            )
    return refs


def _parse_hotspots_text(raw_text: str) -> list:
    """
    Parse line-delimited 3D hotspots formatted as:
    Label | x y z | Detail description
    """
    hotspots = []
    for line in _parse_lines(raw_text):
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 3:
            hotspots.append(
                {
                    "label": parts[0],
                    "position": parts[1],
                    "normal": "0 1 0",
                    "detail": parts[2],
                }
            )
    return hotspots


def sync_object_knowledge_records(db, obj: dict):
    """Synchronize historical_documents and historical_sources collections for RAG and Gap Analysis."""
    now = datetime.now(timezone.utc).isoformat()
    object_id = obj["object_id"]
    content = (
        f"Object: {obj.get('name', '')} ({object_id}). "
        f"Category: {obj.get('category', '')}. "
        f"Period: {obj.get('period', '')} ({obj.get('estimated_date', '')}). "
        f"Origin: {obj.get('origin', 'Unknown')}. "
        f"Discovery Location: {obj.get('discovery_location', 'Unknown')}. "
        f"Creator: {obj.get('creator', 'Unknown')}. "
        f"Materials: {', '.join(obj.get('materials', []))}. "
        f"Exhibition Status: {obj.get('exhibition_status', '')}. "
        f"Preservation Condition: {obj.get('preservation_condition', '')}. "
        f"Evidence Classification: {obj.get('evidence_classification', 'Uncertain')}. "
        f"Historical Importance: {obj.get('historical_importance', '')} "
        f"Cultural Significance: {obj.get('cultural_significance', '')} "
        f"Verified Facts: {' '.join(obj.get('verified_facts', []))} "
        f"Archaeological Evidence: {obj.get('archaeological_evidence', '')} "
        f"Researcher Observations: {obj.get('researcher_observations', '')} "
        f"Conflicting Interpretations: {obj.get('conflicting_interpretations', '')} "
        f"Unknown Information: {obj.get('unknown_information', '')}"
    )
    db.historical_documents.update_one(
        {"object_id": object_id, "document_type": "Curatorial Record"},
        {
            "$set": {
                "object_id": object_id,
                "title": f"Curatorial Dossier: {obj.get('name', object_id)}",
                "document_type": "Curatorial Record",
                "evidence_level": obj.get("evidence_classification", "Uncertain"),
                "content": content,
                "is_demonstration": bool(obj.get("is_demonstration", False)),
                "verified": obj.get("evidence_classification") in ("Verified", "Strongly Supported"),
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )

    # Refresh synced sources for this object
    db.historical_sources.delete_many({"object_id": object_id})
    refs = obj.get("references", [])
    if refs:
        db.historical_sources.insert_many(
            [
                {
                    "object_id": object_id,
                    "title": r.get("title", "Untitled Source"),
                    "author": r.get("author", "Unknown"),
                    "year": r.get("year", ""),
                    "source_type": r.get("source_type", "Secondary"),
                    "citation": r.get("citation", ""),
                    "verified": True,
                    "created_at": now,
                }
                for r in refs
            ]
        )


def list_objects(
    db,
    search: str = "",
    category: str = "",
    period: str = "",
    exhibition_status: str = "",
    evidence_level: str = "",
    preservation_condition: str = "",
    has_3d: str = "",
    include_archived: bool = False,
    sort_by: str = "newest",
) -> list:
    query = {}
    if not include_archived:
        query["archived"] = {"$ne": True}

    if category:
        query["category"] = category
    if period:
        query["period"] = period
    if exhibition_status:
        query["exhibition_status"] = exhibition_status
    if evidence_level:
        query["evidence_classification"] = evidence_level
    if preservation_condition:
        query["preservation_condition"] = preservation_condition
    if has_3d == "yes":
        query["model_3d_url"] = {"$nin": ["", None]}
    elif has_3d == "no":
        query["$or"] = [{"model_3d_url": ""}, {"model_3d_url": None}]

    docs = list(db.historical_objects.find(query))

    # Case-insensitive search across multiple fields (works identically in MongoDB & mongomock)
    term = (search or "").strip().lower()
    if term:
        filtered = []
        for obj in docs:
            haystack = " ".join(
                [
                    str(obj.get("object_id", "")),
                    str(obj.get("name", "")),
                    str(obj.get("period", "")),
                    str(obj.get("origin", "")),
                    str(obj.get("discovery_location", "")),
                    str(obj.get("category", "")),
                    " ".join(obj.get("materials", [])),
                    str(obj.get("historical_importance", "")),
                    str(obj.get("cultural_significance", "")),
                ]
            ).lower()
            if term in haystack:
                filtered.append(obj)
        docs = filtered

    # Clean Mongo _id for templates/JSON
    for obj in docs:
        obj["_id"] = str(obj["_id"])

    # Sorting
    if sort_by == "name_asc":
        docs.sort(key=lambda o: o.get("name", "").lower())
    elif sort_by == "name_desc":
        docs.sort(key=lambda o: o.get("name", "").lower(), reverse=True)
    elif sort_by == "oldest":
        docs.sort(key=lambda o: o.get("start_year") if o.get("start_year") is not None else 99999)
    elif sort_by == "chronological_newest":
        docs.sort(key=lambda o: o.get("start_year") if o.get("start_year") is not None else -99999, reverse=True)
    elif sort_by == "evidence":
        docs.sort(key=lambda o: EVIDENCE_RANK_MAP.get(o.get("evidence_classification", "Unknown"), 0), reverse=True)
    elif sort_by == "popular":
        docs.sort(key=lambda o: int(o.get("view_count", 0)), reverse=True)
    else:
        docs.sort(key=lambda o: o.get("created_at", ""), reverse=True)

    return docs


def get_object_by_id(db, object_id: str, increment_view: bool = False):
    obj = db.historical_objects.find_one({"object_id": object_id})
    if not obj:
        return None
    if increment_view:
        db.historical_objects.update_one({"object_id": object_id}, {"$inc": {"view_count": 1}})
        obj["view_count"] = int(obj.get("view_count", 0)) + 1
    obj["_id"] = str(obj["_id"])
    return obj


def handle_media_uploads(db_manager, object_id: str, image_files: list, model_file, uploaded_by: str) -> tuple:
    """Validate and save uploaded images & 3D GLB/GLTF models to MongoDB GridFS."""
    new_images = []
    model_url = None
    model_format = None
    errors = []

    for img_file in image_files or []:
        if not img_file or not img_file.filename:
            continue
        if not allowed_file(img_file.filename, Config.ALLOWED_IMAGE_EXTENSIONS):
            errors.append(f"Unsupported image file: {img_file.filename}. Allowed: PNG, JPG, JPEG, WEBP, GIF.")
            continue
        raw = img_file.read()
        if not raw:
            continue
        safe_name = secure_filename(img_file.filename)
        media_doc = db_manager.store_media(
            data=raw,
            filename=f"{object_id}_{safe_name}",
            content_type=img_file.mimetype or "image/png",
            asset_type="image",
            object_id=object_id,
            caption=safe_name,
            uploaded_by=uploaded_by,
        )
        new_images.append(
            {
                "url": f"/media/{media_doc['file_id']}",
                "file_id": media_doc["file_id"],
                "caption": safe_name,
                "is_primary": False,
            }
        )

    if model_file and model_file.filename:
        if not allowed_file(model_file.filename, Config.ALLOWED_MODEL_EXTENSIONS):
            errors.append("Unsupported 3D model format. Only .glb and .gltf files are accepted.")
        else:
            raw_model = model_file.read()
            if raw_model:
                safe_model = secure_filename(model_file.filename)
                ext = safe_model.rsplit(".", 1)[1].lower()
                content_type = "model/gltf-binary" if ext == "glb" else "model/gltf+json"
                media_doc = db_manager.store_media(
                    data=raw_model,
                    filename=f"{object_id}_{safe_model}",
                    content_type=content_type,
                    asset_type="model_3d",
                    object_id=object_id,
                    caption=f"3D Scan ({ext.upper()})",
                    uploaded_by=uploaded_by,
                )
                model_url = f"/media/{media_doc['file_id']}"
                model_format = ext

    return new_images, model_url, model_format, errors


def create_object(db_manager, form_data: dict, image_files: list, model_file, created_by: str) -> tuple:
    db = db_manager.db
    name = (form_data.get("name") or "").strip()
    if not name:
        return None, ["Object name is required."]

    custom_id = sanitize_object_id(form_data.get("object_id", ""))
    object_id = custom_id if custom_id else generate_unique_object_id(db)
    if db.historical_objects.find_one({"object_id": object_id}):
        return None, [f"Object ID '{object_id}' already exists. Please choose a unique ID."]

    new_images, model_url, model_format, upload_errors = handle_media_uploads(
        db_manager, object_id, image_files, model_file, created_by
    )
    if upload_errors:
        return None, upload_errors

    if new_images:
        new_images[0]["is_primary"] = True

    now = datetime.now(timezone.utc).isoformat()
    doc = {
        "object_id": object_id,
        "name": name,
        "category": (form_data.get("category") or "Sculpture").strip(),
        "period": (form_data.get("period") or "Unknown Period").strip(),
        "estimated_date": (form_data.get("estimated_date") or "Unknown").strip(),
        "start_year": _parse_int(form_data.get("start_year")),
        "end_year": _parse_int(form_data.get("end_year")),
        "date_certainty": (form_data.get("date_certainty") or "").strip(),
        "origin": (form_data.get("origin") or "Unknown").strip(),
        "discovery_location": (form_data.get("discovery_location") or "Unknown").strip(),
        "creator": (form_data.get("creator") or "Unknown").strip(),
        "materials": _parse_csv(form_data.get("materials", "")),
        "dimensions": (form_data.get("dimensions") or "").strip(),
        "historical_importance": (form_data.get("historical_importance") or "").strip(),
        "cultural_significance": (form_data.get("cultural_significance") or "").strip(),
        "preservation_condition": (form_data.get("preservation_condition") or "Good").strip(),
        "exhibition_status": (form_data.get("exhibition_status") or "Digital Vault Only").strip(),
        "gallery_location": (form_data.get("gallery_location") or "Digital Reserve Vault").strip(),
        "evidence_classification": (form_data.get("evidence_classification") or "Uncertain").strip(),
        "verified_facts": _parse_lines(form_data.get("verified_facts", "")),
        "archaeological_evidence": (form_data.get("archaeological_evidence") or "").strip(),
        "researcher_observations": (form_data.get("researcher_observations") or "").strip(),
        "conflicting_interpretations": (form_data.get("conflicting_interpretations") or "").strip(),
        "unknown_information": (form_data.get("unknown_information") or "").strip(),
        "images": new_images,
        "model_3d_url": model_url or "",
        "model_3d_format": model_format or "",
        "model_3d_hotspots": _parse_hotspots_text(form_data.get("model_3d_hotspots", "")),
        "references": _parse_references_text(form_data.get("references_text", "")),
        "is_demonstration": form_data.get("is_demonstration") == "on",
        "demonstration_notice": (
            "Demonstration record entered for educational showcase."
            if form_data.get("is_demonstration") == "on"
            else ""
        ),
        "archived": form_data.get("exhibition_status") == "Archived",
        "view_count": 0,
        "created_by": created_by,
        "created_at": now,
        "updated_at": now,
    }

    db.historical_objects.insert_one(doc)
    sync_object_knowledge_records(db, doc)
    doc["_id"] = str(doc["_id"])
    return doc, []


def update_object(db_manager, object_id: str, form_data: dict, image_files: list, model_file, updated_by: str) -> tuple:
    db = db_manager.db
    existing = db.historical_objects.find_one({"object_id": object_id})
    if not existing:
        return None, ["Historical object not found."]

    name = (form_data.get("name") or "").strip()
    if not name:
        return None, ["Object name is required."]

    new_images, model_url, model_format, upload_errors = handle_media_uploads(
        db_manager, object_id, image_files, model_file, updated_by
    )
    if upload_errors:
        return None, upload_errors

    images = list(existing.get("images", []))
    if new_images:
        images.extend(new_images)
        if not any(i.get("is_primary") for i in images):
            images[0]["is_primary"] = True

    final_model_url = existing.get("model_3d_url", "")
    final_model_format = existing.get("model_3d_format", "")
    if form_data.get("remove_model_3d") == "on":
        final_model_url = ""
        final_model_format = ""
    if model_url:
        final_model_url = model_url
        final_model_format = model_format

    exhibition_status = (form_data.get("exhibition_status") or existing.get("exhibition_status", "Digital Vault Only")).strip()
    updates = {
        "name": name,
        "category": (form_data.get("category") or existing.get("category", "Sculpture")).strip(),
        "period": (form_data.get("period") or existing.get("period", "Unknown Period")).strip(),
        "estimated_date": (form_data.get("estimated_date") or "").strip(),
        "start_year": _parse_int(form_data.get("start_year")),
        "end_year": _parse_int(form_data.get("end_year")),
        "date_certainty": (form_data.get("date_certainty") or "").strip(),
        "origin": (form_data.get("origin") or "Unknown").strip(),
        "discovery_location": (form_data.get("discovery_location") or "Unknown").strip(),
        "creator": (form_data.get("creator") or "Unknown").strip(),
        "materials": _parse_csv(form_data.get("materials", "")),
        "dimensions": (form_data.get("dimensions") or "").strip(),
        "historical_importance": (form_data.get("historical_importance") or "").strip(),
        "cultural_significance": (form_data.get("cultural_significance") or "").strip(),
        "preservation_condition": (form_data.get("preservation_condition") or "Good").strip(),
        "exhibition_status": exhibition_status,
        "gallery_location": (form_data.get("gallery_location") or "").strip(),
        "evidence_classification": (form_data.get("evidence_classification") or "Uncertain").strip(),
        "verified_facts": _parse_lines(form_data.get("verified_facts", "")),
        "archaeological_evidence": (form_data.get("archaeological_evidence") or "").strip(),
        "researcher_observations": (form_data.get("researcher_observations") or "").strip(),
        "conflicting_interpretations": (form_data.get("conflicting_interpretations") or "").strip(),
        "unknown_information": (form_data.get("unknown_information") or "").strip(),
        "images": images,
        "model_3d_url": final_model_url,
        "model_3d_format": final_model_format,
        "model_3d_hotspots": _parse_hotspots_text(form_data.get("model_3d_hotspots", "")),
        "references": _parse_references_text(form_data.get("references_text", "")),
        "is_demonstration": form_data.get("is_demonstration") == "on",
        "archived": exhibition_status == "Archived",
        "updated_by": updated_by,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    db.historical_objects.update_one({"object_id": object_id}, {"$set": updates})
    updated_doc = db.historical_objects.find_one({"object_id": object_id})
    sync_object_knowledge_records(db, updated_doc)
    updated_doc["_id"] = str(updated_doc["_id"])
    return updated_doc, []


def archive_object(db, object_id: str, archive: bool = True) -> bool:
    status = "Archived" if archive else "Digital Vault Only"
    res = db.historical_objects.update_one(
        {"object_id": object_id},
        {
            "$set": {
                "archived": archive,
                "exhibition_status": status,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        },
    )
    return res.matched_count > 0


def delete_object(db_manager, object_id: str) -> bool:
    db = db_manager.db
    existing = db.historical_objects.find_one({"object_id": object_id})
    if not existing:
        return False
    for img in existing.get("images", []):
        if img.get("file_id"):
            db_manager.delete_media(img["file_id"])
    db.historical_objects.delete_one({"object_id": object_id})
    db.historical_documents.delete_many({"object_id": object_id})
    db.historical_sources.delete_many({"object_id": object_id})
    db.qr_codes.delete_many({"object_id": object_id})
    return True


def get_filter_options(db) -> dict:
    objs = list(db.historical_objects.find({"archived": {"$ne": True}}))
    periods = sorted({o.get("period", "") for o in objs if o.get("period")})
    categories = sorted({o.get("category", "") for o in objs if o.get("category")} | set(Config.CATEGORIES))
    return {
        "periods": periods,
        "categories": categories,
        "exhibition_statuses": Config.EXHIBITION_STATUSES,
        "preservation_conditions": Config.PRESERVATION_CONDITIONS,
        "evidence_levels": Config.EVIDENCE_LEVELS,
    }


def get_dashboard_analytics(db) -> dict:
    all_objs = list(db.historical_objects.find({}))
    active_objs = [o for o in all_objs if not o.get("archived")]

    physical = sum(1 for o in active_objs if o.get("exhibition_status") == "Physical Exhibition")
    digital_only = sum(1 for o in active_objs if o.get("exhibition_status") != "Physical Exhibition")
    with_3d = sum(1 for o in active_objs if o.get("model_3d_url"))
    archived = sum(1 for o in all_objs if o.get("archived"))
    fragile_or_critical = sum(
        1 for o in active_objs if o.get("preservation_condition") in ("Fragile", "Critical", "Under Conservation")
    )

    by_evidence = {lvl["key"]: 0 for lvl in Config.EVIDENCE_LEVELS}
    by_condition = {}
    by_category = {}
    by_period = {}

    for o in active_objs:
        ev = o.get("evidence_classification", "Unknown")
        by_evidence[ev] = by_evidence.get(ev, 0) + 1
        cond = o.get("preservation_condition", "Good")
        by_condition[cond] = by_condition.get(cond, 0) + 1
        cat = o.get("category", "Uncategorized")
        by_category[cat] = by_category.get(cat, 0) + 1
        per = o.get("period", "Unknown")
        by_period[per] = by_period.get(per, 0) + 1

    qr_docs = list(db.qr_codes.find({}))
    total_qr_scans = sum(int(q.get("scan_count", 0)) for q in qr_docs)
    total_views = sum(int(o.get("view_count", 0)) for o in all_objs)

    pending_approvals = db.research_findings.count_documents({"status": "pending_review"})
    total_chat_turns = db.chatbot_conversations.count_documents({})
    total_gaps = db.historical_timeline.count_documents({"status": "missing_gap"})
    feedback_count = db.visitor_feedback.count_documents({})

    total_active = len(active_objs)
    digital_share_pct = round((digital_only / total_active) * 100, 1) if total_active else 0.0
    physical_share_pct = round((physical / total_active) * 100, 1) if total_active else 0.0

    return {
        "total_objects": total_active,
        "total_including_archived": len(all_objs),
        "physical_exhibition": physical,
        "digital_vault": digital_only,
        "digital_share_pct": digital_share_pct,
        "physical_share_pct": physical_share_pct,
        "with_3d_models": with_3d,
        "without_3d_models": total_active - with_3d,
        "archived_count": archived,
        "conservation_alerts": fragile_or_critical,
        "qr_generated": len(qr_docs),
        "total_qr_scans": total_qr_scans,
        "total_views": total_views,
        "pending_approvals": pending_approvals,
        "total_chat_turns": total_chat_turns,
        "timeline_gaps": total_gaps,
        "feedback_count": feedback_count,
        "by_evidence": by_evidence,
        "by_condition": by_condition,
        "by_category": by_category,
        "by_period": by_period,
    }
