"""
Module 7 & 8: Historical Gap Detection, Dynamic Priority Scoring, Evidence Confidence,
Timeline Discontinuities & Cross-Record Conflict Analysis.
Never fabricates historical connections; surfaces missing records and contradictions transparently.
"""

from config import Config

EVIDENCE_PENALTY = {
    "Verified": 0,
    "Strongly Supported": 8,
    "Probable": 20,
    "Uncertain": 36,
    "Unknown": 48,
}

EVIDENCE_BASE_CONFIDENCE = {
    "Verified": 94,
    "Strongly Supported": 80,
    "Probable": 58,
    "Uncertain": 32,
    "Unknown": 12,
}


def _is_missing(value) -> bool:
    if value is None:
        return True
    if isinstance(value, list):
        return len(value) == 0
    s = str(value).strip().lower()
    return s in ("", "unknown", "n/a", "none", "tbd", "unrecorded", "unknown period", "unknown scribe")


def audit_object_gaps(obj: dict) -> dict:
    """
    Inspect a single historical object record for:
      - Metadata completeness
      - Missing historical evidence
      - Quantitative evidence confidence assessment
      - Conflicting scholarly claims
      - Dynamic weighted priority scoring with transparent breakdown
    """
    missing_fields = []
    recommendations = []

    ev_class = obj.get("evidence_classification", "Unknown")
    evidence_weight = EVIDENCE_PENALTY.get(ev_class, 35)
    chronology_gap = 0
    provenance_gap = 0
    attribution_gap = 0
    source_deficit = 0
    conflict_weight = 0
    digitization_gap = 0
    conservation_urgency = 0

    # 1. Chronology check
    if obj.get("start_year") is None or obj.get("end_year") is None or "uncertain" in str(obj.get("estimated_date", "")).lower():
        missing_fields.append("Exact/Verified Chronological Date Range")
        recommendations.append("Conduct radiocarbon (AMS), thermoluminescence, or comparative typological dating.")
        chronology_gap = 14

    # 2. Provenance & findspot check
    if _is_missing(obj.get("origin")) or "tentative" in str(obj.get("origin", "")).lower():
        missing_fields.append("Verified Geographical Origin")
        recommendations.append("Cross-reference regional petrographic, metallurgical, or stylistic provenance databases.")
        provenance_gap += 10

    if _is_missing(obj.get("discovery_location")) or "unprovenanced" in str(obj.get("discovery_location", "")).lower():
        missing_fields.append("Stratigraphic Discovery Location")
        recommendations.append("Investigate accession ledgers and regional excavation archives to recover findspot context.")
        provenance_gap += 12

    # 3. Creator / workshop attribution
    if _is_missing(obj.get("creator")) or "unknown" in str(obj.get("creator", "")).lower():
        missing_fields.append("Creator / Workshop Attribution")
        recommendations.append("Inspect workshop marks, inscriptions, or guild seals for attribution clues.")
        attribution_gap = 6

    # 4. Primary & secondary source audit
    refs = obj.get("references", [])
    primary_refs = [r for r in refs if str(r.get("source_type", "")).lower() == "primary"]
    secondary_refs = [r for r in refs if str(r.get("source_type", "")).lower() != "primary"]
    if not refs:
        missing_fields.append("Historical References & Citations")
        recommendations.append("Attach verified primary archaeological reports or peer-reviewed secondary studies.")
        source_deficit += 20
    elif not primary_refs:
        missing_fields.append("Primary Archival / Archaeological Source")
        recommendations.append("Locate primary excavation logs, epigraphic rubbings, or laboratory assay reports.")
        source_deficit += 10

    if _is_missing(obj.get("archaeological_evidence")) or "no verified" in str(obj.get("archaeological_evidence", "")).lower():
        missing_fields.append("Archaeological Context")
        source_deficit += 8

    # 5. Conflicting historical interpretations
    has_conflict = bool(
        obj.get("conflicting_interpretations")
        and not str(obj.get("conflicting_interpretations", "")).strip().lower().startswith("none")
    )
    if has_conflict:
        recommendations.append("Convene specialist peer review to evaluate competing scholarly interpretations.")
        conflict_weight = 10

    # 6. 3D digitization & conservation risk
    if not obj.get("model_3d_url"):
        missing_fields.append("Interactive 3D Digital Scan (GLB/GLTF)")
        recommendations.append(
            "Evaluate non-contact photogrammetry/structured-light scanning if preservation condition permits."
        )
        digitization_gap = 5

    condition = obj.get("preservation_condition", "Good")
    if condition in ("Fragile", "Critical", "Under Conservation"):
        recommendations.append("Prioritize urgent digital documentation & preventive conservation monitoring.")
        conservation_urgency = 10 if condition == "Critical" else 7

    score_breakdown = {
        "evidence_weight": evidence_weight,
        "chronology_gap": chronology_gap,
        "provenance_gap": provenance_gap,
        "attribution_gap": attribution_gap,
        "source_deficit": source_deficit,
        "conflict_weight": conflict_weight,
        "digitization_gap": digitization_gap,
        "conservation_urgency": conservation_urgency,
    }
    score = min(100, sum(score_breakdown.values()))

    if score >= 70:
        priority = "Critical"
    elif score >= 45:
        priority = "High"
    elif score >= 25:
        priority = "Medium"
    else:
        priority = "Low"

    # Quantitative Evidence Confidence Assessment (0-100)
    confidence = EVIDENCE_BASE_CONFIDENCE.get(ev_class, 25)
    confidence += min(10, len(primary_refs) * 6 + len(secondary_refs) * 2)
    confidence -= 10 if has_conflict else 0
    confidence -= 8 if chronology_gap > 0 else 0
    confidence -= 10 if provenance_gap >= 12 else 0
    confidence = max(5, min(98, confidence))

    # Metadata completeness ratio (out of 10 key curatorial dimensions)
    total_dims = 10
    present_dims = sum(
        [
            not _is_missing(obj.get("period")),
            obj.get("start_year") is not None and obj.get("end_year") is not None,
            not _is_missing(obj.get("origin")),
            not _is_missing(obj.get("discovery_location")),
            not _is_missing(obj.get("creator")),
            bool(obj.get("materials")),
            bool(obj.get("verified_facts")),
            not _is_missing(obj.get("archaeological_evidence")),
            bool(refs),
            bool(obj.get("images")),
        ]
    )
    completeness_pct = round((present_dims / total_dims) * 100)

    # Structured multi-phase investigation plan
    investigation_plan = []
    if source_deficit > 0:
        investigation_plan.append(
            {
                "phase": "Phase 1 · Archival Verification",
                "task": "Retrieve primary excavation logs, accession registers, or peer-reviewed epigraphic corpora.",
                "urgency": "Immediate" if source_deficit >= 18 else "Standard",
            }
        )
    if chronology_gap > 0 or provenance_gap > 0:
        investigation_plan.append(
            {
                "phase": "Phase 2 · Scientific & Provenance Assay",
                "task": "Schedule non-destructive material/dating tests (XRF, AMS radiocarbon, or petrographic comparison).",
                "urgency": "High",
            }
        )
    if has_conflict:
        investigation_plan.append(
            {
                "phase": "Phase 3 · Scholarly Conflict Adjudication",
                "task": "Document competing interpretations side-by-side and request specialist peer review.",
                "urgency": "Medium",
            }
        )
    if conservation_urgency > 0 or digitization_gap > 0:
        investigation_plan.append(
            {
                "phase": "Phase 4 · Preventive Digitization",
                "task": "Assess safe non-contact photography or 3D scanning consistent with conservation stability.",
                "urgency": "Immediate" if conservation_urgency >= 10 else "Planned",
            }
        )

    return {
        "object_id": obj.get("object_id"),
        "name": obj.get("name"),
        "category": obj.get("category", ""),
        "period": obj.get("period"),
        "estimated_date": obj.get("estimated_date", "Unknown"),
        "evidence_classification": ev_class,
        "evidence_confidence_score": confidence,
        "metadata_completeness_pct": completeness_pct,
        "preservation_condition": condition,
        "verified_facts_count": len(obj.get("verified_facts", [])),
        "primary_sources_count": len(primary_refs),
        "secondary_sources_count": len(secondary_refs),
        "existing_references": [
            f"{r.get('title', 'Untitled')} ({r.get('author', 'Unknown')}, {r.get('year', 'n.d.')}) [{r.get('source_type', 'Secondary')}]"
            for r in refs
        ],
        "missing_fields": missing_fields,
        "unknown_information": obj.get("unknown_information", ""),
        "conflicting_interpretations": obj.get("conflicting_interpretations", "") if has_conflict else "",
        "has_conflict": has_conflict,
        "priority_score": score,
        "priority_tier": priority,
        "score_breakdown": score_breakdown,
        "recommendations": list(dict.fromkeys(recommendations)),
        "investigation_plan": investigation_plan,
    }


