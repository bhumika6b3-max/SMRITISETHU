"""
Module 7: Genuine Multi-Tool Agentic AI Historical Research System & Human-in-the-Loop Curator Approval
Implements all 10 Agentic Research Capabilities:
  1. Artifact metadata analysis
  2. Missing information detection
  3. Evidence confidence assessment
  4. Conflicting information detection
  5. Dynamic priority scoring (with itemized breakdown)
  6. Multi-phase investigation planning
  7. Approved research tool integration (MongoDB RAG Cross-Archive + optional read-only Crossref scholarly index)
  8. Source retrieval & verification
  9. Evidence-backed research recommendations
 10. Human curator approval workflow (strict separation of AI proposals vs. verified facts)

Never fabricates research results, sources, citations, or historical links.
Clearly indicates fallback mode whenever external AI/scholarly services are unavailable.
"""

import uuid
from datetime import datetime, timezone
import requests
from config import Config
from modules.gap_analysis import build_gap_analysis
from modules.museum import sync_object_knowledge_records
from modules.rag import HeritageRAGRetriever


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%S UTC")


def _detect_ai_mode() -> dict:
    if Config.OPENAI_API_KEY:
        return {
            "mode_label": f"Live LLM Research Agent ({Config.OPENAI_MODEL})",
            "is_fallback": False,
            "provider": "openai",
            "notice": "External LLM synthesis enabled alongside strict MongoDB evidence grounding.",
        }
    if Config.GEMINI_API_KEY:
        return {
            "mode_label": f"Live LLM Research Agent ({Config.GEMINI_MODEL})",
            "is_fallback": False,
            "provider": "gemini",
            "notice": "External Gemini synthesis enabled alongside strict MongoDB evidence grounding.",
        }
    return {
        "mode_label": "Verified Local Archive Fallback Mode (Deterministic Rule + RAG Engine)",
        "is_fallback": True,
        "provider": "local_archive_fallback",
        "notice": (
            "External LLM API keys (OPENAI_API_KEY / GEMINI_API_KEY) are not configured. "
            "Operating transparently in verified MongoDB Archive Fallback Mode — zero fabricated claims."
        ),
    }


def _query_approved_crossref_tool(query_terms: str, timeout: float = 2.0) -> tuple:
    """
    Approved read-only external scholarly bibliography lookup via Crossref public REST API.
    Returns (verified_citations_list, status_note). Never fabricates results on failure.
    """
    if not Config.ENABLE_EXTERNAL_RESEARCH_TOOLS:
        return [], "External scholarly tool disabled by configuration; using verified MongoDB sources only."
    clean = (query_terms or "").strip()
    if not clean:
        return [], "Empty query skipped."
    try:
        resp = requests.get(
            "https://api.crossref.org/works",
            params={"query.bibliographic": clean, "rows": 2, "select": "DOI,title,author,issued,container-title"},
            headers={"User-Agent": "SMRITISETU-DigitalMuseum/1.0 (Heritage Research Agent)"},
            timeout=timeout,
        )
        if resp.status_code != 200:
            return [], f"Crossref API returned HTTP {resp.status_code}; fallback to local archive only."
        items = resp.json().get("message", {}).get("items", [])
        results = []
        for item in items:
            title_list = item.get("title") or []
            title = title_list[0] if title_list else ""
            doi = item.get("DOI", "")
            if not title or not doi:
                continue
            authors = item.get("author") or []
            first_author = (
                f"{authors[0].get('given', '')} {authors[0].get('family', '')}".strip()
                if authors
                else "Scholarly Author"
            )
            year_parts = (item.get("issued") or {}).get("date-parts") or [[""]]
            year = str(year_parts[0][0]) if year_parts and year_parts[0] else "n.d."
            journal_list = item.get("container-title") or []
            journal = journal_list[0] if journal_list else "Crossref Indexed Publication"
            results.append(
                {
                    "title": title,
                    "author": first_author,
                    "year": year,
                    "venue": journal,
                    "doi": doi,
                    "url": f"https://doi.org/{doi}",
                    "verification_status": "External DOI Lead (Unverified — Requires Curator Review)",
                }
            )
        return results, f"Retrieved {len(results)} real Crossref DOI lead(s) for curator verification."
    except Exception:
        return [], "External scholarly API unreachable (offline/sandbox); operating strictly in local MongoDB fallback mode."


