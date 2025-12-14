import os
import json
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

# ==================== CONFIG ==================== #

DATA_FILE = "yp.json"
BG_PAGE_1 = "bg-07.png"
OUTPUT_DIR = "guests"

FONT_NAME_BOLD = "fonts/SFProDisplay-BoldItalic.ttf"
FONT_POSITION = "fonts/SF-Pro-Display-LightItalic.ttf"

PDF_WIDTH = 1064
PDF_HEIGHT = 1654

NAME_FONT_SIZE = 130
POSITION_FONT_SIZE = 70
POSITION_MIN_FONT_SIZE = 42

LINE_SPACING_NAME = 20
LINE_SPACING_POSITION = 10
LINE_SPACING_POSITION_TIGHT = 4

# Space between Position 1 and Position 2
POSITION_BLOCK_SPACING = 20

PAGE_1_NAME_X = 100
PAGE_1_NAME_TOP_Y = 480
PAGE_1_POSITION_X = 110
PAGE_1_POSITION_BOTTOM_Y = 1050

# Enhanced spacing adjustments based on content
SPACING_RULES = {
    "1_line": {
        "name_shift": 40,
        "position_shift": -40,
        "position_spacing": LINE_SPACING_POSITION
    },
    "2_lines": {
        "name_shift": 30,
        "position_shift": -30,
        "position_spacing": LINE_SPACING_POSITION
    },
    "3_lines": {
        "name_shift": 0,
        "position_shift": 0,
        "position_spacing": LINE_SPACING_POSITION - 2
    },
    "4_lines": {
        "name_shift": 0,
        "position_shift": 50, 
        "position_spacing": LINE_SPACING_POSITION_TIGHT
    }
}

PAGE_1_NAME_COLOR = "white"
PAGE_1_POSITION_COLOR = "white"

# ============================================== #

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------- TEXT HELPERS ---------- #

def wrap_text(draw, text, font, max_width):
    """Wrap text to fit within max_width."""
    words = text.split()
    lines, current = [], ""

    for word in words:
        test = current + (" " if current else "") + word
        if draw.textlength(test, font=font) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def split_text_into_two_lines(draw, text, font, max_width):
    """Try to split text into exactly two balanced lines."""
    lines = wrap_text(draw, text, font, max_width)
    if len(lines) == 2:
        return lines
    if len(lines) > 2:
        return None

    # If it's one line, try to split it in the middle
    words = text.split()
    if len(words) == 1:
        return [text]
    
    mid = len(words) // 2
    return [" ".join(words[:mid]), " ".join(words[mid:])]


def get_name_font_and_lines(draw, text, max_width):
    """Find the best font size for name that fits in max 2 lines."""
    size = NAME_FONT_SIZE
    while size >= 12:
        font = ImageFont.truetype(FONT_NAME_BOLD, size)
        lines = split_text_into_two_lines(draw, text, font, max_width)
        if lines:
            return font, lines
        size -= 2
    return ImageFont.truetype(FONT_NAME_BOLD, 12), [text]


def draw_text(draw, lines, font, x, y, color, spacing):
    """Draw multiple lines of text and return total height used."""
    line_height = font.size + spacing
    for i, line in enumerate(lines):
        draw.text((x, y + i * line_height), line, font=font, fill=color)
    return len(lines) * line_height - spacing


def draw_wrapped_text(draw, text, font, x, y, color, max_width, spacing):
    """Wrap and draw text, returning the height used."""
    lines = wrap_text(draw, text, font, max_width)
    return draw_text(draw, lines, font, x, y, color, spacing)


def get_position_font_that_fits(draw, texts, max_width):
    """Find the largest font size that fits all position texts in max 4 lines."""
    size = POSITION_FONT_SIZE
    while size >= POSITION_MIN_FONT_SIZE:
        font = ImageFont.truetype(FONT_POSITION, size)
        total_lines = sum(len(wrap_text(draw, t, font, max_width)) for t in texts)
        if total_lines <= 4:
            return font, total_lines
        size -= 2
    font = ImageFont.truetype(FONT_POSITION, POSITION_MIN_FONT_SIZE)
    total_lines = sum(len(wrap_text(draw, t, font, max_width)) for t in texts)
    return font, total_lines