def detect_timeline_discontinuities(db) -> dict:
    """
    Compare chronological periods & dated objects in MongoDB to pinpoint visible historical gaps.
    Explicitly highlights disconnected periods instead of inventing bridges.
    """
    timeline_docs = list(db.historical_timeline.find({}).sort("order_index", 1))
    explicit_gaps = []
    computed_gaps = []
    uncertain_periods = []

    for tl in timeline_docs:
        status = tl.get("status", "verified")
        if status == "missing_gap":
            explicit_gaps.append(
                {
                    "timeline_id": tl.get("timeline_id"),
                    "period_name": tl.get("period_name"),
                    "date_range": tl.get("date_range"),
                    "start_year": tl.get("start_year"),
                    "end_year": tl.get("end_year"),
                    "span_years": abs((tl.get("end_year") or 0) - (tl.get("start_year") or 0)),
                    "missing_information": tl.get("missing_information", ""),
                    "linked_object_ids": tl.get("linked_object_ids", []),
                }
            )
        elif status == "uncertain" or tl.get("evidence_classification") in ("Probable", "Uncertain", "Unknown"):
            uncertain_periods.append(
                {
                    "timeline_id": tl.get("timeline_id"),
                    "period_name": tl.get("period_name"),
                    "date_range": tl.get("date_range"),
                    "evidence_classification": tl.get("evidence_classification"),
                    "conflicting_interpretations": tl.get("conflicting_interpretations", ""),
                }
            )

    dated_objects = [
        o
        for o in db.historical_objects.find({"archived": {"$ne": True}})
        if o.get("start_year") is not None and o.get("end_year") is not None
    ]
    dated_objects.sort(key=lambda o: o["start_year"])

    for idx in range(len(dated_objects) - 1):
        curr_obj = dated_objects[idx]
        next_obj = dated_objects[idx + 1]
        gap_years = next_obj["start_year"] - curr_obj["end_year"]
        if gap_years > 60:
            computed_gaps.append(
                {
                    "from_object": f"{curr_obj['name']} ({curr_obj['object_id']})",
                    "from_period": curr_obj.get("period", ""),
                    "from_end_year": curr_obj["end_year"],
                    "to_object": f"{next_obj['name']} ({next_obj['object_id']})",
                    "to_period": next_obj.get("period", ""),
                    "to_start_year": next_obj["start_year"],
                    "gap_years": gap_years,
                    "note": (
                        f"Chronological void of {gap_years} years with no documented museum objects bridging "
                        f"these periods. Do not assume continuous cultural transmission without new evidence."
                    ),
                }
            )

    return {
        "explicit_timeline_gaps": explicit_gaps,
        "computed_object_gaps": computed_gaps,
        "uncertain_periods": uncertain_periods,
        "total_periods": len(timeline_docs),
    }