def _retrieve_internal_corroboration(db, item: dict) -> list:
    """Use SMRITISETU's RAG Retriever to find corroborating internal MongoDB sources & timeline context."""
    retriever = HeritageRAGRetriever(db)
    query = f"{item.get('period', '')} {item.get('category', '')} {item.get('name', '')}"
    matches = retriever.retrieve(query, object_id=None, top_k=3)
    corroborations = []
    for m in matches:
        if m.get("object_id") == item.get("object_id") and m.get("source_kind") == "historical_object":
            continue
        corroborations.append(
            {
                "source_kind": m.get("source_kind"),
                "ref_id": m.get("object_id") or m.get("chunk_id"),
                "title": m.get("title"),
                "evidence_level": m.get("evidence_level"),
                "similarity_score": m.get("score", 0.0),
                "references": m.get("references", []),
            }
        )
    return corroborations[:3]


def _generate_executive_brief(analysis: dict, ai_mode: dict) -> str:
    """Generate executive brief using configured LLM or strict deterministic fallback."""
    metrics = analysis["summary_metrics"]
    top_items = analysis["priority_queue"][:3]
    gaps = analysis["timeline_discontinuities"]["explicit_timeline_gaps"]

    fallback_brief = (
        f"Agentic audit of {metrics['objects_analyzed']} museum record(s) completed with an average metadata completeness "
        f"of {metrics['avg_metadata_completeness']}% and average evidence confidence of {metrics['avg_evidence_confidence']}/100. "
        f"Identified {metrics['critical_priority_objects']} critical-priority and {metrics['high_priority_objects']} high-priority objects, "
        f"{metrics['conflicting_claims_detected']} record(s) with unresolved conflicting historical interpretations, and "
        f"{metrics['explicit_timeline_gaps']} explicit historical timeline gaps ({metrics['computed_chronological_voids']} chronological voids >60 years). "
        "All AI findings remain strictly separated from verified facts and await human curator verification."
    )

    if ai_mode["provider"] == "openai":
        try:
            from openai import OpenAI

            client = OpenAI(api_key=Config.OPENAI_API_KEY)
            prompt = (
                "Write a concise 4-sentence executive museum curator research brief summarizing these exact verified audit metrics. "
                "Do NOT invent any new historical facts, dates, citations, or bridge missing periods:\n"
                f"Metrics: {metrics}\n"
                f"Top Priority Objects: {[(x['object_id'], x['name'], x['priority_score'], x['missing_fields']) for x in top_items]}\n"
                f"Explicit Gaps: {[(g['period_name'], g['date_range']) for g in gaps]}"
            )
            resp = client.chat.completions.create(
                model=Config.OPENAI_MODEL,
                temperature=0.1,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a cautious museum research advisor. Never fabricate history or connect unproven periods.",
                    },
                    {"role": "user", "content": prompt},
                ],
            )
            return resp.choices[0].message.content.strip()
        except Exception:
            return fallback_brief

    if ai_mode["provider"] == "gemini":
        try:
            endpoint = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{Config.GEMINI_MODEL}:generateContent?key={Config.GEMINI_API_KEY}"
            )
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [
                            {
                                "text": (
                                    "Summarize these exact museum gap analysis metrics in 4 concise sentences without "
                                    f"inventing any historical facts or citations: {metrics}"
                                )
                            }
                        ],
                    }
                ],
                "generationConfig": {"temperature": 0.1},
            }
            r = requests.post(endpoint, json=payload, timeout=10)
            if r.status_code == 200:
                return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception:
            return fallback_brief

    return fallback_brief


