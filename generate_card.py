#!/usr/bin/env python3
"""
Generate Neofetch-style GitHub Profile Card SVG
Reads neofetch.json and a profile image, then generates a sleek terminal card SVG.
"""

import html
import json
import os
import sys
import math
import random
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

# ==========================================
# CONFIGURATION
# ==========================================
USERNAME = "Mohitha-Gm"
JSON_PATH = "neofetch.json"
IMG_PATH = "pfp.jpg" if os.path.exists("pfp.jpg") else "pfp.png"
OUT_PATH = "profile-card.svg"

CARD_WIDTH = 985
MIN_CARD_HEIGHT = 530
LINE_HEIGHT = 20
TEXT_START_X = 390
GRID_PITCH = 5
IMG_TARGET_COLS = 72
IMG_TARGET_ROWS = 96
SANTA_HAT = False  # Hat is already baked into pfp.jpg; True would draw a second one
# ==========================================


def add_santa_hat(img):
    """Draw a shaded Santa hat tilted back on the avatar (coordinates tuned for the 736x736 pfp)."""
    rng = random.Random(25)
    ss = 3  # supersampling for smooth edges
    w, h = img.size
    s = w / 736 * ss
    W, H = w * ss, h * ss

    def pts(points):
        return [(x * s, y * s) for x, y in points]

    def bez(p0, p1, p2, p3, n=30):
        out = []
        for i in range(n + 1):
            t = i / n
            u = 1 - t
            out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                        u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
        return out

    def solid(color):
        return Image.new("RGB", (W, H), color)

    def soft_mask(draw_fn, blur):
        m = Image.new("L", (W, H), 0)
        draw_fn(ImageDraw.Draw(m))
        return m.filter(ImageFilter.GaussianBlur(blur * s))

    base = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)

    # Brim (tilted back: higher over the forehead, lower behind the head)
    x0, y0, x1, y1 = 228, 172, 546, 206
    bt = 40  # brim thickness
    ang = math.atan2(y1 - y0, x1 - x0)
    nx, ny = -math.sin(ang), math.cos(ang)  # unit normal pointing down

    # Soft shadow of the hat on the hair
    shadow = soft_mask(lambda d: d.line(pts([(x0 + 12, y0 + 24), (x1, y1 + 24)]),
                                        fill=140, width=int(bt * s)), 12)
    base = Image.composite(solid((0, 0, 0)), base, shadow)

    # Hat body: cone rising from the brim, flopping back to the right
    tip = (604, 168)
    outline = (bez((x0 + 6, y0), (236, 100), (300, 30), (392, 22)) +
               bez((392, 22), (482, 14), (570, 60), tip)[1:] +
               bez(tip, (585, 168), (566, 178), (x1 - 4, y1 - 4))[1:])
    body_mask = soft_mask(lambda d: d.polygon(pts(outline), fill=255), 0.6)

    grad = Image.linear_gradient("L").rotate(-40).resize((W, H))
    red = Image.composite(solid((112, 6, 16)), solid((222, 32, 42)), grad)
    # shadowed underside of the flop and the fold line from the peak to the tip
    fold = soft_mask(lambda d: d.polygon(pts(bez((440, 40), (520, 55), (575, 100), tip) +
                                             [(560, 182), (500, 120)]), fill=170), 14)
    red = Image.composite(solid((80, 4, 10)), red, fold)
    crease = soft_mask(lambda d: d.line(pts(bez((420, 60), (500, 70), (560, 110), (596, 160))),
                                        fill=200, width=int(5 * s)), 3)
    red = Image.composite(solid((70, 2, 8)), red, crease)
    # velvet sheen on the lit side
    sheen = soft_mask(lambda d: d.line(pts(bez((262, 160), (270, 100), (320, 50), (390, 40))),
                                       fill=120, width=int(16 * s)), 12)
    red = Image.composite(solid((250, 96, 96)), red, sheen)
    base = Image.composite(red, base, body_mask)

    # Brim base band with top-lit shading
    band = Image.new("L", (W, H), 0)
    bd = ImageDraw.Draw(band)
    bd.line(pts([(x0, y0), (x1, y1)]), fill=255, width=int(bt * s))
    for ex, ey in [(x0, y0), (x1, y1)]:
        r = bt / 2
        bd.ellipse(pts([(ex - r, ey - r), (ex + r, ey + r)]), fill=255)
    band = band.filter(ImageFilter.GaussianBlur(1.5 * s))
    shade = Image.linear_gradient("L").resize((W, H))  # top light, bottom dark
    shade = shade.rotate(-math.degrees(ang), center=(W * (x0 + x1) / 1472, H * (y0 + y1) / 1472))
    lo, hi = (y0 + y1) / 2 - bt / 2, (y0 + y1) / 2 + bt / 2
    shade = shade.point(lambda v: int(max(0, min(255, (v / 255 * 736 - lo) / (hi - lo) * 255))))
    fur_col = Image.composite(solid((176, 178, 186)), solid((250, 250, 250)), shade)
    base = Image.composite(fur_col, base, band)

    # Fur texture: dense small tufts, darker toward the underside
    tufts = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(tufts)
    for _ in range(2200):
        t = rng.uniform(-0.03, 1.03)
        off = max(-0.55, min(0.55, rng.gauss(0, 0.28))) * bt
        cx = x0 + (x1 - x0) * t + nx * off
        cy = y0 + (y1 - y0) * t + ny * off
        g = int(242 - (off / bt + 0.5) * 60 + rng.randint(-14, 8))
        r = rng.uniform(2.5, 5)
        td.ellipse(pts([(cx - r, cy - r), (cx + r, cy + r)]), fill=(g, g, g + 4, 230))

    # Pom-pom with fuzzy edge and shading away from the light
    pcx, pcy, pr = tip[0] - 4, tip[1] - 2, 22
    for _ in range(900):
        a = rng.random() * 2 * math.pi
        dist = math.sqrt(rng.random()) * pr
        cx, cy = pcx + dist * math.cos(a), pcy + dist * math.sin(a)
        lit = ((cx - pcx) + (cy - pcy)) / (2 * pr)
        g = int(max(160, min(252, 236 - lit * 70 + rng.randint(-10, 8))))
        r = rng.uniform(3, 5.5)
        td.ellipse(pts([(cx - r, cy - r), (cx + r, cy + r)]), fill=(g, g, g + 4, 255))
    tufts = tufts.filter(ImageFilter.GaussianBlur(0.9 * s))
    base = Image.alpha_composite(base.convert("RGBA"), tufts)

    return base.resize((w, h), Image.Resampling.LANCZOS).convert("RGB")