def measure_height_with_block_spacing(draw, texts, font, max_width, spacing):
    """Calculate the total height needed for all texts with spacing between blocks."""
    if not texts:
        return 0
    
    total = 0
    for i, text in enumerate(texts):
        lines = wrap_text(draw, text, font, max_width)
        line_height = font.size + spacing
        total += len(lines) * line_height
        
        # Add extra spacing between Position 1 and Position 2
        if i < len(texts) - 1:
            total += POSITION_BLOCK_SPACING
    
    # Remove the last line's spacing since it's not needed
    return total - spacing if total else 0

# ---------- PAGE CREATION ---------- #

def create_page(bg_path, guest):
    """Create a single badge page with proper spacing."""
    img = Image.open(bg_path).convert("RGBA")
    draw = ImageDraw.Draw(img)

    max_width = PDF_WIDTH - 200

    # ===== POSITION TEXTS =====
    position_texts = [
        guest[k] for k in ("Position 1", "Position 2")
        if k in guest and guest[k].strip()
    ]

    font_position, total_lines = get_position_font_that_fits(
        draw, position_texts, max_width
    )

    # ===== APPLY SPACING RULES BASED ON LINE COUNT =====
    line_category = f"{min(total_lines, 4)}_line{'s' if total_lines > 1 else ''}"
    rules = SPACING_RULES.get(line_category, SPACING_RULES["3_lines"])
    
    name_shift = rules["name_shift"]
    position_shift = rules["position_shift"]
    position_spacing = rules["position_spacing"]

    # ===== NAME =====
    font_name, name_lines = get_name_font_and_lines(
        draw, guest["Full Name"], max_width
    )

    draw_text(
        draw,
        name_lines,
        font_name,
        PAGE_1_NAME_X,
        PAGE_1_NAME_TOP_Y + name_shift,
        PAGE_1_NAME_COLOR,
        LINE_SPACING_NAME
    )

    # ===== POSITIONS (BOTTOM ANCHORED) =====
    total_height = measure_height_with_block_spacing(
        draw,
        position_texts,
        font_position,
        max_width,
        position_spacing
    )

    y = PAGE_1_POSITION_BOTTOM_Y - total_height + position_shift

    for i, text in enumerate(position_texts):
        height = draw_wrapped_text(
            draw,
            text,
            font_position,
            PAGE_1_POSITION_X,
            y,
            PAGE_1_POSITION_COLOR,
            max_width,
            position_spacing
        )
        y += height + position_spacing
        
        # Add extra spacing between Position 1 and Position 2
        if i < len(position_texts) - 1:
            y += POSITION_BLOCK_SPACING

    return img

# ---------- PDF ---------- #

def images_to_pdf(images, output_path):
    """Convert a list of PIL images to a multi-page PDF."""
    c = canvas.Canvas(output_path, pagesize=(PDF_WIDTH, PDF_HEIGHT))
    for img in images:
        c.drawImage(ImageReader(img), 0, 0, width=PDF_WIDTH, height=PDF_HEIGHT)
        c.showPage()
    c.save()

# ---------- MAIN ---------- #

def main():
    """Main function to generate all guest badges."""
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        guests = json.load(f)

    for idx, guest in enumerate(guests):
        # Create 2 identical pages for each guest
        pages = [create_page(BG_PAGE_1, guest) for _ in range(2)]

        index_str = str(idx).zfill(3)
        safe_name = guest["Full Name"].replace(" ", "-")
        output_pdf = os.path.join(OUTPUT_DIR, f"{index_str}-{safe_name}.pdf")

        images_to_pdf(pages, output_pdf)
        print(f"✔ Created badge for {guest['Full Name']}")

    print("\n✅ ALL GUEST BADGES GENERATED SUCCESSFULLY!")

if __name__ == "__main__":
    main()