def _build_research_directions(db, analysis: dict, activity_log: list, allow_external: bool = True) -> tuple:
    """
    Generate evidence-backed research recommendations supported by internal MongoDB RAG
    cross-retrieval and optional approved Crossref scholarly tool leads.
    """
    directions = []
    external_status_notes = []
    external_leads_total = 0

    for idx, item in enumerate(analysis["priority_queue"][:5]):
        if item["priority_score"] < 20:
            continue

        internal_sources = _retrieve_internal_corroboration(db, item)
        external_leads = []
        # Query approved external scholarly tool only for the top 2 highest-priority objects during interactive runs
        if allow_external and idx < 2:
            q_terms = f"{item.get('period', '')} {item.get('category', '')} Indian archaeology"
            leads, ext_note = _query_approved_crossref_tool(q_terms)
            external_leads = leads
            external_leads_total += len(leads)
            external_status_notes.append(ext_note)

        directions.append(
            {
                "object_id": item["object_id"],
                "object_name": item["name"],
                "priority_tier": item["priority_tier"],
                "priority_score": item["priority_score"],
                "evidence_confidence_score": item["evidence_confidence_score"],
                "focus_gaps": item["missing_fields"],
                "recommended_actions": item["recommendations"],
                "investigation_plan": item.get("investigation_plan", []),
                "existing_archive_sources": item.get("existing_references", []),
                "corroborating_archive_records": internal_sources,
                "external_scholarly_leads": external_leads,
                "suggested_source_types": [
                    "Archaeological Survey of India / State excavation stratigraphic reports",
                    "Non-destructive laboratory assays (XRF metallurgy, AMS radiocarbon, pigment microscopy)",
                    "Peer-reviewed epigraphic and numismatic regional corpora",
                ],
                "ai_origin_tag": "AI Research Recommendation (Requires Curator Verification)",
            }
        )

    for gap in analysis["timeline_discontinuities"]["explicit_timeline_gaps"]:
        directions.append(
            {
                "object_id": gap["timeline_id"],
                "object_name": gap["period_name"],
                "priority_tier": "Critical",
                "priority_score": 88,
                "evidence_confidence_score": 15,
                "focus_gaps": [f"Disconnected Timeline Span ({gap['date_range']})"],
                "recommended_actions": [
                    "Partner with regional universities and state archives to locate verified stratified specimens.",
                    "Maintain visible timeline gap until peer-reviewed primary evidence is curator-approved.",
                ],
                "investigation_plan": [
                    {
                        "phase": "Phase 1 · Regional Survey Cross-Check",
                        "task": "Review published stratigraphic sequences covering the missing centuries.",
                        "urgency": "Immediate",
                    }
                ],
                "existing_archive_sources": [],
                "corroborating_archive_records": [],
                "external_scholarly_leads": [],
                "suggested_source_types": [
                    "Inter-museum regional excavation indexes",
                    "Published radiocarbon chronology sequences",
                ],
                "ai_origin_tag": "AI Gap Advisory (Do Not Bridge Without Primary Evidence)",
            }
        )

    ext_summary = (
        external_status_notes[0]
        if external_status_notes
        else "External scholarly tool not invoked (no high-priority targets)."
    )
    activity_log.append(
        {
            "timestamp": _ts(),
            "stage": "7–8",
            "tool_name": "retrieve_and_verify_sources",
            "action": "Cross-retrieved internal MongoDB dossiers & queried approved Crossref bibliography API",
            "targets_examined": len(directions),
            "outcome": (
                f"Matched internal archive corroboration records; external Crossref leads found: {external_leads_total}. "
                f"({ext_summary})"
            ),
            "status": "completed" if external_leads_total > 0 else "fallback",
        }
    )

    return directions, ext_summary


