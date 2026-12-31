"""
Generates valid binary glTF 2.0 (.glb) 3D models and museum-styled archival
demonstration photographs for SMRITISETU's clearly labeled sample records.
"""

import json
import math
import os
import struct
from PIL import Image, ImageDraw, ImageFont


def _pad4(data: bytes, pad_byte: bytes = b"\x00") -> bytes:
    rem = len(data) % 4
    if rem == 0:
        return data
    return data + pad_byte * (4 - rem)


def _compute_normals(positions: list, indices: list) -> list:
    n_verts = len(positions) // 3
    normals = [0.0] * (n_verts * 3)
    for i in range(0, len(indices), 3):
        a, b, c = indices[i], indices[i + 1], indices[i + 2]
        ax, ay, az = positions[3 * a], positions[3 * a + 1], positions[3 * a + 2]
        bx, by, bz = positions[3 * b], positions[3 * b + 1], positions[3 * b + 2]
        cx, cy, cz = positions[3 * c], positions[3 * c + 1], positions[3 * c + 2]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        for idx in (a, b, c):
            normals[3 * idx] += nx
            normals[3 * idx + 1] += ny
            normals[3 * idx + 2] += nz
    for i in range(n_verts):
        nx, ny, nz = normals[3 * i], normals[3 * i + 1], normals[3 * i + 2]
        length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        normals[3 * i] = nx / length
        normals[3 * i + 1] = ny / length
        normals[3 * i + 2] = nz / length
    return normals


def _build_lathe_mesh(profile_points: list, segments: int = 36) -> tuple:
    """Revolve a 2D (radius, y) profile around the Y axis to create a closed artifact mesh."""
    positions = []
    indices = []
    rings = len(profile_points)
    for r, y in profile_points:
        for s in range(segments):
            theta = (2.0 * math.pi * s) / segments
            x = r * math.cos(theta)
            z = r * math.sin(theta)
            positions.extend([float(x), float(y), float(z)])

    for ring in range(rings - 1):
        for s in range(segments):
            next_s = (s + 1) % segments
            a = ring * segments + s
            b = ring * segments + next_s
            c = (ring + 1) * segments + s
            d = (ring + 1) * segments + next_s
            indices.extend([a, b, d, a, d, c])

    return positions, indices