def load_card_data(json_path: str, username: str) -> dict:
    """Load JSON content and substitute template variables."""
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"Card content file '{json_path}' not found.")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if "title" in data and isinstance(data["title"], str):
        data["title"] = data["title"].replace("{{username}}", username)

    return data


def generate_dot_art(img_path: str, offset_x: int, offset_y: int) -> list[str]:
    """
    Process photo with Pillow:
    1. Resize to 72x96
    2. Brighten by 1.3x
    3. Generate one SVG circle per pixel on a 5px grid with brightness-driven radius and opacity.
    """
    if not os.path.exists(img_path):
        raise FileNotFoundError(
            f"Profile image '{img_path}' not found. "
            f"Please place your headshot photo at '{img_path}' in the repository root."
        )

    img = Image.open(img_path).convert("RGB")
    if SANTA_HAT:
        img = add_santa_hat(img)
    # Preserve aspect ratio with center-crop fit to avoid squishing
    img = ImageOps.fit(img, (IMG_TARGET_COLS, IMG_TARGET_ROWS), method=Image.Resampling.LANCZOS, centering=(0.5, 0.4))

    # Brighten image by 1.3x
    enhancer = ImageEnhance.Brightness(img)
    img = enhancer.enhance(1.3)

    circles = []
    for r in range(IMG_TARGET_ROWS):
        for c in range(IMG_TARGET_COLS):
            r_px, g_px, b_px = img.getpixel((c, r))

            # Relative luminance (perceived brightness)
            lum = (0.299 * r_px + 0.587 * g_px + 0.114 * b_px) / 255.0
            lum = max(0.0, min(1.0, lum))

            # Radius from 0.5 to ~1.275
            radius = 0.5 + lum * (1.275 - 0.5)

            # Opacity from 0.5 to 1.0
            opacity = 0.5 + lum * (1.0 - 0.5)

            cx = offset_x + c * GRID_PITCH + 2.5
            cy = offset_y + r * GRID_PITCH + 2.5
            hex_color = f"#{r_px:02x}{g_px:02x}{b_px:02x}"

            circle_svg = (
                f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.3f}" '
                f'fill="{hex_color}" opacity="{opacity:.3f}" />'
            )
            circles.append(circle_svg)

    return circles


def format_section_header(title: str) -> tuple[str, str]:
    """Format section title into label and dashed line."""
    clean = title.strip()
    if clean.startswith("-"):
        clean = clean.lstrip("-").strip()
    if clean.endswith("-"):
        clean = clean.rstrip("-").strip()

    label = clean if clean else "Section"
    # Create dashes to reach ~50 characters
    remaining = max(6, 50 - len(label) - 3)
    dashes = "-" * remaining
    return label, dashes


def get_value_color(key: str) -> str:
    """Choose value color: #a5d6ff for links/status highlights, #c9d1d9 for tech specs."""
    highlight_keys = {
        "Email.Personal",
        "Website",
        "LinkedIn",
        "X",
        "X (Twitter)",
        "X.Account",
        "Focus",
    }
    if key in highlight_keys:
        return "#a5d6ff"
    return "#c9d1d9"