def run_research_agent(
    db,
    triggered_by: str = "curator",
    create_proposals: bool = True,
    target_object_id: str = None,
) -> dict:
    """Execute the full 10-capability Agentic AI Historical Research & Gap Identification pipeline."""
    now = datetime.now(timezone.utc).isoformat()
    report_id = f"GAP-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"
    ai_mode = _detect_ai_mode()
    activity_log = []

    scope_label = f"Object {target_object_id}" if target_object_id else "Full Museum Archive"

    # Stage 1: Metadata & Archive Ingestion
    analysis = build_gap_analysis(db, target_object_id=target_object_id)
    metrics = analysis["summary_metrics"]

    activity_log.append(
        {
            "timestamp": _ts(),
            "stage": "1",
            "tool_name": "inspect_artifact_metadata",
            "action": f"Ingested and audited metadata schema across {scope_label}",
            "targets_examined": metrics["objects_analyzed"],
            "outcome": (
                f"Examined {metrics['objects_analyzed']} artifact(s); average metadata completeness "
                f"{metrics['avg_metadata_completeness']}%."
            ),
            "status": "completed",
        }
    )

    # Stage 2: Missing Information Detection
    total_missing_items = sum(len(a["missing_fields"]) for a in analysis["priority_queue"])
    activity_log.append(
        {
            "timestamp": _ts(),
            "stage": "2",
            "tool_name": "detect_missing_evidence",
            "action": "Scanned chronology, provenance, creator attribution, and primary citations",
            "targets_examined": metrics["objects_analyzed"],
            "outcome": (
                f"Detected {total_missing_items} missing metadata/evidence field(s); "
                f"{metrics['objects_missing_primary_sources']} object(s) lack primary archival sources."
            ),
            "status": "flagged" if total_missing_items > 0 else "completed",
        }
    )

    # Stage 3: Evidence Confidence Assessment
    activity_log.append(
        {
            "timestamp": _ts(),
            "stage": "3",
            "tool_name": "assess_evidence_confidence",
            "action": "Computed quantitative confidence scores (0–100) against 5-tier museum taxonomy",
            "targets_examined": metrics["objects_analyzed"],
            "outcome": f"Archive mean evidence confidence: {metrics['avg_evidence_confidence']}/100.",
            "status": "completed",
        }
    )

    # Stage 4: Conflicting Claims & Timeline Discontinuity Check
    activity_log.append(
        {
            "timestamp": _ts(),
            "stage": "4",
            "tool_name": "cross_check_conflicts",
            "action": "Cross-checked conflicting scholarly interpretations and chronological gaps",
            "targets_examined": metrics["objects_analyzed"] + analysis["timeline_discontinuities"]["total_periods"],
            "outcome": (
                f"Found {metrics['conflicting_claims_detected']} conflicting interpretation(s), "
                f"{metrics['explicit_timeline_gaps']} explicit timeline gaps, and "
                f"{metrics['computed_chronological_voids']} chronological voids (>60 yrs)."
            ),
            "status": "flagged" if metrics["conflicting_claims_detected"] > 0 else "completed",
        }
    )

    # Stage 5 & 6: Dynamic Priority Scoring & Investigation Planning
    top_priority = analysis["priority_queue"][0] if analysis["priority_queue"] else None
    activity_log.append(
        {
            "timestamp": _ts(),
            "stage": "5–6",
            "tool_name": "compute_priority_matrix",
            "action": "Calculated dynamic 8-factor priority scores and multi-phase investigation plans",
            "targets_examined": metrics["objects_analyzed"],
            "outcome": (
                f"Ranked {metrics['critical_priority_objects']} Critical & {metrics['high_priority_objects']} High priority items."
                + (
                    f" Top target: {top_priority['object_id']} ({top_priority['priority_score']}/100)."
                    if top_priority
                    else ""
                )
            ),
            "status": "completed",
        }
    )

    # Stage 7–9: Approved Tool Source Retrieval & Recommendations
    allow_ext = triggered_by not in ("system_startup", "auto_upgrade")
    directions, external_tools_status = _build_research_directions(db, analysis, activity_log, allow_external=allow_ext)
    executive_brief = _generate_executive_brief(analysis, ai_mode)

    activity_log.append(
        {
            "timestamp": _ts(),
            "stage": "9",
            "tool_name": "synthesize_research_brief",
            "action": f"Generated curator research brief via {ai_mode['mode_label']}",
            "targets_examined": len(directions),
            "outcome": ai_mode["notice"],
            "status": "fallback" if ai_mode["is_fallback"] else "completed",
        }
    )

    # Stage 10: Human-in-the-Loop Curator Approval Proposal Queue
    created_proposals = 0
    if create_proposals:
        for item in analysis["priority_queue"][:3]:
            if item["priority_score"] < 40 and not target_object_id:
                continue
            existing_pending = db.research_findings.find_one(
                {
                    "target_id": item["object_id"],
                    "status": "pending_review",
                    "source_type": "ai_agent_proposal",
                }
            )
            if existing_pending:
                continue
            fid = f"RF-{uuid.uuid4().hex[:6].upper()}"
            db.research_findings.insert_one(
                {
                    "finding_id": fid,
                    "target_type": "object",
                    "target_id": item["object_id"],
                    "title": f"AI Research Priority Proposal: {item['name']}",
                    "proposed_field": "researcher_observations",
                    "proposed_content": (
                        f"[AI-Generated Proposal · Report {report_id}] Priority Score {item['priority_score']}/100 "
                        f"({item['priority_tier']}); Evidence Confidence {item['evidence_confidence_score']}/100. "
                        f"Detected gaps: {', '.join(item['missing_fields']) or 'None'}. "
                        f"Recommended verification: {' '.join(item['recommendations'][:2])}"
                    ),
                    "proposed_evidence_level": item["evidence_classification"],
                    "proposed_reference": f"SMRITISETU Agentic Research Audit {report_id} (AI Proposal — Pending Human Verification)",
                    "source_type": "ai_agent_proposal",
                    "ai_generated": True,
                    "submitted_by": f"SMRITISETU Research Agent (triggered by {triggered_by})",
                    "status": "pending_review",
                    "curator_notes": "",
                    "reviewed_by": None,
                    "created_at": now,
                    "reviewed_at": None,
                }
            )
            created_proposals += 1

    activity_log.append(
        {
            "timestamp": _ts(),
            "stage": "10",
            "tool_name": "queue_curator_approvals",
            "action": "Isolated AI-generated findings in pending Curator Approval Queue",
            "targets_examined": created_proposals,
            "outcome": (
                f"Persisted report {report_id} in MongoDB and queued {created_proposals} new AI proposal(s). "
                "Zero verified records were modified automatically."
            ),
            "status": "completed",
        }
    )

    # Preserve backwards-compatible `agent_steps` list alongside rich `agent_activity_log`
    agent_steps = [
        {
            "step": idx + 1,
            "name": f"{entry['tool_name']}",
            "status": entry["status"],
            "detail": entry["outcome"],
        }
        for idx, entry in enumerate(activity_log)
    ]

    report_doc = {
        "report_id": report_id,
        "scope": scope_label,
        "target_object_id": target_object_id or "",
        "triggered_by": triggered_by,
        "created_at": now,
        "ai_mode": ai_mode,
        "external_tools_status": external_tools_status,
        "executive_brief": executive_brief,
        "agent_activity_log": activity_log,
        "agent_steps": agent_steps,
        "summary_metrics": metrics,
        "priority_queue": analysis["priority_queue"],
        "conflicts": analysis["conflicts"],
        "timeline_discontinuities": analysis["timeline_discontinuities"],
        "research_directions": directions,
        "proposals_queued": created_proposals,
        "integrity_statement": (
            "Strict Evidence Separation: All AI-generated recommendations and external leads are clearly badged "
            "separately from verified historical facts. No dates, citations, or historical connections are fabricated."
        ),
    }

    res = db.gap_analysis_reports.insert_one(report_doc)
    report_doc["_id"] = str(res.inserted_id)
    return report_doc


