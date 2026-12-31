"""
Module 6: AI Historical Heritage Assistant (RAG-Grounded, Anti-Hallucination, Multilingual)
Workflow: User Question -> Retrieve MongoDB Historical Documents -> Generate Grounded Answer -> Display with Sources
"""

import uuid
from datetime import datetime, timezone
import requests
from config import Config
from modules.rag import HeritageRAGRetriever


LANGUAGE_LABELS = {
    "en": "English",
    "te": "Telugu (తెలుగు)",
    "hi": "Hindi (हिन्दी)",
}


def _call_llm_if_available(question: str, context_blocks: str, language: str = "en"):
    """Call OpenAI or Gemini API when API keys are configured in .env; strictly grounded in context."""
    lang_name = LANGUAGE_LABELS.get(language, "English")
    system_prompt = (
        "You are SMRITISETU's Historical Heritage Assistant. "
        "Answer ONLY using the provided museum archive documents retrieved from MongoDB. "
        "Strict rules:\n"
        "1. NEVER invent historical facts, dates, creators, or connections not in the context.\n"
        "2. Clearly separate Verified/Supported Facts from Conflicting Interpretations/Theories.\n"
        "3. Explicitly admit when information is unknown or missing from the museum records.\n"
        "4. Cite the exact Object IDs and Source Titles provided in the context.\n"
        "5. If a record is marked as a Demonstration Record, mention that transparently.\n"
        f"6. Respond clearly in {lang_name}."
    )
    user_prompt = f"Museum Archive Context:\n{context_blocks}\n\nVisitor Question: {question}"

    if Config.OPENAI_API_KEY:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=Config.OPENAI_API_KEY)
            resp = client.chat.completions.create(
                model=Config.OPENAI_MODEL,
                temperature=0.1,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            return resp.choices[0].message.content.strip(), f"LLM RAG ({Config.OPENAI_MODEL})"
        except Exception:
            pass

    if Config.GEMINI_API_KEY:
        try:
            endpoint = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{Config.GEMINI_MODEL}:generateContent?key={Config.GEMINI_API_KEY}"
            )
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}],
                    }
                ],
                "generationConfig": {"temperature": 0.1},
            }
            r = requests.post(endpoint, json=payload, timeout=15)
            if r.status_code == 200:
                data = r.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return text.strip(), f"LLM RAG ({Config.GEMINI_MODEL})"
        except Exception:
            pass

    return None, None


