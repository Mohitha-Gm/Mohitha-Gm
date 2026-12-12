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
    """Draw a Santa hat tilted down to the right with a cream brim (tuned for the 736x736 pfp)."""
    ss = 3  # supersampling for smooth edges
    w, h = img.size
    s = w / 736 * ss
    W, H = w * ss, h * ss

    def pts(points):
        return [(x * s, y * s) for x, y in points]

    def bez(p0, p1, p2, p3, n=40):
        out = []
        for i in range(n + 1):
            t = i / n
            u = 1 - t
            out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                        u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
        return out

    def solid(color):
        return Image.new("RGB", (W, H), color)

    def mask(draw_fn, blur=0.6):
        m = Image.new("L", (W, H), 0)
        draw_fn(ImageDraw.Draw(m))
        return m.filter(ImageFilter.GaussianBlur(blur * s))

    base = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)

    # Brim centre line: high on the left, sloping down to the right, gently arched
    L, R = (210, 88), (540, 182)
    centre = bez(L, (320, 92), (440, 130), R)
    bt = 84  # brim thickness

    def band(a, b):
        """Polygon between offsets a and b (fractions of bt, -0.5 = top edge) along the brim."""
        top, bot = [], []
        for i, (x, y) in enumerate(centre):
            j0, j1 = max(0, i - 1), min(len(centre) - 1, i + 1)
            dx, dy = centre[j1][0] - centre[j0][0], centre[j1][1] - centre[j0][1]
            n = math.hypot(dx, dy)
            nx, ny = -dy / n, dx / n  # normal pointing down
            top.append((x + nx * a * bt, y + ny * a * bt))
            bot.append((x + nx * b * bt, y + ny * b * bt))
        return top + bot[::-1]

    # Soft shadow the hat casts on the hair and forehead
    shadow = mask(lambda d: d.polygon(pts(band(0.3, 0.85)), fill=120), 14)
    base = Image.composite(solid((0, 0, 0)), base, shadow)

    # Red body: rises from the brim, rounds over the top, flops down on the right
    tip = (596, 205)
    outline = (bez((214, 60), (220, 8), (290, -22), (385, -18)) +
               bez((385, -18), (500, -12), (600, 40), tip)[1:] +
               bez(tip, (585, 214), (566, 210), (552, 172))[1:] +
               [(x, y) for x, y in reversed(centre)])
    body = mask(lambda d: d.polygon(pts(outline), fill=255))
    grad = Image.linear_gradient("L").rotate(-30).resize((W, H))
    red = Image.composite(solid((176, 14, 26)), solid((232, 40, 46)), grad)
    # Darker inside of the fold where the top flops over to the right
    fold = mask(lambda d: d.polygon(pts(bez((392, 30), (470, 34), (530, 80), (548, 150)) +
                                        [(512, 150), (470, 95), (420, 60)]), fill=200), 16)
    red = Image.composite(solid((128, 8, 18)), red, fold)
    sheen = mask(lambda d: d.line(pts(bez((236, 52), (250, 12), (300, -4), (360, -6))),
                                  fill=110, width=int(18 * s)), 12)
    red = Image.composite(solid((252, 110, 110)), red, sheen)
    base = Image.composite(red, base, body)

    # Cream brim, lighter on top and shaded underneath (all shading clipped to the brim)
    brim_m = mask(lambda d: d.polygon(pts(band(-0.5, 0.5)), fill=255), 1.0)
    cream = solid((224, 218, 192))
    cream = Image.composite(solid((240, 236, 218)), cream, mask(lambda d: d.polygon(pts(band(-0.6, -0.08)), fill=190), 9))
    cream = Image.composite(solid((190, 180, 148)), cream, mask(lambda d: d.polygon(pts(band(0.2, 0.7)), fill=170), 8))
    noise = Image.effect_noise((W, H), 40).filter(ImageFilter.GaussianBlur(1.2 * s))
    cream = Image.composite(solid((250, 248, 236)), cream, noise.point(lambda v: max(0, v - 128) // 3))
    base = Image.composite(cream, base, brim_m)

    # Pom-pom: white sphere lit from the upper left
    pcx, pcy, pr = 548, 248, 54
    ball = mask(lambda d: d.ellipse(pts([(pcx - pr, pcy - pr), (pcx + pr, pcy + pr)]), fill=255), 1.0)
    base = Image.composite(solid((232, 232, 234)), base, ball)
    dark = mask(lambda d: d.ellipse(pts([(pcx - pr * 0.55, pcy - pr * 0.55), (pcx + pr * 1.6, pcy + pr * 1.6)]), fill=150), 14)
    base = Image.composite(solid((176, 178, 186)), base, Image.composite(Image.new("L", (W, H), 0), dark,
                                                                        Image.eval(ball, lambda v: 255 - v)))
    lite = mask(lambda d: d.ellipse(pts([(pcx - pr * 0.75, pcy - pr * 0.8), (pcx + pr * 0.15, pcy + pr * 0.1)]), fill=220), 12)
    base = Image.composite(solid((255, 255, 255)), base, Image.composite(Image.new("L", (W, H), 0), lite,
                                                                        Image.eval(ball, lambda v: 255 - v)))

    return base.resize((w, h), Image.Resampling.LANCZOS)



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
