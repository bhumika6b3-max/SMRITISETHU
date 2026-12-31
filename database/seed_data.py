"""
Seeds SMRITISETU MongoDB collections with initial curator/admin accounts and
clearly labeled FICTIONAL DEMONSTRATION historical records so the platform
demonstrates 3D viewing, QR scanning, evidence classification, RAG citations,
and Agentic AI historical gap analysis out of the box.
"""

from datetime import datetime, timezone
import bcrypt
from config import Config
from modules.asset_generator import ensure_demo_assets


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def seed_database(db_manager):
    """Idempotently initialize default accounts, demo objects, docs, sources, timeline, and pending findings."""
    db = db_manager.db
    now = datetime.now(timezone.utc).isoformat()

    # 1. Seed default Admin and Curator accounts if users collection is empty
    if db.users.count_documents({}) == 0:
        db.users.insert_many(
            [
                {
                    "username": "admin",
                    "email": "admin@smritisetu.org",
                    "full_name": "Dr. Ananya Rao (Chief Museum Administrator)",
                    "role": "admin",
                    "password_hash": _hash_password("Admin@123"),
                    "created_at": now,
                    "active": True,
                },
                {
                    "username": "curator",
                    "email": "curator@smritisetu.org",
                    "full_name": "Prof. Vikram Deshmukh (Senior Heritage Curator)",
                    "role": "curator",
                    "password_hash": _hash_password("Curator@123"),
                    "created_at": now,
                    "active": True,
                },
            ]
        )

    # Ensure demo 3D models & images exist on disk
    assets = ensure_demo_assets(Config.IMAGES_DIR, Config.MODELS_DIR)

    # 2. Seed clearly labeled Demonstration Historical Objects
    if db.historical_objects.count_documents({}) == 0:
        demo_objects = [
            {
                "object_id": "SMR-DEMO-001",
                "name": "Megalithic Red-and-Black Ware Urn (Demo Record)",
                "category": "Ceramics & Terracotta",
                "period": "Early Deccan Megalithic",
                "estimated_date": "c. 850–600 BCE",
                "start_year": -850,
                "end_year": -600,
                "date_certainty": "Probable range from stratigraphic comparison",
                "origin": "Upper Krishna–Godavari Basin (Fictional Demonstration Site A)",
                "discovery_location": "Excavation Trench IV, Demonstration Sector, Telangana",
                "creator": "Unknown Megalithic Ceramic Workshop",
                "materials": ["Burnished Terracotta Clay", "Iron-Oxide Slip", "Fine Quartz Temper"],
                "dimensions": "Height: 54 cm, Max Diameter: 38 cm",
                "historical_importance": (
                    "Illustrates inverted-firing kiln control used in Iron Age burials of the Deccan plateau, "
                    "demonstrating how regional craft networks preserved funerary ceramic traditions."
                ),
                "cultural_significance": (
                    "Associated with communal memorial practices and seasonal mortuary rituals. "
                    "Preserved in the Digital Vault because fragile earthenware cannot remain on permanent open display."
                ),
                "preservation_condition": "Fragile",
                "exhibition_status": "Digital Vault Only",
                "gallery_location": "Climate-Controlled Reserve Vault B-14 (Digitally Accessible)",
                "evidence_classification": "Strongly Supported",
                "verified_facts": [
                    "Wheel-thrown body with hand-finished base showing characteristic black interior and red exterior from inverted firing.",
                    "Thermoluminescence sample (Demo Lab Ref TL-402) aligns with mid-first-millennium BCE firing ranges.",
                ],
                "archaeological_evidence": (
                    "Recovered intact beside iron sickles and etched carnelian beads in a stone-circle cist burial context."
                ),
                "researcher_observations": (
                    "Micro-fractures along the shoulder necessitate zero-handling digital preservation via 3D photogrammetry."
                ),
                "conflicting_interpretations": (
                    "Researcher Group A interprets the incised shoulder motif as a clan ownership mark; "
                    "Researcher Group B classifies it as a potter's kiln-batch tally."
                ),
                "unknown_information": (
                    "Exact burial occupant identity, workshop location, and whether the vessel was locally fired or traded remain unknown."
                ),
                "images": [
                    {
                        "url": assets["images"]["SMR-DEMO-001"],
                        "caption": "Archival Demonstration Plate — Megalithic Red-and-Black Ware Urn",
                        "is_primary": True,
                    }
                ],
                "model_3d_url": assets["models"]["SMR-DEMO-001"],
                "model_3d_format": "glb",
                "model_3d_hotspots": [
                    {
                        "label": "Flared Rim",
                        "position": "0.24 0.72 0.10",
                        "normal": "0 1 0",
                        "detail": "Inverted-fired darkened lip preserving traces of fine burnishing.",
                    },
                    {
                        "label": "Shoulder Band",
                        "position": "0.52 0.08 0.10",
                        "normal": "1 0 0",
                        "detail": "Site of debated incised geometric marking.",
                    },
                ],
                "references": [
                    {
                        "title": "Demonstration Field Report: Iron Age Cist Stratigraphy (Fictional Demo Source)",
                        "author": "Deccan Archaeological Survey Demo Archive",
                        "year": "2019",
                        "source_type": "Primary",
                        "citation": "Demo Report Vol. 12, pp. 44–59.",
                    },
                    {
                        "title": "Comparative Inverted-Firing Kiln Technologies in South India (Demo Reference)",
                        "author": "R. Subramanian (Demo Study)",
                        "year": "2021",
                        "source_type": "Secondary",
                        "citation": "Journal of Demo Heritage Studies, 8(2), 112–130.",
                    },
                ],
                "is_demonstration": True,
                "demonstration_notice": (
                    "Fictional Demonstration Record created for SMRITISETU software evaluation; "
                    "not a genuine excavated museum specimen."
                ),
                "archived": False,
                "view_count": 124,
                "created_by": "admin",
                "created_at": now,
                "updated_at": now,
            },
            {
                "object_id": "SMR-DEMO-002",
                "name": "Inscribed Copper Guild Seal (Demo Record)",
                "category": "Numismatics & Seals",
                "period": "Early Historic Trade Era",
                "estimated_date": "c. 150 BCE–120 CE",
                "start_year": -150,
                "end_year": 120,
                "date_certainty": "Verified palaeographic script range",
                "origin": "Eastern Deccan Riverine Trade Corridor (Demonstration Record)",
                "discovery_location": "Riverbank Surface Survey Sector 2, Andhra Pradesh (Demo Site)",
                "creator": "Merchant Guild Foundry (Specific artisan unrecorded)",
                "materials": ["Cast Copper Alloy", "Trace Tin Patina"],
                "dimensions": "Diameter: 6.4 cm, Height with handle: 5.8 cm",
                "historical_importance": (
                    "Demonstrates commercial seal authentication used by inland river-port merchant guilds "
                    "to stamp clay bullae on spice and textile shipments."
                ),
                "cultural_significance": (
                    "Highlights early civic self-governance and literacy among artisan and trade collectives."
                ),
                "preservation_condition": "Good",
                "exhibition_status": "Physical Exhibition",
                "gallery_location": "Main Gallery 1 — Early Trade & Epigraphy Showcase #04",
                "evidence_classification": "Verified",
                "verified_facts": [
                    "Cast in lost-wax bronze/copper alloy with a perforated conical grip for suspension.",
                    "Early Brahmi-style legend along the perimeter verified by independent epigraphic inspection (Demo Ref EP-19).",
                ],
                "archaeological_evidence": (
                    "Matching clay seal impressions were documented in nearby warehouse strata (Demo Stratigraphy Sheet S-7)."
                ),
                "researcher_observations": (
                    "Minor verdigris stabilization completed in 2024; safe for controlled physical showcase display."
                ),
                "conflicting_interpretations": (
                    "Epigraphists debate whether the central emblem represents a cargo vessel or a stylized lotus shrine."
                ),
                "unknown_information": (
                    "The exact name of the presiding guild leader and total geographic reach of the guild remain undetermined."
                ),
                "images": [
                    {
                        "url": assets["images"]["SMR-DEMO-002"],
                        "caption": "Archival Demonstration Plate — Inscribed Copper Guild Seal",
                        "is_primary": True,
                    }
                ],
                "model_3d_url": assets["models"]["SMR-DEMO-002"],
                "model_3d_format": "glb",
                "model_3d_hotspots": [
                    {
                        "label": "Suspension Handle",
                        "position": "0.0 0.54 0.14",
                        "normal": "0 1 0",
                        "detail": "Conical finial used to wear or tie the guild seal securely.",
                    },
                    {
                        "label": "Stamped Rim",
                        "position": "0.60 0.04 0.0",
                        "normal": "1 0 0",
                        "detail": "Raised bezel framing the epigraphic merchant legend.",
                    },
                ],
                "references": [
                    {
                        "title": "Epigraphic Corpus of Deccan Riverine Seals (Demo Volume)",
                        "author": "Dr. M. Narayanan (Demo Archive)",
                        "year": "2018",
                        "source_type": "Primary",
                        "citation": "Demo Epigraphia Series, Entry #19.",
                    }
                ],
                "is_demonstration": True,
                "demonstration_notice": (
                    "Fictional Demonstration Record created for SMRITISETU software evaluation; "
                    "not a genuine museum accession."
                ),
                "archived": False,
                "view_count": 215,
                "created_by": "admin",
                "created_at": now,
                "updated_at": now,
            },
            {
                "object_id": "SMR-DEMO-003",
                "name": "Bilingual River-Port Boundary Stele (Demo Record)",
                "category": "Manuscript & Epigraphy",
                "period": "Early Medieval Deccan",
                "estimated_date": "c. 680–740 CE",
                "start_year": 680,
                "end_year": 740,
                "date_certainty": "Verified via regnal era formula",
                "origin": "Central Deccan Plateau (Demonstration Record)",
                "discovery_location": "Old Irrigation Tank Embankment, Demo District",
                "creator": "Royal Stone-Carving Atelier",
                "materials": ["Fine-Grained Buff Sandstone"],
                "dimensions": "Height: 138 cm, Width: 72 cm, Depth: 24 cm",
                "historical_importance": (
                    "Records tax exemptions for ferrymen and water-tank maintenance, combining Sanskrit invocation "
                    "with vernacular Telugu-Kannada administrative clauses."
                ),
                "cultural_significance": (
                    "Key document for understanding public water governance and multilingual civic communication."
                ),
                "preservation_condition": "Fair",
                "exhibition_status": "Digital Vault Only",
                "gallery_location": "Heavy Epigraphy Reserve Yard R-02 (Digitally Accessible)",
                "evidence_classification": "Verified",
                "verified_facts": [
                    "Contains 14 carved inscription lines in two scripts on the dressed front face.",
                    "Weathering analysis confirms original outdoor placement near a canal sluice.",
                ],
                "archaeological_evidence": (
                    "In-situ mortar footing located during 2020 irrigation desilting survey (Demo Survey S-204)."
                ),
                "researcher_observations": (
                    "Lower three lines suffer from salt efflorescence; 3D structured-light scanning preserves legible relief."
                ),
                "conflicting_interpretations": (
                    "Two translations disagree on whether the land grant covered 12 or 20 measures of wet farmland."
                ),
                "unknown_information": (
                    "The identity of the scribe whose signature mark appears at the eroded bottom corner is unknown."
                ),
                "images": [
                    {
                        "url": assets["images"]["SMR-DEMO-003"],
                        "caption": "Archival Demonstration Plate — Bilingual River-Port Boundary Stele",
                        "is_primary": True,
                    }
                ],
                "model_3d_url": assets["models"]["SMR-DEMO-003"],
                "model_3d_format": "glb",
                "model_3d_hotspots": [
                    {
                        "label": "Stepped Crown",
                        "position": "0.0 0.80 0.12",
                        "normal": "0 1 0",
                        "detail": "Architectural finial signaling royal civic authority.",
                    },
                    {
                        "label": "Bilingual Inscription Bands",
                        "position": "0.0 0.05 0.16",
                        "normal": "0 0 1",
                        "detail": "Alternating Sanskrit invocation and vernacular administrative clauses.",
                    },
                ],
                "references": [
                    {
                        "title": "Hydraulic Grants of the Early Medieval Deccan (Demo Catalogue)",
                        "author": "K. Padmavathi (Demo Press)",
                        "year": "2020",
                        "source_type": "Primary",
                        "citation": "Catalogue Plate 41, pp. 88–94.",
                    }
                ],
                "is_demonstration": True,
                "demonstration_notice": (
                    "Fictional Demonstration Record created for SMRITISETU software evaluation."
                ),
                "archived": False,
                "view_count": 178,
                "created_by": "curator",
                "created_at": now,
                "updated_at": now,
            },
            {
                "object_id": "SMR-DEMO-004",
                "name": "Fluted Basalt Mandapa Capital (Demo Record)",
                "category": "Architectural Fragment",
                "period": "Kakatiya-Era Hydraulic & Temple Period",
                "estimated_date": "c. 1180–1260 CE",
                "start_year": 1180,
                "end_year": 1260,
                "date_certainty": "Strongly supported by architectural typology",
                "origin": "Warangal–Hanamkonda Region Style (Demonstration Record)",
                "discovery_location": "Collapsed Pavilion Mound, Demo Sector 9",
                "creator": "Guild of Master Stone Sculptors (Sthapati Tradition)",
                "materials": ["Polished Dark Deccan Basalt"],
                "dimensions": "Height: 92 cm, Capital Width: 74 cm",
                "historical_importance": (
                    "Showcases precision lathe-turned basalt carving and geometric fluting characteristic of medieval "
                    "pillared halls built alongside major irrigation tanks."
                ),
                "cultural_significance": (
                    "Represents community gathering spaces (mandapas) that hosted music, civic arbitration, and festivals."
                ),
                "preservation_condition": "Good",
                "exhibition_status": "Digital Vault Only",
                "gallery_location": "Stone Storage Annex A-09 (Digitally Accessible)",
                "evidence_classification": "Strongly Supported",
                "verified_facts": [
                    "Carved from monolithic basalt with 12 symmetrical vertical flutes.",
                    "Mortise socket on top confirms structural load-bearing placement beneath a stone lintel.",
                ],
                "archaeological_evidence": (
                    "Excavated alongside matching plinth moldings and lime-mortar bedding layers."
                ),
                "researcher_observations": (
                    "Too heavy (420 kg) for upper-floor gallery display; 3D viewer lets visitors inspect top mortise details."
                ),
                "conflicting_interpretations": (
                    "Art historians debate whether the pavilion was a secular assembly hall or part of a temple gateway."
                ),
                "unknown_information": (
                    "Original patron name and the exact date of the pavilion's structural collapse are unrecorded."
                ),
                "images": [
                    {
                        "url": assets["images"]["SMR-DEMO-004"],
                        "caption": "Archival Demonstration Plate — Fluted Basalt Mandapa Capital",
                        "is_primary": True,
                    }
                ],
                "model_3d_url": assets["models"]["SMR-DEMO-004"],
                "model_3d_format": "glb",
                "model_3d_hotspots": [
                    {
                        "label": "Abacus Block",
                        "position": "0.40 0.68 0.30",
                        "normal": "0 1 0",
                        "detail": "Load-bearing upper collar transferring beam weight evenly.",
                    },
                    {
                        "label": "Twelve-Flute Shaft",
                        "position": "0.33 -0.10 0.10",
                        "normal": "1 0 0",
                        "detail": "Lathe-finished geometric fluting demonstrating high stone-working precision.",
                    },
                ],
                "references": [
                    {
                        "title": "Stone Engineering of Medieval Deccan Mandapas (Demo Monograph)",
                        "author": "Prof. S. Venkatram (Demo Edition)",
                        "year": "2022",
                        "source_type": "Secondary",
                        "citation": "Chapter 4, Figures 18–22.",
                    }
                ],
                "is_demonstration": True,
                "demonstration_notice": (
                    "Fictional Demonstration Record created for SMRITISETU software evaluation."
                ),
                "archived": False,
                "view_count": 162,
                "created_by": "curator",
                "created_at": now,
                "updated_at": now,
            },
            {
                "object_id": "SMR-DEMO-005",
                "name": "Gilded Bronze Ceremonial Kalasha (Demo Record)",
                "category": "Ritual & Ceremonial",
                "period": "Late Deccan Craft Renaissance",
                "estimated_date": "c. 1540–1620 CE",
                "start_year": 1540,
                "end_year": 1620,
                "date_certainty": "Strongly supported by metallurgical assay & style",
                "origin": "Southern Deccan Metalwork Guilds (Demonstration Record)",
                "discovery_location": "Historic Temple Treasury Inventory Transfer (Demo Record)",
                "creator": "Hereditary Panchaloha Foundry",
                "materials": ["High-Tin Bronze", "Mercury-Gilt Gold Wash", "Chased Floral Inlay"],
                "dimensions": "Height: 41 cm, Belly Diameter: 29 cm",
                "historical_importance": (
                    "Demonstrates late medieval metallurgical mastery combining lost-wax casting with fine surface chasing."
                ),
                "cultural_significance": (
                    "Used in consecration ceremonies symbolizing abundance, renewal, and sacred water preservation."
                ),
                "preservation_condition": "Excellent",
                "exhibition_status": "Physical Exhibition",
                "gallery_location": "Main Gallery 2 — Sacred Metallurgy Rotunda #01",
                "evidence_classification": "Verified",
                "verified_facts": [
                    "XRF alloy testing (Demo Assay M-88) identifies 78% copper, 17% tin, and 5% trace metals with surface gilding.",
                    "Continuous temple inventory ledgers document the vessel from the late 17th century onward.",
                ],
                "archaeological_evidence": (
                    "Not archaeologically excavated; provenance documented via archival endowment registers."
                ),
                "researcher_observations": (
                    "Currently on physical display with QR plaque enabling 360-degree close-up inspection of chased bands."
                ),
                "conflicting_interpretations": (
                    "None recorded regarding function; minor scholarly debate on exact decade of re-gilding."
                ),
                "unknown_information": (
                    "The individual donor's name mentioned in an incomplete ledger entry has not been positively matched."
                ),
                "images": [
                    {
                        "url": assets["images"]["SMR-DEMO-005"],
                        "caption": "Archival Demonstration Plate — Gilded Bronze Ceremonial Kalasha",
                        "is_primary": True,
                    }
                ],
                "model_3d_url": assets["models"]["SMR-DEMO-005"],
                "model_3d_format": "glb",
                "model_3d_hotspots": [
                    {
                        "label": "Flared Neck Collar",
                        "position": "0.28 0.66 0.12",
                        "normal": "0 1 0",
                        "detail": "Turned bronze lip preserving traces of original gilding.",
                    },
                    {
                        "label": "Globular Body",
                        "position": "0.56 -0.05 0.08",
                        "normal": "1 0 0",
                        "detail": "Cast high-tin bronze chamber with chased lotus petals.",
                    },
                ],
                "references": [
                    {
                        "title": "Metallurgical Heritage of South Indian Ritual Bronzes (Demo Archive)",
                        "author": "A. Chandrasekhar (Demo Institute)",
                        "year": "2023",
                        "source_type": "Primary",
                        "citation": "Assay Ledger M-88 & Plates 9–11.",
                    }
                ],
                "is_demonstration": True,
                "demonstration_notice": (
                    "Fictional Demonstration Record created for SMRITISETU software evaluation."
                ),
                "archived": False,
                "view_count": 290,
                "created_by": "admin",
                "created_at": now,
                "updated_at": now,
            },
            {
                "object_id": "SMR-DEMO-006",
                "name": "Astronomical Palm-Leaf Folio Fragment (Demo Record)",
                "category": "Manuscript & Epigraphy",
                "period": "Early Medieval Deccan",
                "estimated_date": "c. 800–950 CE (Uncertain copy date)",
                "start_year": 800,
                "end_year": 950,
                "date_certainty": "Probable — later recopying possible",
                "origin": "Eastern Deccan Monastic Library Tradition (Demo Record)",
                "discovery_location": "Private Family Archive Donation, Coastal Andhra (Demo Record)",
                "creator": "Unknown Scribe",
                "materials": ["Seasoned Corypha Palm Leaf", "Lampblack Ink", "Cotton Binding Cord"],
                "dimensions": "Length: 31 cm, Height: 4.5 cm (12 surviving leaves)",
                "historical_importance": (
                    "Preserves lunar eclipse calculation tables and seasonal agricultural calendars used by regional scholars."
                ),
                "cultural_significance": (
                    "Demonstrates indigenous mathematical astronomy and the fragility of organic manuscript heritage."
                ),
                "preservation_condition": "Critical",
                "exhibition_status": "Digital Vault Only",
                "gallery_location": "Cold Archival Manuscript Cabinet C-03 (Light-Sensitive)",
                "evidence_classification": "Probable",
                "verified_facts": [
                    "Incised stylus lettering inked with carbon soot; two binding perforations per leaf.",
                    "Contains recognizable Sanskrit astronomical terminology and regional numeral forms.",
                ],
                "archaeological_evidence": (
                    "No excavation context; acquired through family custody without continuous provenance records."
                ),
                "researcher_observations": (
                    "Severe edge embrittlement prevents physical exhibition or laser scanning; documented via high-resolution photography only."
                ),
                "conflicting_interpretations": (
                    "Palaeographers argue whether the surviving leaves are a 9th-century original or a 14th-century faithful recopy."
                ),
                "unknown_information": (
                    "Missing radiocarbon date on the palm-leaf substrate, missing colophon page, and unknown original author."
                ),
                "images": [
                    {
                        "url": assets["images"]["SMR-DEMO-006"],
                        "caption": "Archival Demonstration Plate — Astronomical Palm-Leaf Folio Fragment",
                        "is_primary": True,
                    }
                ],
                "model_3d_url": "",
                "model_3d_format": "",
                "model_3d_hotspots": [],
                "references": [
                    {
                        "title": "Preliminary Conservation Assessment of Palm-Leaf Folio #006 (Demo Memo)",
                        "author": "SMRITISETU Conservation Lab (Demo)",
                        "year": "2024",
                        "source_type": "Primary",
                        "citation": "Conservation Dossier C-03-2024.",
                    }
                ],
                "is_demonstration": True,
                "demonstration_notice": (
                    "Fictional Demonstration Record created for SMRITISETU software evaluation. "
                    "Intentionally has no 3D model to demonstrate photographic fallback."
                ),
                "archived": False,
                "view_count": 98,
                "created_by": "curator",
                "created_at": now,
                "updated_at": now,
            },
            {
                "object_id": "SMR-DEMO-007",
                "name": "Unidentified Punch-Marked Silver Ingot (Demo Record)",
                "category": "Numismatics & Seals",
                "period": "Transitional Iron-to-Historic Era",
                "estimated_date": "Uncertain (Possibly c. 350–250 BCE)",
                "start_year": -350,
                "end_year": -250,
                "date_certainty": "Uncertain — out of stratigraphic context",
                "origin": "Unknown",
                "discovery_location": "Unprovenanced Collector Seizure Transfer (Demo Record)",
                "creator": "Unknown",
                "materials": ["Debased Silver Alloy"],
                "dimensions": "Length: 3.1 cm, Weight: 11.4 g",
                "historical_importance": (
                    "Potentially bridges the evidentiary gap between Megalithic exchange systems and Early Historic coinage, "
                    "pending metallurgical and typological verification."
                ),
                "cultural_significance": (
                    "Highlights why unprovenanced objects require transparent uncertainty classification rather than speculative attribution."
                ),
                "preservation_condition": "Fair",
                "exhibition_status": "Digital Vault Only",
                "gallery_location": "Study Drawer N-11 (Pending Provenance Research)",
                "evidence_classification": "Uncertain",
                "verified_facts": [
                    "Bears three partially worn geometric punch marks on one face.",
                ],
                "archaeological_evidence": (
                    "No verified archaeological context available."
                ),
                "researcher_observations": (
                    "Flagged for priority comparative numismatic research and non-destructive alloy testing."
                ),
                "conflicting_interpretations": (
                    "One numismatist suggests a pre-Mauryan regional weight standard; another suspects a later local token."
                ),
                "unknown_information": (
                    "Discovery location, issuing authority, exact date, and original regional circulation are completely unknown."
                ),
                "images": [
                    {
                        "url": assets["images"]["SMR-DEMO-007"],
                        "caption": "Archival Demonstration Plate — Unidentified Punch-Marked Silver Ingot",
                        "is_primary": True,
                    }
                ],
                "model_3d_url": "",
                "model_3d_format": "",
                "model_3d_hotspots": [],
                "references": [],
                "is_demonstration": True,
                "demonstration_notice": (
                    "Fictional Demonstration Record intentionally missing sources and origin to demonstrate AI Gap Analysis."
                ),
                "archived": False,
                "view_count": 64,
                "created_by": "admin",
                "created_at": now,
                "updated_at": now,
            },
            {
                "object_id": "SMR-DEMO-008",
                "name": "Kalamkari Mordant-Dyed Cotton Fragment (Demo Record)",
                "category": "Textiles & Ornaments",
                "period": "Late Deccan Craft Renaissance",
                "estimated_date": "c. 1610–1670 CE",
                "start_year": 1610,
                "end_year": 1670,
                "date_certainty": "Unknown exact year; dye profile pending",
                "origin": "Coromandel–Deccan Textile Belt (Tentative)",
                "discovery_location": "Historic Merchant Chest, Machilipatnam Corridor (Demo Record)",
                "creator": "Unknown Artisan Workshop",
                "materials": ["Hand-Spun Cotton", "Natural Madder Red Dye", "Indigo", "Alum Mordant"],
                "dimensions": "62 cm x 44 cm (Fragmentary)",
                "historical_importance": (
                    "Illustrates natural botanical dye chemistry and maritime trade aesthetics of 17th-century Indian textiles."
                ),
                "cultural_significance": (
                    "Reflects living artisanal heritage linked to contemporary Telugu and Deccan craft communities."
                ),
                "preservation_condition": "Under Conservation",
                "exhibition_status": "Under Conservation",
                "gallery_location": "Textile Conservation Lab T-01 (Digitally Accessible)",
                "evidence_classification": "Unknown",
                "verified_facts": [
                    "Hand-drawn resist and mordant dyeing visible under raking-light microscopy.",
                ],
                "archaeological_evidence": (
                    "Surviving heirloom textile fragment; formal dye-chromatography lab report not yet completed."
                ),
                "researcher_observations": (
                    "Delicate fibers cannot support 3D turntable photography; flat archival photography used."
                ),
                "conflicting_interpretations": (
                    "Unclear whether the floral border was created for domestic ceremonial use or Southeast Asian export."
                ),
                "unknown_information": (
                    "Exact workshop town, precise century confirmation via dye/carbon assay, and original full textile dimensions remain unknown."
                ),
                "images": [
                    {
                        "url": assets["images"]["SMR-DEMO-008"],
                        "caption": "Archival Demonstration Plate — Kalamkari Mordant-Dyed Cotton Fragment",
                        "is_primary": True,
                    }
                ],
                "model_3d_url": "",
                "model_3d_format": "",
                "model_3d_hotspots": [],
                "references": [
                    {
                        "title": "Preliminary Textile Intake Note #008 (Demo Record)",
                        "author": "Textile Conservation Desk (Demo)",
                        "year": "2025",
                        "source_type": "Secondary",
                        "citation": "Intake Sheet T-01-2025.",
                    }
                ],
                "is_demonstration": True,
                "demonstration_notice": (
                    "Fictional Demonstration Record demonstrating Unknown classification & conservation workflow."
                ),
                "archived": False,
                "view_count": 87,
                "created_by": "curator",
                "created_at": now,
                "updated_at": now,
            },
        ]
        db.historical_objects.insert_many(demo_objects)

        # 3. Populate historical_documents & historical_sources collections from objects
        docs_to_insert = []
        sources_to_insert = []
        for obj in demo_objects:
            docs_to_insert.append(
                {
                    "object_id": obj["object_id"],
                    "title": f"Curatorial Dossier: {obj['name']}",
                    "document_type": "Curatorial Record",
                    "evidence_level": obj["evidence_classification"],
                    "content": (
                        f"Object: {obj['name']} ({obj['object_id']}). Period: {obj['period']} ({obj['estimated_date']}). "
                        f"Origin: {obj['origin']}. Discovery: {obj['discovery_location']}. "
                        f"Creator: {obj['creator']}. Materials: {', '.join(obj['materials'])}. "
                        f"Historical Importance: {obj['historical_importance']} "
                        f"Cultural Significance: {obj['cultural_significance']} "
                        f"Verified Facts: {' '.join(obj['verified_facts'])} "
                        f"Archaeological Evidence: {obj['archaeological_evidence']} "
                        f"Conflicting Interpretations: {obj['conflicting_interpretations']} "
                        f"Unknown/Missing Information: {obj['unknown_information']}"
                    ),
                    "is_demonstration": True,
                    "verified": obj["evidence_classification"] in ("Verified", "Strongly Supported"),
                    "created_at": now,
                }
            )
            for ref in obj.get("references", []):
                sources_to_insert.append(
                    {
                        "object_id": obj["object_id"],
                        "title": ref["title"],
                        "author": ref.get("author", "Unknown"),
                        "year": ref.get("year", ""),
                        "source_type": ref.get("source_type", "Secondary"),
                        "citation": ref.get("citation", ""),
                        "verified": True,
                        "created_at": now,
                    }
                )
        if docs_to_insert:
            db.historical_documents.insert_many(docs_to_insert)
        if sources_to_insert:
            db.historical_sources.insert_many(sources_to_insert)

    # 4. Seed Historical Timeline with explicit visible Historical Gaps (Module 8)
    if db.historical_timeline.count_documents({}) == 0:
        timeline_entries = [
            {
                "timeline_id": "TL-001",
                "order_index": 1,
                "period_name": "Early Deccan Megalithic Horizon",
                "date_range": "c. 900 – 550 BCE",
                "start_year": -900,
                "end_year": -550,
                "status": "verified",  # verified | uncertain | missing_gap
                "evidence_classification": "Strongly Supported",
                "summary": (
                    "Iron Age stone-circle burial landscapes, inverted-fired red-and-black ceramics, and early metallurgical settlements."
                ),
                "available_evidence": (
                    "Excavated cist stratigraphy, iron implements, and thermoluminescence ceramic dating (Demonstration Data)."
                ),
                "missing_information": (
                    "No surviving written records from this horizon; settlement social hierarchies remain partially reconstructed."
                ),
                "conflicting_interpretations": (
                    "Scholars debate whether megalithic craft groups were sedentary agro-pastoralists or seasonal mobile ironworkers."
                ),
                "linked_object_ids": ["SMR-DEMO-001"],
                "references": [
                    "Demo Field Report Vol. 12: Iron Age Cist Stratigraphy (2019)",
                    "Comparative Inverted-Firing Kiln Technologies (Demo Study, 2021)",
                ],
                "is_demonstration": True,
                "updated_at": now,
            },
            {
                "timeline_id": "TL-GAP-001",
                "order_index": 2,
                "period_name": "HISTORICAL GAP: Late Iron Age to Early Historic Transition",
                "date_range": "c. 550 – 150 BCE (400-Year Evidence Gap)",
                "start_year": -550,
                "end_year": -150,
                "status": "missing_gap",
                "evidence_classification": "Uncertain",
                "summary": (
                    "Visible archaeological discontinuity in the museum archive. No verified stratified settlements connect "
                    "the Megalithic ceramic layer directly to Early Historic inscribed guild commerce."
                ),
                "available_evidence": (
                    "Only one unprovenanced silver ingot (SMR-DEMO-007) possibly falls within this span; insufficient to bridge the gap."
                ),
                "missing_information": (
                    "Stratified urban transition layers, radiometric dates, and epigraphic precursors are completely absent from the archive."
                ),
                "conflicting_interpretations": (
                    "Continuous local evolution vs. abrupt trade-corridor urbanization remain unresolved without new excavations."
                ),
                "linked_object_ids": ["SMR-DEMO-007"],
                "references": [],
                "is_demonstration": True,
                "updated_at": now,
            },
            {
                "timeline_id": "TL-002",
                "order_index": 3,
                "period_name": "Early Historic Riverine Trade Era",
                "date_range": "c. 150 BCE – 150 CE",
                "start_year": -150,
                "end_year": 150,
                "status": "verified",
                "evidence_classification": "Verified",
                "summary": (
                    "Emergence of literate merchant guilds, river-port exchange networks, stamped clay bullae, and standardized copper seals."
                ),
                "available_evidence": (
                    "Verified Brahmi-style seal epigraphy and warehouse clay impressions (SMR-DEMO-002)."
                ),
                "missing_information": (
                    "Complete guild charters and overland trade taxation ledgers have not survived."
                ),
                "conflicting_interpretations": (
                    "Iconography of guild emblems is interpreted either as maritime vessels or sacred shrines."
                ),
                "linked_object_ids": ["SMR-DEMO-002"],
                "references": ["Epigraphic Corpus of Deccan Riverine Seals, Entry #19 (Demo Volume, 2018)"],
                "is_demonstration": True,
                "updated_at": now,
            },
            {
                "timeline_id": "TL-GAP-002",
                "order_index": 4,
                "period_name": "HISTORICAL GAP: Post-Trade Transitional Centuries",
                "date_range": "c. 150 – 650 CE (500-Year Missing Archive Span)",
                "start_year": 150,
                "end_year": 650,
                "status": "missing_gap",
                "evidence_classification": "Unknown",
                "summary": (
                    "Zero verified artifacts or primary archival documents exist in this collection covering the five centuries "
                    "between Early Historic guild seals and Early Medieval civic steles."
                ),
                "available_evidence": "None currently held in SMRITISETU museum collection.",
                "missing_information": (
                    "Regional dynastic charters, ceramic sequences, and script evolution records from 150–650 CE."
                ),
                "conflicting_interpretations": (
                    "Cannot be bridged without verified external archival partnerships or new excavations."
                ),
                "linked_object_ids": [],
                "references": [],
                "is_demonstration": True,
                "updated_at": now,
            },
            {
                "timeline_id": "TL-003",
                "order_index": 5,
                "period_name": "Early Medieval Civic & Scholarly Deccan",
                "date_range": "c. 680 – 950 CE",
                "start_year": 680,
                "end_year": 950,
                "status": "uncertain",
                "evidence_classification": "Probable",
                "summary": (
                    "Bilingual stone boundary inscriptions for water infrastructure alongside fragile astronomical palm-leaf knowledge traditions."
                ),
                "available_evidence": (
                    "Verified stone stele (SMR-DEMO-003) paired with a palaeographically debated palm-leaf folio (SMR-DEMO-006)."
                ),
                "missing_information": (
                    "Radiocarbon confirmation for palm-leaf manuscripts and complete canal-network maps."
                ),
                "conflicting_interpretations": (
                    "Dates of surviving palm-leaf copies are contested between 9th-century originals and 14th-century recopies."
                ),
                "linked_object_ids": ["SMR-DEMO-003", "SMR-DEMO-006"],
                "references": [
                    "Hydraulic Grants of the Early Medieval Deccan, Plate 41 (Demo, 2020)",
                    "Conservation Dossier C-03-2024 (Demo)",
                ],
                "is_demonstration": True,
                "updated_at": now,
            },
            {
                "timeline_id": "TL-004",
                "order_index": 6,
                "period_name": "Kakatiya-Era Hydraulic & Temple Architecture",
                "date_range": "c. 1180 – 1260 CE",
                "start_year": 1180,
                "end_year": 1260,
                "status": "verified",
                "evidence_classification": "Strongly Supported",
                "summary": (
                    "Monumental basalt temple halls (mandapas), precision lathe-turned stone pillars, and integrated tank-irrigation architecture."
                ),
                "available_evidence": (
                    "Monolithic fluted basalt capital (SMR-DEMO-004) with structural mortise joints and plinth stratigraphy."
                ),
                "missing_information": (
                    "Original architectural patron inscription and exact collapse chronology."
                ),
                "conflicting_interpretations": (
                    "Secular civic assembly hall vs. sacred temple pavilion function remains under investigation."
                ),
                "linked_object_ids": ["SMR-DEMO-004"],
                "references": ["Stone Engineering of Medieval Deccan Mandapas, Ch. 4 (Demo Monograph, 2022)"],
                "is_demonstration": True,
                "updated_at": now,
            },
            {
                "timeline_id": "TL-GAP-003",
                "order_index": 7,
                "period_name": "HISTORICAL GAP: Late Medieval Transition",
                "date_range": "c. 1260 – 1540 CE (280-Year Unverified Interval)",
                "start_year": 1260,
                "end_year": 1540,
                "status": "missing_gap",
                "evidence_classification": "Unknown",
                "summary": (
                    "No documented artifacts in the museum vault span the late 13th through early 16th centuries. "
                    "Displayed explicitly as an evidence discontinuity."
                ),
                "available_evidence": "No catalogued specimens.",
                "missing_information": "Transitional metalwork, fortification epigraphy, and guild migration records.",
                "conflicting_interpretations": "Insufficient archive data to form a continuous craft lineage.",
                "linked_object_ids": [],
                "references": [],
                "is_demonstration": True,
                "updated_at": now,
            },
            {
                "timeline_id": "TL-005",
                "order_index": 8,
                "period_name": "Late Deccan Craft Renaissance",
                "date_range": "c. 1540 – 1670 CE",
                "start_year": 1540,
                "end_year": 1670,
                "status": "verified",
                "evidence_classification": "Verified",
                "summary": (
                    "High-tin ritual bronze metallurgy and natural mordant-dyed Kalamkari cotton textiles linking local craft guilds to global trade."
                ),
                "available_evidence": (
                    "Verified gilded bronze kalasha with XRF alloy ledger (SMR-DEMO-005) and fragmentary dyed textile under conservation (SMR-DEMO-008)."
                ),
                "missing_information": (
                    "Pending dye-chromatography verification for textile fragment SMR-DEMO-008."
                ),
                "conflicting_interpretations": (
                    "Domestic ceremonial textile vs. maritime export commission."
                ),
                "linked_object_ids": ["SMR-DEMO-005", "SMR-DEMO-008"],
                "references": [
                    "Metallurgical Heritage of South Indian Ritual Bronzes, Assay M-88 (Demo, 2023)",
                    "Intake Sheet T-01-2025 (Demo)",
                ],
                "is_demonstration": True,
                "updated_at": now,
            },
        ]
        db.historical_timeline.insert_many(timeline_entries)

    # 5. Seed initial Pending Research Findings for Curator Approval Workflow
    if db.research_findings.count_documents({}) == 0:
        db.research_findings.insert_many(
            [
                {
                    "finding_id": "RF-DEMO-001",
                    "target_type": "object",
                    "target_id": "SMR-DEMO-006",
                    "title": "Proposed AMS Radiocarbon Sampling & Script Comparison for Palm-Leaf Folio",
                    "proposed_field": "researcher_observations",
                    "proposed_content": (
                        "Comparative digital palaeography with dated coastal monastic manuscripts suggests "
                        "the numeral forms match 12th–14th century recopying conventions; micro-sample radiocarbon "
                        "testing is recommended before finalizing century attribution."
                    ),
                    "proposed_evidence_level": "Probable",
                    "proposed_reference": "South Indian Manuscript Palaeography Comparative Sheet (Demo Proposal, 2025)",
                    "source_type": "ai_agent_proposal",
                    "submitted_by": "SMRITISETU Historical Research Agent",
                    "status": "pending_review",
                    "curator_notes": "",
                    "reviewed_by": None,
                    "created_at": now,
                    "reviewed_at": None,
                },
                {
                    "finding_id": "RF-DEMO-002",
                    "target_type": "timeline",
                    "target_id": "TL-GAP-001",
                    "title": "Archive Cross-Reference Recommendation for 550–150 BCE Transition Gap",
                    "proposed_field": "references",
                    "proposed_content": (
                        "External state archaeological survey records from nearby river basins document Black-and-Red Ware "
                        "transition trenches; curators should request verified inter-museum digitization before bridging TL-GAP-001."
                    ),
                    "proposed_evidence_level": "Uncertain",
                    "proposed_reference": "Inter-Museum Regional Excavation Index — Deccan Basin (Demo Lead)",
                    "source_type": "curator_submission",
                    "submitted_by": "curator",
                    "status": "pending_review",
                    "curator_notes": "",
                    "reviewed_by": None,
                    "created_at": now,
                    "reviewed_at": None,
                },
            ]
        )

    # 6. Seed one sample visitor feedback item
    if db.visitor_feedback.count_documents({}) == 0:
        db.visitor_feedback.insert_one(
            {
                "visitor_name": "Priya K. (Demo Visitor)",
                "object_id": "SMR-DEMO-005",
                "rating": 5,
                "comment": (
                    "Scanning the QR placard and rotating the 3D gilded kalasha on my phone made the chased details much clearer!"
                ),
                "language": "en",
                "created_at": now,
            }
        )