def generate_card():
    # Load content
    data = load_card_data(JSON_PATH, USERNAME)

    # Calculate padding for dot leaders based on longest key
    all_keys = [
        field["key"]
        for section in data.get("sections", [])
        for field in section.get("fields", [])
    ]
    max_key_len = max((len(k) for k in all_keys), default=12)

    # Avatar positioning and height calculation
    photo_offset_x = 15
    photo_offset_y = 30
    avatar_bottom = photo_offset_y + IMG_TARGET_ROWS * GRID_PITCH  # 30 + 96 * 5 = 510
    card_height = max(MIN_CARD_HEIGHT, avatar_bottom + 30)

    # Dynamic text height calculation to align text block with avatar
    sections = data.get("sections", [])
    total_rows = 2  # Title (1) + Dashed Underline (1)
    for section in sections:
        if section.get("title"):
            total_rows += 1
        total_rows += len(section.get("fields", []))

    y_start = 50.0
    target_last_y = avatar_bottom - 20.0  # Landing near ~490
    total_span = target_last_y - y_start  # 440px available span

    base_line_height = 20.0
    num_gaps = max(1, len(sections) - 1)

    # Space taken by rows alone with base line height
    rows_span = (total_rows - 1) * base_line_height
    leftover = max(0.0, total_span - rows_span)

    # Distribute leftover evenly as extra gap between sections (capped at 30px)
    extra_gap = leftover / num_gaps
    line_height = base_line_height

    if extra_gap > 30.0:
        extra_gap = 30.0
        remaining_leftover = leftover - (extra_gap * num_gaps)
        nudge = min(2.0, remaining_leftover / max(1, total_rows - 1))
        line_height = base_line_height + nudge

    # Generate dot art circles from photo
    circle_elements = generate_dot_art(IMG_PATH, photo_offset_x, photo_offset_y)

    # Generate text SVG elements
    text_elements = []
    y = y_start

    # Title
    title_text = data.get("title", f"{USERNAME}@github")
    esc_title = html.escape(title_text)
    text_elements.append(
        f'  <text x="{TEXT_START_X}" y="{y:.1f}" '
        f'font-family="\'Consolas\', \'Courier New\', monospace" '
        f'font-size="14px" font-weight="bold" fill="#a5d6ff">{esc_title}</text>'
    )
    y += line_height

    # Grey dashed line under title matching title length
    dash_line = "-" * max(len(title_text), 17)
    text_elements.append(
        f'  <text x="{TEXT_START_X}" y="{y:.1f}" '
        f'font-family="\'Consolas\', \'Courier New\', monospace" '
        f'font-size="13px" fill="#616e7f">{dash_line}</text>'
    )

    for idx, section in enumerate(sections):
        if idx > 0:
            y += extra_gap

        sec_title = section.get("title")
        if sec_title:
            y += line_height
            label, dashes = format_section_header(sec_title)
            text_elements.append(
                f'  <text x="{TEXT_START_X}" y="{y:.1f}" '
                f'font-family="\'Consolas\', \'Courier New\', monospace" '
                f'font-size="13px" xml:space="preserve">'
                f'<tspan fill="#616e7f">- </tspan>'
                f'<tspan fill="#a5d6ff">{html.escape(label)} </tspan>'
                f'<tspan fill="#616e7f">{dashes}</tspan>'
                f'</text>'
            )

        for field in section.get("fields", []):
            y += line_height
            key = field["key"]
            val = str(field["value"])

            dot_count = max_key_len - len(key) + 3
            dots = " " + ("." * dot_count) + " "
            val_color = get_value_color(key)

            esc_key = html.escape(key)
            esc_val = html.escape(val)

            text_elements.append(
                f'  <text x="{TEXT_START_X}" y="{y:.1f}" '
                f'font-family="\'Consolas\', \'Courier New\', monospace" '
                f'font-size="13px" xml:space="preserve">'
                f'<tspan fill="#ffa657">{esc_key}</tspan>'
                f'<tspan fill="#616e7f">{dots}</tspan>'
                f'<tspan fill="{val_color}">{esc_val}</tspan>'
                f'</text>'
            )

    # Assemble full SVG
    svg_lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CARD_WIDTH} {card_height}" '
        f'width="{CARD_WIDTH}" height="{card_height}">',
        f'  <rect width="{CARD_WIDTH}" height="{card_height}" rx="12" fill="#161b22" stroke="#30363d" stroke-width="1" />',
        '  <!-- Dot Art Avatar -->',
        *circle_elements,
        '  <!-- Neofetch Terminal Text -->',
        *text_elements,
        '</svg>',
    ]

    # Write SVG joined by real newlines
    svg_content = "\n".join(svg_lines)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg_content)

    print(f"Successfully generated profile card: {OUT_PATH} ({CARD_WIDTH}x{card_height})")


if __name__ == "__main__":
    try:
        generate_card()
    except FileNotFoundError as e:
        print(f"\n[!] {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"\n[Error] {e}", file=sys.stderr)
        sys.exit(1)
