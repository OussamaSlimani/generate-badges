import os
import json
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import qrcode

# ==================== CONFIG ==================== #

DATA_FILE = "participants.json"
BG_PAGE_1 = "bg-08.png"
BG_PAGE_2 = "bg-09.png"
OUTPUT_DIR = "participants"

FONT_NAME_BOLD = "fonts/SFProDisplay-BoldItalic.ttf"
FONT_BRANCH = "fonts/SF-Pro-Display-LightItalic.ttf"
FONT_ROLE = "fonts/SFProDisplay-BoldItalic.ttf"

PDF_WIDTH = 1064
PDF_HEIGHT = 1654

NAME_FONT_SIZE = 140
BRANCH_FONT_SIZE = 90
ROLE_FONT_SIZE = 80

LINE_SPACING_NAME = 20
LINE_SPACING_BRANCH = 10

NAME_TO_BRANCH_SPACING = 60
BRANCH_TO_ROLE_SPACING = 60

PAGE_1_NAME_X = 110
PAGE_1_NAME_Y = 480
PAGE_1_NAME_COLOR = "white"

PAGE_1_BRANCH_X = 110
PAGE_1_BRANCH_Y = 500
PAGE_1_BRANCH_COLOR = "white"

PAGE_1_ROLE_X = 110
PAGE_1_ROLE_Y = 650
PAGE_1_ROLE_COLOR = "white"

PAGE_2_NAME_X = 110
PAGE_2_NAME_Y = 480
PAGE_2_NAME_COLOR = "white"

PAGE_2_BRANCH_X = 110
PAGE_2_BRANCH_Y = 500
PAGE_2_BRANCH_COLOR = "white"

QR_SIZE = 460
QR_X = (PDF_WIDTH - QR_SIZE) // 2
QR_Y = 1070
QR_BORDER_WIDTH = 10
QR_BORDER_RADIUS = 30

# ============================================== #

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------- TEXT HELPERS ---------- #

def split_text_into_two_lines(draw, text, font, max_width):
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

    if len(lines) == 2:
        return lines
    if len(lines) > 2:
        return None

    mid = len(words) // 2
    return [" ".join(words[:mid]), " ".join(words[mid:])]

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
        draw.text((x, y + i * line_height), line, font=font, fill=color)
    return len(lines) * line_height - line_spacing

def get_single_line_font(draw, text, font_path, max_width, initial_size, min_size=20):
    font_size = initial_size
    while font_size >= min_size:
        font = ImageFont.truetype(font_path, font_size)
        if draw.textlength(text, font=font) <= max_width:
            return font
        font_size -= 2
    return ImageFont.truetype(font_path, min_size)

def draw_single_line_text(draw, text, font, x, y, color):
    draw.text((x, y), text, font=font, fill=color)
    return font.size

# ---------- QR HELPERS ---------- #

def generate_qr_code(data, size):
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    return qr_img.resize((size, size), Image.LANCZOS)

def create_rounded_rectangle_mask(size, radius):
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([(0, 0), size], radius=radius, fill=255)
    return mask

def add_qr_with_border(img, qr_code, x, y, border_width, border_radius):
    size = (qr_code.width + 2 * border_width, qr_code.height + 2 * border_width)
    bg = Image.new("RGBA", size, (255, 255, 255, 255))
    mask = create_rounded_rectangle_mask(size, border_radius)
    bg.putalpha(mask)
    bg.paste(qr_code.convert("RGBA"), (border_width, border_width))
    img.paste(bg, (x - border_width, y - border_width), bg)

# ---------- PAGE CREATION ---------- #

def create_page_1(bg_path, participant):
    img = Image.open(bg_path).convert("RGBA")
    draw = ImageDraw.Draw(img)
    max_width = PDF_WIDTH - 200

    font_name, name_lines = get_name_font_and_lines(
        draw, participant["name"], max_width, NAME_FONT_SIZE
    )

    name_height = draw_text(
        draw, name_lines, font_name,
        PAGE_1_NAME_X, PAGE_1_NAME_Y,
        PAGE_1_NAME_COLOR, LINE_SPACING_NAME
    )

    branch_y = PAGE_1_NAME_Y + name_height + NAME_TO_BRANCH_SPACING
    branch_text = f"IEEE {participant['studentBranch']} SB"

    font_branch = get_single_line_font(
        draw, branch_text, FONT_BRANCH, max_width, BRANCH_FONT_SIZE
    )

    branch_height = draw_single_line_text(
        draw, branch_text, font_branch,
        PAGE_1_BRANCH_X, branch_y,
        PAGE_1_BRANCH_COLOR
    )

    role_y = branch_y + branch_height + BRANCH_TO_ROLE_SPACING
    font_role = ImageFont.truetype(FONT_ROLE, ROLE_FONT_SIZE)

    draw.text(
        (PAGE_1_ROLE_X, role_y),
        participant["role"],
        font=font_role,
        fill=PAGE_1_ROLE_COLOR
    )

    return img

def create_page_2(bg_path, participant):
    img = Image.open(bg_path).convert("RGBA")
    draw = ImageDraw.Draw(img)
    max_width = PDF_WIDTH - 200

    font_name, name_lines = get_name_font_and_lines(
        draw, participant["name"], max_width, NAME_FONT_SIZE
    )

    name_height = draw_text(
        draw, name_lines, font_name,
        PAGE_2_NAME_X, PAGE_2_NAME_Y,
        PAGE_2_NAME_COLOR, LINE_SPACING_NAME
    )

    branch_y = PAGE_2_NAME_Y + name_height + NAME_TO_BRANCH_SPACING
    branch_text = f"IEEE {participant['studentBranch']} SB"

    font_branch = get_single_line_font(
        draw, branch_text, FONT_BRANCH, max_width, BRANCH_FONT_SIZE
    )

    draw_single_line_text(
        draw, branch_text, font_branch,
        PAGE_2_BRANCH_X, branch_y,
        PAGE_2_BRANCH_COLOR
    )

    qr_code = generate_qr_code(participant["id"], QR_SIZE)
    add_qr_with_border(img, qr_code, QR_X, QR_Y, QR_BORDER_WIDTH, QR_BORDER_RADIUS)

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
    # Ensure output directory exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        participants = json.load(f)

    for idx, p in enumerate(participants, 1):
        page1 = create_page_1(BG_PAGE_1, p)
        page2 = create_page_2(BG_PAGE_2, p)

        filename = f"{str(idx).zfill(3)}-{p['name'].replace(' ', '-')}.pdf"
        output = os.path.join(OUTPUT_DIR, filename)

        images_to_pdf([page1, page2], output)
        print(f"- Created badge for {p['name']}")

    print("\n✅ ALL BADGES GENERATED SUCCESSFULLY")


if __name__ == "__main__":
    main()