def _synthesize_grounded_answer(question: str, retrieved: list, language: str = "en") -> dict:
    """
    Strictly grounded extractive RAG synthesizer driven 100% by retrieved MongoDB records.
    Never invents facts; separates verified facts, interpretations/theories, and unknowns.
    """
    q = (question or "").lower()
    if not retrieved:
        no_match = {
            "en": (
                "No verified records in the SMRITISETU MongoDB museum archive match your question. "
                "To avoid fabricating historical facts, I cannot guess beyond our documented collection. "
                "Try asking about a specific catalogued object, historical period, material, or select an object from the dropdown."
            ),
            "te": (
                "మీ ప్రశ్నకు సరిపోయే ధృవీకరించబడిన రికార్డులు SMRITISETU మ్యూజియం ఆర్కైవ్‌లో కనుగొనబడలేదు. "
                "చారిత్రక వాస్తవాలను ఊహించకుండా ఉండటానికి, దయచేసి మ్యూజియం కేటలాగ్‌లోని నిర్దిష్ట వస్తువును ఎంచుకుని అడగండి."
            ),
            "hi": (
                "SMRITISETU संग्रहालय अभिलेखागार में आपके प्रश्न से मेल खाने वाला कोई सत्यापित रिकॉर्ड नहीं मिला। "
                "ऐतिहासिक तथ्यों की कल्पना से बचने के लिए, कृपया सूचीबद्ध किसी विशिष्ट वस्तु या कालखंड के बारे में पूछें।"
            ),
        }
        return {
            "answer": no_match.get(language, no_match["en"]),
            "facts": [],
            "theories": [],
            "unknowns": ["No matching archive record found for this query."],
            "sources": [],
            "engine": "MongoDB Strict Extractive RAG",
        }

    primary = retrieved[0]
    facts = []
    theories = []
    unknowns = []
    sources = []

    for ch in retrieved:
        sources.append(
            {
                "object_id": ch.get("object_id", ""),
                "title": ch.get("title", ""),
                "evidence_level": ch.get("evidence_level", "Uncertain"),
                "score": ch.get("score", 0.0),
                "references": ch.get("references", []),
                "is_demonstration": ch.get("is_demonstration", False),
            }
        )

    if primary["source_kind"] == "historical_object":
        obj = primary["structured"]
        oid = obj.get("object_id", "")
        name = obj.get("name", oid)
        period = obj.get("period", "Unknown")
        est_date = obj.get("estimated_date", "Unknown")
        origin = obj.get("origin", "Unknown")
        discovery = obj.get("discovery_location", "Unknown")
        creator = obj.get("creator", "Unknown")
        materials = ", ".join(obj.get("materials", [])) or "Not documented"
        ev_level = obj.get("evidence_classification", "Uncertain")

        # Collect structured evidence tiers
        for vf in obj.get("verified_facts", []):
            facts.append(vf)
        if obj.get("conflicting_interpretations"):
            theories.append(obj["conflicting_interpretations"])
        if obj.get("unknown_information"):
            unknowns.append(obj["unknown_information"])

        sections = []
        # Intent-aware grounded answer built exclusively from MongoDB fields
        if any(k in q for k in ("unknown", "missing", "uncertain", "gap", "don't know", "not known")):
            sections.append(
                f"For **{name}** (`{oid}`, Evidence Level: **{ev_level}**), the museum archive explicitly records the following gaps and unknowns:\n"
                f"- **Unknown / Missing Information:** {obj.get('unknown_information') or 'No explicit unknowns logged, though new evidence may still emerge.'}\n"
                f"- **Date Certainty:** {obj.get('date_certainty') or 'Not further specified.'}"
            )
            if obj.get("conflicting_interpretations"):
                sections.append(f"- **Unresolved Scholarly Debates:** {obj['conflicting_interpretations']}")
        elif any(k in q for k in ("period", "when", "date", "century", "era", "age", "old")):
            sections.append(
                f"**{name}** (`{oid}`) is catalogued under the **{period}** period, with an estimated creation date of **{est_date}**."
            )
            if obj.get("date_certainty"):
                sections.append(f"**Dating Basis / Certainty:** {obj['date_certainty']} (Evidence Classification: **{ev_level}**).")
            if obj.get("conflicting_interpretations"):
                sections.append(f"**Debates / Theories:** {obj['conflicting_interpretations']}")
        elif any(k in q for k in ("who", "creator", "artist", "made", "craft", "built", "author")):
            sections.append(
                f"**Attributed Creator / Workshop for {name}** (`{oid}`): **{creator}**."
            )
            if "unknown" in creator.lower():
                sections.append(
                    "The museum archive does not identify a named individual creator and avoids speculating beyond documented evidence."
                )
            sections.append(f"**Origin / Discovery Context:** {origin}; found at {discovery}.")
        elif any(k in q for k in ("material", "made of", "composition", "metal", "stone", "clay", "fabric")):
            sections.append(
                f"**Documented Materials for {name}** (`{oid}`): **{materials}**."
            )
            if obj.get("dimensions"):
                sections.append(f"**Dimensions:** {obj['dimensions']}.")
            if obj.get("verified_facts"):
                sections.append(f"**Supporting Technical Observations:** {obj['verified_facts'][0]}")
        elif any(k in q for k in ("evidence", "source", "proof", "verify", "reference", "archaeolog", "support")):
            sections.append(
                f"**Evidence Classification for {name}** (`{oid}`): **{ev_level}**."
            )
            if obj.get("archaeological_evidence"):
                sections.append(f"**Archaeological / Archival Evidence:** {obj['archaeological_evidence']}")
            if obj.get("verified_facts"):
                sections.append("**Verified Facts:** " + " ".join(obj["verified_facts"]))
            if obj.get("conflicting_interpretations"):
                sections.append(f"**Conflicting Interpretations (Theories):** {obj['conflicting_interpretations']}")
        elif any(k in q for k in ("cultural", "significance", "meaning", "ritual", "tradition")):
            sections.append(
                f"**Cultural Significance of {name}** (`{oid}`): {obj.get('cultural_significance') or 'Not yet documented in archive.'}"
            )
            if obj.get("historical_importance"):
                sections.append(f"**Historical Importance:** {obj['historical_importance']}")
        elif any(k in q for k in ("important", "importance", "why", "value", "history")):
            sections.append(
                f"**Historical Importance of {name}** (`{oid}`): {obj.get('historical_importance') or 'Not yet documented.'}"
            )
            if obj.get("cultural_significance"):
                sections.append(f"**Cultural Context:** {obj['cultural_significance']}")
        elif any(k in q for k in ("where", "location", "origin", "found", "display", "gallery", "vault")):
            sections.append(
                f"**Origin & Discovery of {name}** (`{oid}`):\n"
                f"- **Origin:** {origin}\n"
                f"- **Discovery Location:** {discovery}\n"
                f"- **Current Exhibition Status:** {obj.get('exhibition_status')} ({obj.get('gallery_location', 'Museum Archive')})\n"
                f"- **Preservation Condition:** {obj.get('preservation_condition')}"
            )
        else:
            # General comprehensive grounded overview
            sections.append(
                f"**{name}** (`{oid}`) is a **{obj.get('category', 'heritage')}** object belonging to the **{period}** "
                f"(estimated **{est_date}**), classified with **{ev_level}** evidence."
            )
            sections.append(
                f"**Origin & Materials:** {origin} | Materials: {materials} | Creator: {creator}."
            )
            if obj.get("historical_importance"):
                sections.append(f"**Historical Importance:** {obj['historical_importance']}")
            if obj.get("cultural_significance"):
                sections.append(f"**Cultural Significance:** {obj['cultural_significance']}")
            if obj.get("unknown_information"):
                sections.append(f"**What Remains Unknown:** {obj['unknown_information']}")

        if obj.get("is_demonstration"):
            sections.append(
                "_Transparency Note: This entry is a clearly labeled Demonstration Record in SMRITISETU for educational/platform preview._"
            )

        if language == "te":
            sections.insert(
                0,
                f"📌 **తెలుగు సారాంశం ({oid}):** ఈ సమాచారం SMRITISETU MongoDB మ్యూజియం ఆర్కైవ్ నుండి తీసుకోబడింది (ఆధార స్థాయి: **{ev_level}**).",
            )
        elif language == "hi":
            sections.insert(
                0,
                f"📌 **हिन्दी सारांश ({oid}):** यह उत्तर SMRITISETU MongoDB संग्रहालय अभिलेख से सत्यापित जानकारी पर आधारित है (साक्ष्य स्तर: **{ev_level}**)।",
            )

        answer_text = "\n\n".join(sections)
    else:
        # Timeline or standalone document chunk matched
        tl = primary["structured"]
        answer_text = (
            f"**{primary['title']}** ({primary.get('period', '')}) — Evidence Level: **{primary['evidence_level']}**.\n\n"
            f"{tl.get('summary') or tl.get('content', '')}\n\n"
            f"**Available Evidence:** {tl.get('available_evidence', 'See cited archive records.')}\n\n"
            f"**Missing Information / Gaps:** {tl.get('missing_information', 'Not specified.')}"
        )
        if tl.get("conflicting_interpretations"):
            theories.append(tl["conflicting_interpretations"])
        if tl.get("missing_information"):
            unknowns.append(tl["missing_information"])

    return {
        "answer": answer_text,
        "facts": facts,
        "theories": theories,
        "unknowns": unknowns,
        "sources": sources,
        "engine": "MongoDB Strict Extractive RAG",
    }