def _build_box_stele_mesh(width: float = 0.72, height: float = 1.35, depth: float = 0.24) -> tuple:
    """Build a beveled stone stele / inscribed tablet with an arched crown."""
    positions = []
    indices = []

    def add_box(cx, cy, cz, sx, sy, sz):
        base = len(positions) // 3
        hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
        verts = [
            # Front
            (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz),
            # Back
            (cx + hx, cy - hy, cz - hz), (cx - hx, cy - hy, cz - hz),
            (cx - hx, cy + hy, cz - hz), (cx + hx, cy + hy, cz - hz),
            # Left
            (cx - hx, cy - hy, cz - hz), (cx - hx, cy - hy, cz + hz),
            (cx - hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz - hz),
            # Right
            (cx + hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz), (cx + hx, cy + hy, cz + hz),
            # Top
            (cx - hx, cy + hy, cz + hz), (cx + hx, cy + hy, cz + hz),
            (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
            # Bottom
            (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz + hz), (cx - hx, cy - hy, cz + hz),
        ]
        for vx, vy, vz in verts:
            positions.extend([float(vx), float(vy), float(vz)])
        for face in range(6):
            o = base + face * 4
            indices.extend([o, o + 1, o + 2, o, o + 2, o + 3])

    # Plinth base
    add_box(0.0, -height / 2.0 + 0.09, 0.0, width * 1.24, 0.18, depth * 1.45)
    # Main stele slab
    add_box(0.0, 0.05, 0.0, width, height * 0.82, depth)
    # Relief inscribed bands on front face
    for idx in range(5):
        y_pos = -0.32 + idx * 0.17
        add_box(0.0, y_pos, depth / 2.0 + 0.015, width * 0.72, 0.045, 0.03)
    # Stepped arch crown
    add_box(0.0, height / 2.0 + 0.01, 0.0, width * 0.78, 0.14, depth * 0.92)
    add_box(0.0, height / 2.0 + 0.12, 0.0, width * 0.46, 0.11, depth * 0.82)
    add_box(0.0, height / 2.0 + 0.20, 0.0, width * 0.20, 0.09, depth * 0.68)

    return positions, indices


def _build_fluted_pillar_mesh() -> tuple:
    """Build a fluted architectural pillar capital."""
    positions = []
    indices = []
    segments = 48
    profile = [
        (0.001, -0.78),
        (0.56, -0.78),
        (0.56, -0.66),
        (0.46, -0.62),
        (0.44, -0.54),
        (0.32, -0.48),
        (0.30, 0.28),
        (0.36, 0.36),
        (0.48, 0.44),
        (0.54, 0.56),
        (0.62, 0.64),
        (0.62, 0.76),
        (0.001, 0.76),
    ]
    rings = len(profile)
    for r_idx, (r, y) in enumerate(profile):
        for s in range(segments):
            theta = (2.0 * math.pi * s) / segments
            flute = 1.0
            if 5 <= r_idx <= 6:
                flute = 1.0 + 0.06 * math.cos(12 * theta)
            elif r_idx in (8, 9):
                flute = 1.0 + 0.05 * math.cos(8 * theta)
            rr = r * flute
            positions.extend([float(rr * math.cos(theta)), float(y), float(rr * math.sin(theta))])

    for ring in range(rings - 1):
        for s in range(segments):
            ns = (s + 1) % segments
            a = ring * segments + s
            b = ring * segments + ns
            c = (ring + 1) * segments + s
            d = (ring + 1) * segments + ns
            indices.extend([a, b, d, a, d, c])
    return positions, indices


def _write_glb(
    output_path: str,
    positions: list,
    indices: list,
    base_color: list,
    metallic: float = 0.25,
    roughness: float = 0.55,
    name: str = "ArtifactMesh",
):
    normals = _compute_normals(positions, indices)
    n_verts = len(positions) // 3

    min_p = [
        min(positions[0::3]),
        min(positions[1::3]),
        min(positions[2::3]),
    ]
    max_p = [
        max(positions[0::3]),
        max(positions[1::3]),
        max(positions[2::3]),
    ]

    pos_bytes = struct.pack(f"<{len(positions)}f", *positions)
    norm_bytes = struct.pack(f"<{len(normals)}f", *normals)
    use_uint32 = max(indices) >= 65535
    if use_uint32:
        idx_bytes = struct.pack(f"<{len(indices)}I", *indices)
        idx_component_type = 5125
    else:
        idx_bytes = struct.pack(f"<{len(indices)}H", *indices)
        idx_component_type = 5123

    pos_offset = 0
    norm_offset = len(_pad4(pos_bytes))
    idx_offset = norm_offset + len(_pad4(norm_bytes))

    bin_blob = _pad4(pos_bytes) + _pad4(norm_bytes) + _pad4(idx_bytes)

    gltf = {
        "asset": {"version": "2.0", "generator": "SMRITISETU Demo 3D Generator"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "materials": [
            {
                "name": f"{name}_Mat",
                "doubleSided": True,
                "pbrMetallicRoughness": {
                    "baseColorFactor": base_color,
                    "metallicFactor": metallic,
                    "roughnessFactor": roughness,
                },
            }
        ],
        "meshes": [
            {
                "name": name,
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1},
                        "indices": 2,
                        "material": 0,
                    }
                ],
            }
        ],
        "buffers": [{"byteLength": len(bin_blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": pos_offset, "byteLength": len(pos_bytes), "target": 34962},
            {"buffer": 0, "byteOffset": norm_offset, "byteLength": len(norm_bytes), "target": 34962},
            {"buffer": 0, "byteOffset": idx_offset, "byteLength": len(idx_bytes), "target": 34963},
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": n_verts,
                "type": "VEC3",
                "min": min_p,
                "max": max_p,
            },
            {
                "bufferView": 1,
                "componentType": 5126,
                "count": n_verts,
                "type": "VEC3",
            },
            {
                "bufferView": 2,
                "componentType": idx_component_type,
                "count": len(indices),
                "type": "SCALAR",
            },
        ],
    }

    json_bytes = _pad4(json.dumps(gltf, separators=(",", ":")).encode("utf-8"), b" ")
    total_length = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "wb") as fh:
        # GLB Header
        fh.write(struct.pack("<III", 0x46546C67, 2, total_length))
        # JSON Chunk
        fh.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        fh.write(json_bytes)
        # BIN Chunk
        fh.write(struct.pack("<II", len(bin_blob), 0x004E4942))
        fh.write(bin_blob)


