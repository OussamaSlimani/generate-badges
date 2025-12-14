import os
import json
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

# ==================== CONFIG ==================== #

DATA_FILE = "nour.json"
BG_PAGE_1 = "bg-v2-01.png"
OUTPUT_DIR = "oc"

FONT_NAME_BOLD = "fonts/SFProDisplay-BoldItalic.ttf"
FONT_BRANCH = "fonts/SF-Pro-Display-LightItalic.ttf"
FONT_ROLE = "fonts/SFProDisplay-BoldItalic.ttf"

PDF_WIDTH = 1064
PDF_HEIGHT = 1654

NAME_FONT_SIZE = 140
BRANCH_FONT_SIZE = 95
ROLE_FONT_SIZE = 90

LINE_SPACING_NAME = 20
LINE_SPACING_BRANCH = 10

NAME_TO_BRANCH_SPACING = 60
BRANCH_TO_ROLE_SPACING = 60

PAGE_1_NAME_X = 110
PAGE_1_NAME_Y = 480
PAGE_1_NAME_COLOR = "#042729"

PAGE_1_BRANCH_X = 110
PAGE_1_BRANCH_Y = 500
PAGE_1_BRANCH_COLOR = "#042729"

PAGE_1_ROLE_X = 110
PAGE_1_ROLE_Y = 650
PAGE_1_ROLE_COLOR = "#042729"

# ============================================== #

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ---------- TEXT HELPERS ---------- #

def split_text_into_two_lines(draw, text, font, max_width):
    words = text.split()

    # Normal wrapping
    lines = []
    current = ""

    for word in words:
        test = current + (" " if current else "") + word
        if draw.textlength(test, font=font) <= max_width:
            current = test
        else:
            lines.append(current)
            current = word
    lines.append(current)

    # Exactly 2 lines
    if len(lines) == 2:
        return lines

    # More than 2 lines → font too big
    if len(lines) > 2:
        return None

    # Only 1 line → force split
    mid = len(words) // 2
    return [
        " ".join(words[:mid]),
        " ".join(words[mid:])
    ]


def get_name_font_and_lines(draw, text, max_width, initial_size, min_size=12):
    font_size = initial_size

    while font_size >= min_size:
        font = ImageFont.truetype(FONT_NAME_BOLD, font_size)
        lines = split_text_into_two_lines(draw, text, font, max_width)

        if lines is not None:
            return font, lines

        font_size -= 2

    font = ImageFont.truetype(FONT_NAME_BOLD, min_size)
    return font, split_text_into_two_lines(draw, text, font, max_width)


def draw_text(draw, lines, font, x, y, color, line_spacing):
    line_height = font.size + line_spacing
    for i, line in enumerate(lines):
        draw.text(
            (x, y + i * line_height),
            line,
            font=font,
            fill=color
        )
    return len(lines) * line_height - line_spacing


def draw_wrapped_text(draw, text, font, x, y, color, max_width, line_spacing):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        test = current + (" " if current else "") + word
        if draw.textlength(test, font=font) <= max_width:
            current = test
        else:
            lines.append(current)
            current = word
    lines.append(current)

    return draw_text(draw, lines, font, x, y, color, line_spacing)


# ---------- PAGE CREATION ---------- #

def create_page(bg_path, participant):
    img = Image.open(bg_path).convert("RGBA")
    draw = ImageDraw.Draw(img)

    max_width = PDF_WIDTH - 200

    # ===== NAME (ALWAYS 2 LINES) =====
    font_name, name_lines = get_name_font_and_lines(
        draw,
        participant["name"],
        max_width=max_width,
        initial_size=NAME_FONT_SIZE
    )

    name_height = draw_text(
        draw,
        name_lines,
        font_name,
        PAGE_1_NAME_X,
        PAGE_1_NAME_Y,
        PAGE_1_NAME_COLOR,
        LINE_SPACING_NAME
    )

    # ===== BRANCH =====
    font_branch = ImageFont.truetype(FONT_BRANCH, BRANCH_FONT_SIZE)
    branch_y = PAGE_1_NAME_Y + name_height + NAME_TO_BRANCH_SPACING

    branch_height = draw_wrapped_text(
        draw,
        f"IEEE {participant['studentBranch']} SB",
        font_branch,
        PAGE_1_BRANCH_X,
        branch_y,
        PAGE_1_BRANCH_COLOR,
        max_width,
        LINE_SPACING_BRANCH
    )

    # ===== ROLE =====
    font_role = ImageFont.truetype(FONT_ROLE, ROLE_FONT_SIZE)
    role_y = branch_y + branch_height + BRANCH_TO_ROLE_SPACING

    draw_wrapped_text(
        draw,
        "ORGANIZER",
        font_role,
        PAGE_1_ROLE_X,
        role_y,
        PAGE_1_ROLE_COLOR,
        max_width,
        LINE_SPACING_NAME
    )

    return img


# ---------- PDF ---------- #

def images_to_pdf(images, output_path):
    c = canvas.Canvas(output_path, pagesize=(PDF_WIDTH, PDF_HEIGHT))
    for img in images:
        c.drawImage(ImageReader(img), 0, 0, width=PDF_WIDTH, height=PDF_HEIGHT)
        c.showPage()
    c.save()


# ---------- MAIN ---------- #

def main():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        participants = json.load(f)

    for idx, p in enumerate(participants):
        page1 = create_page(BG_PAGE_1, p)
        page2 = create_page(BG_PAGE_1, p)

        index_str = str(idx).zfill(3)
        safe_name = p["name"].replace(" ", "-")
        output_pdf = os.path.join(OUTPUT_DIR, f"{index_str}-{safe_name}.pdf")

        images_to_pdf([page1, page2], output_pdf)
        print(f"✔ Created badge for {p['name']}")

    print("\n✅ ALL BADGES GENERATED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
