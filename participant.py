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

# Page 1 positioning (same as organizers)
PAGE_1_NAME_X = 110
PAGE_1_NAME_Y = 480
PAGE_1_NAME_COLOR = "white"

PAGE_1_BRANCH_X = 110
PAGE_1_BRANCH_Y = 500
PAGE_1_BRANCH_COLOR = "white"

PAGE_1_ROLE_X = 110
PAGE_1_ROLE_Y = 650
PAGE_1_ROLE_COLOR = "white"

# Page 2 positioning (name and branch)
PAGE_2_NAME_X = 110
PAGE_2_NAME_Y = 480
PAGE_2_NAME_COLOR = "white"

PAGE_2_BRANCH_X = 110
PAGE_2_BRANCH_Y = 500
PAGE_2_BRANCH_COLOR = "white"

# QR Code settings
QR_SIZE = 460  # Size of the QR code
QR_X = (PDF_WIDTH - QR_SIZE) // 2 
QR_Y = 1070
QR_BORDER_WIDTH = 10 
QR_BORDER_RADIUS = 30  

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


# ---------- QR CODE HELPERS ---------- #

def generate_qr_code(data, size):
    """Generate a QR code image with the given data"""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)
    
    qr_img = qr.make_image(fill_color="black", back_color="white")
    qr_img = qr_img.resize((size, size), Image.LANCZOS)
    
    return qr_img


def create_rounded_rectangle_mask(size, radius):
    """Create a rounded rectangle mask"""
    mask = Image.new('L', size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([(0, 0), size], radius=radius, fill=255)
    return mask


def add_qr_with_border(img, qr_code, x, y, border_width, border_radius):
    """Add QR code with white border and rounded corners to the badge"""
    qr_with_border_size = (
        qr_code.width + 2 * border_width,
        qr_code.height + 2 * border_width
    )
    
    # Create white background with rounded corners
    qr_background = Image.new('RGBA', qr_with_border_size, (255, 255, 255, 255))
    mask = create_rounded_rectangle_mask(qr_with_border_size, border_radius)
    qr_background.putalpha(mask)
    
    # Paste QR code onto white background
    qr_rgba = qr_code.convert('RGBA')
    qr_background.paste(qr_rgba, (border_width, border_width))
    
    # Paste the complete QR code with border onto the badge
    img.paste(qr_background, (x - border_width, y - border_width), qr_background)


# ---------- PAGE CREATION ---------- #

def create_page_1(bg_path, participant):
    """Create page 1 with name, branch, and role"""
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
        participant['role'],
        font_role,
        PAGE_1_ROLE_X,
        role_y,
        PAGE_1_ROLE_COLOR,
        max_width,
        LINE_SPACING_NAME
    )

    return img


def create_page_2(bg_path, participant):
    """Create page 2 with name, branch, and QR code"""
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
        PAGE_2_NAME_X,
        PAGE_2_NAME_Y,
        PAGE_2_NAME_COLOR,
        LINE_SPACING_NAME
    )

    # ===== BRANCH =====
    font_branch = ImageFont.truetype(FONT_BRANCH, BRANCH_FONT_SIZE)
    branch_y = PAGE_2_NAME_Y + name_height + NAME_TO_BRANCH_SPACING

    draw_wrapped_text(
        draw,
        f"IEEE {participant['studentBranch']} SB",
        font_branch,
        PAGE_2_BRANCH_X,
        branch_y,
        PAGE_2_BRANCH_COLOR,
        max_width,
        LINE_SPACING_BRANCH
    )

    # ===== QR CODE =====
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
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        participants = json.load(f)

    total = len(participants)

    for idx, p in enumerate(participants, start=1):
        # Make branch folder if it doesn't exist
        branch_folder = os.path.join(OUTPUT_DIR, p["studentBranch"])
        if not os.path.exists(branch_folder):
            os.makedirs(branch_folder, exist_ok=True)
            print(f"📂 Created folder for branch '{p['studentBranch']}'")

        # Create both pages
        page1 = create_page_1(BG_PAGE_1, p)
        page2 = create_page_2(BG_PAGE_2, p)

        # Generate output filename
        index_str = str(idx).zfill(3)
        safe_name = p["name"].replace(" ", "-")
        output_pdf = os.path.join(branch_folder, f"{index_str}-{safe_name}.pdf")

        # Create PDF with both pages
        images_to_pdf([page1, page2], output_pdf)

        # Simple progress output
        print(f"[{idx}/{total}] ✔ Created badge for {p['name']} (ID: {p['id']})")

    print(f"\n✅ ALL {total} PARTICIPANT BADGES GENERATED SUCCESSFULLY!")
    print(f"📁 Output directory: {OUTPUT_DIR}")




if __name__ == "__main__":
    main()