def _generate_demo_photo(
    output_path: str,
    title: str,
    object_id: str,
    period: str,
    motif: str,
    palette: tuple,
):
    """Create a rich, museum-plate archival illustration PNG for clearly labeled demonstration objects."""
    w, h = 900, 640
    bg_dark, bg_mid, accent, highlight = palette
    img = Image.new("RGB", (w, h), bg_dark)
    draw = ImageDraw.Draw(img)

    # Subtle radial vignette gradient
    for y in range(h):
        ratio = y / h
        r = int(bg_dark[0] * (1 - ratio * 0.35) + bg_mid[0] * (ratio * 0.35))
        g = int(bg_dark[1] * (1 - ratio * 0.35) + bg_mid[1] * (ratio * 0.35))
        b = int(bg_dark[2] * (1 - ratio * 0.35) + bg_mid[2] * (ratio * 0.35))
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    # Museum pedestal spotlight glow
    cx, cy = w // 2, h // 2 - 25
    for rad in range(230, 20, -10):
        blend = (230 - rad) / 230.0
        col = (
            min(255, int(bg_mid[0] + (highlight[0] - bg_mid[0]) * blend * 0.25)),
            min(255, int(bg_mid[1] + (highlight[1] - bg_mid[1]) * blend * 0.25)),
            min(255, int(bg_mid[2] + (highlight[2] - bg_mid[2]) * blend * 0.25)),
        )
        draw.ellipse([cx - rad, cy - int(rad * 0.78), cx + rad, cy + int(rad * 0.78)], fill=col)

    # Decorative museum frame border
    draw.rectangle([22, 22, w - 22, h - 22], outline=accent, width=2)
    draw.rectangle([32, 32, w - 32, h - 32], outline=(accent[0] // 2, accent[1] // 2, accent[2] // 2), width=1)

    # Draw stylized artifact silhouette by motif
    if motif == "vessel":
        # Ceremonial bronze kalasha / urn
        draw.ellipse([cx - 115, cy - 55, cx + 115, cy + 130], fill=accent, outline=highlight, width=3)
        draw.rectangle([cx - 48, cy - 118, cx + 48, cy - 40], fill=accent, outline=highlight, width=2)
        draw.ellipse([cx - 72, cy - 134, cx + 72, cy - 102], fill=highlight, outline=bg_dark, width=2)
        draw.rectangle([cx - 65, cy + 118, cx + 65, cy + 148], fill=bg_mid, outline=highlight, width=2)
        draw.arc([cx - 90, cy - 20, cx + 90, cy + 95], 15, 165, fill=highlight, width=3)
    elif motif == "stele":
        # Inscribed stone stele
        draw.rounded_rectangle([cx - 95, cy - 150, cx + 95, cy + 135], radius=45, fill=accent, outline=highlight, width=3)
        draw.rectangle([cx - 120, cy + 118, cx + 120, cy + 150], fill=bg_mid, outline=highlight, width=2)
        for line_y in range(cy - 95, cy + 95, 24):
            draw.line([(cx - 62, line_y), (cx + 62, line_y)], fill=highlight, width=3)
            draw.line([(cx - 46, line_y + 9), (cx + 50, line_y + 9)], fill=bg_dark, width=2)
    elif motif == "pillar":
        # Temple pillar capital
        draw.rectangle([cx - 115, cy - 140, cx + 115, cy - 100], fill=highlight, outline=bg_dark, width=2)
        draw.polygon([(cx - 95, cy - 100), (cx + 95, cy - 100), (cx + 65, cy - 55), (cx - 65, cy - 55)], fill=accent, outline=highlight)
        draw.rectangle([cx - 58, cy - 55, cx + 58, cy + 105], fill=accent, outline=highlight, width=2)
        for x_off in (-36, -12, 12, 36):
            draw.line([(cx + x_off, cy - 50), (cx + x_off, cy + 100)], fill=bg_dark, width=3)
        draw.rectangle([cx - 105, cy + 105, cx + 105, cy + 145], fill=bg_mid, outline=highlight, width=2)
    elif motif == "seal":
        # Medallion / Trade seal
        draw.ellipse([cx - 135, cy - 135, cx + 135, cy + 135], fill=accent, outline=highlight, width=5)
        draw.ellipse([cx - 112, cy - 112, cx + 112, cy + 112], outline=bg_dark, width=3)
        for angle in range(0, 360, 30):
            rad_a = math.radians(angle)
            x1, y1 = cx + int(85 * math.cos(rad_a)), cy + int(85 * math.sin(rad_a))
            x2, y2 = cx + int(106 * math.cos(rad_a)), cy + int(106 * math.sin(rad_a))
            draw.line([(x1, y1), (x2, y2)], fill=highlight, width=3)
        draw.polygon([(cx, cy - 60), (cx + 55, cy), (cx, cy + 60), (cx - 55, cy)], outline=highlight, width=3)
    elif motif == "manuscript":
        # Palm-leaf manuscript folio
        for offset in (18, 9, 0):
            draw.rounded_rectangle(
                [cx - 210 + offset, cy - 70 + offset, cx + 210 + offset, cy + 70 + offset],
                radius=14,
                fill=accent if offset == 0 else bg_mid,
                outline=highlight,
                width=2,
            )
        draw.ellipse([cx - 105, cy - 12, cx - 81, cy + 12], fill=bg_dark, outline=highlight, width=2)
        draw.ellipse([cx + 81, cy - 12, cx + 105, cy + 12], fill=bg_dark, outline=highlight, width=2)
        for ly in (-42, -24, 24, 42):
            draw.line([(cx - 170, cy + ly), (cx + 170, cy + ly)], fill=bg_dark, width=2)
    else:
        # Pottery / Terracotta amphora or lamp
        draw.ellipse([cx - 125, cy - 35, cx + 125, cy + 115], fill=accent, outline=highlight, width=3)
        draw.polygon([(cx - 50, cy - 115), (cx + 50, cy - 115), (cx + 75, cy - 25), (cx - 75, cy - 25)], fill=accent, outline=highlight)
        draw.ellipse([cx - 65, cy - 128, cx + 65, cy - 100], fill=highlight, outline=bg_dark, width=2)
        draw.line([(cx - 108, cy + 35), (cx + 108, cy + 35)], fill=highlight, width=3)

    # Pedestal shadow
    draw.ellipse([cx - 165, cy + 145, cx + 165, cy + 175], fill=(18, 10, 6))

    # Load default font safely
    try:
        font_lg = ImageFont.truetype("georgia.ttf", 26)
        font_md = ImageFont.truetype("arial.ttf", 17)
        font_sm = ImageFont.truetype("arial.ttf", 13)
    except Exception:
        font_lg = ImageFont.load_default()
        font_md = ImageFont.load_default()
        font_sm = ImageFont.load_default()

    # Header tag: clearly label Demonstration Record
    draw.rectangle([48, 44, 345, 74], fill=(120, 72, 20), outline=highlight, width=1)
    draw.text((58, 51), "DEMONSTRATION ARCHIVAL PLATE", fill=(255, 245, 224), font=font_sm)
    draw.text((w - 220, 51), f"ID: {object_id}", fill=highlight, font=font_md)

    # Bottom caption panel
    draw.rectangle([48, h - 118, w - 48, h - 42], fill=(24, 14, 9), outline=accent, width=1)
    draw.text((66, h - 105), title[:54], fill=(252, 246, 232), font=font_lg)
    draw.text((66, h - 68), f"SMRITISETU Digital Heritage Vault  |  {period}", fill=highlight, font=font_md)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img.save(output_path, format="PNG")


def ensure_demo_assets(images_dir: str, models_dir: str) -> dict:
    """Create valid GLB 3D models and archival demonstration plates if missing."""
    os.makedirs(images_dir, exist_ok=True)
    os.makedirs(models_dir, exist_ok=True)

    # 1. Bronze Ceremonial Kalasha (Lathe GLB)
    kalasha_glb = os.path.join(models_dir, "demo_bronze_kalasha.glb")
    if not os.path.exists(kalasha_glb):
        profile = [
            (0.001, -0.70), (0.34, -0.70), (0.36, -0.64), (0.24, -0.58),
            (0.28, -0.50), (0.50, -0.32), (0.58, -0.05), (0.52, 0.22),
            (0.32, 0.38), (0.22, 0.50), (0.25, 0.62), (0.36, 0.70),
            (0.34, 0.74), (0.20, 0.68), (0.16, 0.52), (0.001, 0.45),
        ]
        pos, idx = _build_lathe_mesh(profile, segments=40)
        _write_glb(kalasha_glb, pos, idx, [0.76, 0.56, 0.24, 1.0], metallic=0.82, roughness=0.34, name="BronzeKalasha")

    # 2. Inscribed Stone Stele (Box/Relief GLB)
    stele_glb = os.path.join(models_dir, "demo_stone_stele.glb")
    if not os.path.exists(stele_glb):
        pos, idx = _build_box_stele_mesh()
        _write_glb(stele_glb, pos, idx, [0.58, 0.52, 0.44, 1.0], metallic=0.05, roughness=0.85, name="InscribedStele")

    # 3. Fluted Temple Pillar Capital (Fluted GLB)
    pillar_glb = os.path.join(models_dir, "demo_pillar_capital.glb")
    if not os.path.exists(pillar_glb):
        pos, idx = _build_fluted_pillar_mesh()
        _write_glb(pillar_glb, pos, idx, [0.68, 0.56, 0.42, 1.0], metallic=0.08, roughness=0.78, name="TemplePillarCapital")

    # 4. Terracotta Burial & Storage Amphora (Lathe GLB)
    amphora_glb = os.path.join(models_dir, "demo_terracotta_vessel.glb")
    if not os.path.exists(amphora_glb):
        profile = [
            (0.001, -0.75), (0.22, -0.75), (0.30, -0.60), (0.48, -0.25),
            (0.54, 0.08), (0.44, 0.36), (0.22, 0.52), (0.18, 0.68),
            (0.28, 0.76), (0.25, 0.80), (0.14, 0.72), (0.001, 0.62),
        ]
        pos, idx = _build_lathe_mesh(profile, segments=36)
        _write_glb(amphora_glb, pos, idx, [0.69, 0.34, 0.21, 1.0], metallic=0.04, roughness=0.82, name="TerracottaVessel")

    # 5. Guild Copper Trade Medallion / Seal (Lathe Disk GLB)
    seal_glb = os.path.join(models_dir, "demo_trade_seal.glb")
    if not os.path.exists(seal_glb):
        profile = [
            (0.001, -0.14), (0.58, -0.14), (0.64, -0.08), (0.64, 0.08),
            (0.58, 0.14), (0.46, 0.16), (0.42, 0.22), (0.18, 0.24),
            (0.14, 0.44), (0.20, 0.54), (0.12, 0.60), (0.001, 0.60),
        ]
        pos, idx = _build_lathe_mesh(profile, segments=44)
        _write_glb(seal_glb, pos, idx, [0.62, 0.42, 0.22, 1.0], metallic=0.78, roughness=0.38, name="CopperTradeSeal")

    # Generate archival demo images for all 8 demonstration objects
    plates = [
        ("demo_vessel.png", "Megalithic Red-and-Black Ware Urn", "SMR-DEMO-001", "Early Deccan Megalithic (c. 850–600 BCE)", "pottery", ((42, 22, 14), (82, 42, 24), (168, 86, 52), (226, 178, 120))),
        ("demo_seal.png", "Inscribed Copper Guild Seal", "SMR-DEMO-002", "Early Historic Trade Era (c. 150 BCE–120 CE)", "seal", ((34, 24, 16), (72, 52, 32), (178, 126, 56), (234, 198, 118))),
        ("demo_stele.png", "Bilingual River-Port Boundary Stele", "SMR-DEMO-003", "Early Medieval Deccan (c. 680–740 CE)", "stele", ((36, 30, 24), (74, 64, 52), (146, 132, 112), (222, 206, 176))),
        ("demo_pillar.png", "Fluted Basalt Mandapa Capital", "SMR-DEMO-004", "Kakatiya-Era Hydraulic & Temple Period (c. 1180–1260 CE)", "pillar", ((38, 28, 20), (80, 62, 46), (156, 126, 92), (228, 196, 142))),
        ("demo_kalasha.png", "Gilded Bronze Ceremonial Kalasha", "SMR-DEMO-005", "Late Deccan Craft Renaissance (c. 1540–1620 CE)", "vessel", ((38, 22, 12), (86, 56, 22), (196, 146, 48), (244, 212, 118))),
        ("demo_manuscript.png", "Astronomical Palm-Leaf Folio Fragment", "SMR-DEMO-006", "Early Medieval Deccan (c. 800–950 CE)", "manuscript", ((44, 28, 18), (94, 66, 42), (186, 152, 98), (238, 214, 164))),
        ("demo_coin_hoard.png", "Unidentified Punch-Marked Silver Ingot", "SMR-DEMO-007", "Transitional Period — Unverified (Est. 350–250 BCE)", "seal", ((30, 26, 28), (66, 62, 68), (158, 154, 150), (220, 216, 208))),
        ("demo_textile.png", "Kalamkari Mordant-Dyed Cotton Fragment", "SMR-DEMO-008", "Late Deccan Craft Renaissance (c. 1610–1670 CE)", "manuscript", ((48, 20, 18), (98, 42, 34), (188, 98, 62), (236, 194, 124))),
    ]
    for filename, title, oid, period, motif, palette in plates:
        path = os.path.join(images_dir, filename)
        if not os.path.exists(path):
            _generate_demo_photo(path, title, oid, period, motif, palette)

    return {
        "models": {
            "SMR-DEMO-001": "/static/models/demo_terracotta_vessel.glb",
            "SMR-DEMO-002": "/static/models/demo_trade_seal.glb",
            "SMR-DEMO-003": "/static/models/demo_stone_stele.glb",
            "SMR-DEMO-004": "/static/models/demo_pillar_capital.glb",
            "SMR-DEMO-005": "/static/models/demo_bronze_kalasha.glb",
        },
        "images": {oid: f"/static/images/{fn}" for fn, _, oid, _, _, _ in plates},
    }