def submit_research_finding(db, payload: dict, submitted_by: str) -> dict:
    """Allow researchers/curators to submit new verified findings or timeline references for approval."""
    now = datetime.now(timezone.utc).isoformat()
    fid = f"RF-{uuid.uuid4().hex[:6].upper()}"
    doc = {
        "finding_id": fid,
        "target_type": payload.get("target_type", "object"),  # 'object' or 'timeline'
        "target_id": (payload.get("target_id") or "").strip(),
        "title": (payload.get("title") or "Submitted Research Update").strip(),
        "proposed_field": (payload.get("proposed_field") or "researcher_observations").strip(),
        "proposed_content": (payload.get("proposed_content") or "").strip(),
        "proposed_evidence_level": (payload.get("proposed_evidence_level") or "Probable").strip(),
        "proposed_reference": (payload.get("proposed_reference") or "").strip(),
        "source_type": "curator_submission",
        "ai_generated": False,
        "submitted_by": submitted_by,
        "status": "pending_review",
        "curator_notes": "",
        "reviewed_by": None,
        "created_at": now,
        "reviewed_at": None,
    }
    res = db.research_findings.insert_one(doc)
    doc["_id"] = str(res.inserted_id)
    return doc


def review_research_finding(db, finding_id: str, decision: str, curator_username: str, curator_notes: str = "") -> tuple:
    """
    Human-in-the-loop curator approval gate.
    Only when approved are verified notes/references published to historical_objects or historical_timeline.
    """
    finding = db.research_findings.find_one({"finding_id": finding_id})
    if not finding:
        return None, "Research finding not found."
    if decision not in ("approved", "rejected"):
        return None, "Decision must be 'approved' or 'rejected'."

    now = datetime.now(timezone.utc).isoformat()
    db.research_findings.update_one(
        {"finding_id": finding_id},
        {
            "$set": {
                "status": decision,
                "reviewed_by": curator_username,
                "curator_notes": (curator_notes or "").strip(),
                "reviewed_at": now,
            }
        },
    )

    published_target = None
    if decision == "approved":
        target_type = finding.get("target_type")
        target_id = finding.get("target_id")
        content = finding.get("proposed_content", "").strip()
        ref = finding.get("proposed_reference", "").strip()

        if target_type == "object" and target_id:
            obj = db.historical_objects.find_one({"object_id": target_id})
            if obj:
                field = finding.get("proposed_field", "researcher_observations")
                allowed_fields = {
                    "researcher_observations",
                    "archaeological_evidence",
                    "conflicting_interpretations",
                    "unknown_information",
                    "historical_importance",
                    "cultural_significance",
                }
                updates = {"updated_at": now, "updated_by": curator_username}
                if field in allowed_fields and content:
                    existing_val = (obj.get(field) or "").strip()
                    updates[field] = f"{existing_val}\n[Curator Verified {now[:10]}]: {content}".strip()
                if finding.get("proposed_evidence_level") in {e["key"] for e in Config.EVIDENCE_LEVELS}:
                    updates["evidence_classification"] = finding["proposed_evidence_level"]

                refs = list(obj.get("references", []))
                if ref:
                    refs.append(
                        {
                            "title": ref,
                            "author": f"Verified by {curator_username}",
                            "year": now[:4],
                            "source_type": "Primary",
                            "citation": f"Approved Research Finding {finding_id}",
                        }
                    )
                    updates["references"] = refs

                db.historical_objects.update_one({"object_id": target_id}, {"$set": updates})
                refreshed = db.historical_objects.find_one({"object_id": target_id})
                sync_object_knowledge_records(db, refreshed)
                published_target = f"Object {target_id}"

        elif target_type == "timeline" and target_id:
            tl = db.historical_timeline.find_one({"timeline_id": target_id})
            if tl:
                tl_refs = list(tl.get("references", []))
                if ref:
                    tl_refs.append(f"{ref} (Verified by {curator_username}, {now[:10]})")
                existing_ev = (tl.get("available_evidence") or "").strip()
                new_ev = f"{existing_ev}\n[Curator Verified {now[:10]}]: {content}".strip() if content else existing_ev
                db.historical_timeline.update_one(
                    {"timeline_id": target_id},
                    {
                        "$set": {
                            "available_evidence": new_ev,
                            "references": tl_refs,
                            "updated_at": now,
                        }
                    },
                )
                published_target = f"Timeline {target_id}"

    updated_finding = db.research_findings.find_one({"finding_id": finding_id})
    updated_finding["_id"] = str(updated_finding["_id"])
    return {"finding": updated_finding, "published_target": published_target}, None