def build_gap_analysis(db, target_object_id: str = None) -> dict:
    """Run complete evidence gap, confidence, conflict, and dynamic priority analysis across MongoDB."""
    query = {"archived": {"$ne": True}}
    if target_object_id:
        query["object_id"] = target_object_id
    objects = list(db.historical_objects.find(query))
    audits = [audit_object_gaps(o) for o in objects]
    audits.sort(key=lambda a: a["priority_score"], reverse=True)

    conflicts = [
        {
            "object_id": a["object_id"],
            "name": a["name"],
            "period": a["period"],
            "evidence_classification": a["evidence_classification"],
            "confidence_score": a["evidence_confidence_score"],
            "conflict": a["conflicting_interpretations"],
        }
        for a in audits
        if a["has_conflict"]
    ]

    discontinuities = detect_timeline_discontinuities(db)

    critical_count = sum(1 for a in audits if a["priority_tier"] == "Critical")
    high_count = sum(1 for a in audits if a["priority_tier"] == "High")
    missing_sources_count = sum(
        1
        for a in audits
        if "Historical References & Citations" in a["missing_fields"]
        or "Primary Archival / Archaeological Source" in a["missing_fields"]
    )
    avg_confidence = round(sum(a["evidence_confidence_score"] for a in audits) / len(audits), 1) if audits else 0.0
    avg_completeness = round(sum(a["metadata_completeness_pct"] for a in audits) / len(audits), 1) if audits else 0.0

    return {
        "summary_metrics": {
            "objects_analyzed": len(audits),
            "critical_priority_objects": critical_count,
            "high_priority_objects": high_count,
            "conflicting_claims_detected": len(conflicts),
            "explicit_timeline_gaps": len(discontinuities["explicit_timeline_gaps"]),
            "computed_chronological_voids": len(discontinuities["computed_object_gaps"]),
            "objects_missing_primary_sources": missing_sources_count,
            "avg_evidence_confidence": avg_confidence,
            "avg_metadata_completeness": avg_completeness,
        },
        "priority_queue": audits,
        "conflicts": conflicts,
        "timeline_discontinuities": discontinuities,
    }