def ask_heritage_assistant(
    db,
    question: str,
    object_id: str = None,
    session_id: str = None,
    language: str = "en",
) -> dict:
    """Execute full RAG pipeline and log conversation in MongoDB `chatbot_conversations`."""
    clean_q = (question or "").strip()
    if not clean_q:
        return {"error": "Please enter a question about a historical object or period."}

    sid = session_id or uuid.uuid4().hex[:12]
    retriever = HeritageRAGRetriever(db)
    retrieved = retriever.retrieve(clean_q, object_id=object_id or None, top_k=3)

    # Try external LLM API with strict RAG context first (if API keys are configured)
    context_blocks = "\n\n---\n\n".join(
        f"[{c['chunk_id']} | Evidence: {c['evidence_level']} | Demo: {c['is_demonstration']} | Sources: {', '.join(c['references']) or 'None logged'}]\n{c['text']}"
        for c in retrieved
    )
    llm_answer, llm_engine = (None, None)
    if retrieved:
        llm_answer, llm_engine = _call_llm_if_available(clean_q, context_blocks, language=language)

    extractive = _synthesize_grounded_answer(clean_q, retrieved, language=language)
    if llm_answer:
        result = {
            "session_id": sid,
            "answer": llm_answer,
            "facts": extractive["facts"],
            "theories": extractive["theories"],
            "unknowns": extractive["unknowns"],
            "sources": extractive["sources"],
            "engine": llm_engine,
            "language": language,
            "object_id": object_id or "",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    else:
        result = {
            "session_id": sid,
            **extractive,
            "language": language,
            "object_id": object_id or "",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    # Persist conversation turn in MongoDB
    db.chatbot_conversations.insert_one(
        {
            "session_id": sid,
            "object_id": object_id or None,
            "language": language,
            "question": clean_q,
            "answer": result["answer"],
            "engine": result["engine"],
            "retrieved_sources": [
                {"object_id": s["object_id"], "title": s["title"], "evidence_level": s["evidence_level"]}
                for s in result["sources"]
            ],
            "created_at": result["timestamp"],
        }
    )

    return result
