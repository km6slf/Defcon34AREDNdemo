#!/usr/bin/env python3
import os
import time
from PIL import Image, ImageDraw, ImageFont

CARDS_DIR = "/home/bill/aredn_pirate_demo/static/cards"
os.makedirs(CARDS_DIR, exist_ok=True)

def create_pirate_card(visitor_info: dict, is_ham: bool = True, date_str: str = None) -> str:
    """
    Generates a pirate-themed PNG card (QSL card for Hams, Greeting card for Non-Hams).
    Returns the absolute filepath to the saved PNG card.
    """
    qso_date = date_str.strip() if date_str and date_str.strip() else time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())
    width, height = 800, 500

    # Pirate themed color palette
    bg_color = (25, 23, 36)         # Deep nautical dark purple/navy
    card_bg = (38, 35, 58)          # Elevated card surface
    border_color = (246, 193, 119)   # Gold / brass pirate accent
    text_primary = (224, 222, 244)   # Soft white/silver
    text_gold = (246, 193, 119)      # Gold
    text_crimson = (235, 111, 146)   # Crimson red
    text_cyan = (156, 207, 216)      # Sea cyan

    # Load local ComfyUI AI-generated background image if available
    comfy_bg_path = "/home/bill/ComfyUI/output/ComfyUI_QSL_BG_00001_.png"
    if os.path.exists(comfy_bg_path):
        try:
            img = Image.open(comfy_bg_path).convert("RGB").resize((width, height))
        except Exception:
            img = Image.new("RGB", (width, height), color=bg_color)
    else:
        img = Image.new("RGB", (width, height), color=bg_color)

    draw = ImageDraw.Draw(img)

    # Draw outer decorative double border
    draw.rectangle([15, 15, width - 15, height - 15], outline=border_color, width=3)
    draw.rectangle([22, 22, width - 22, height - 22], outline=(100, 90, 120), width=1)

    # Create transparent overlay layer for glassmorphism panels
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)

    # Header Banner (Semi-transparent dark purple)
    overlay_draw.rectangle([25, 20, width - 25, 80], fill=(20, 18, 35, 185), outline=border_color, width=1)
    
    # Try default font or basic truetype if available
    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
        font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
        font_body = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
        font_motto = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    except Exception:
        font_title = font_sub = font_large = font_body = font_small = font_motto = ImageFont.load_default()

    # Draw Title Header
    overlay_draw.text((width // 2, 38), "🏴‍☠️ PIRATE INTERNET AREDN MESH 🏴‍☠️", fill=text_gold, font=font_title, anchor="mm")
    overlay_draw.text((width // 2, 65), "DEF CON 34 — Las Vegas, NV | Offline Mesh Station", fill=text_cyan, font=font_sub, anchor="mm")

    # Card Type Badge (Light filled box with high contrast dark text)
    card_type_str = "OFFICIAL AMATEUR RADIO QSL CARD" if is_ham else "HONORARY PIRATE CREW PASS"
    badge_bg_color = (246, 193, 119, 245) if is_ham else (156, 207, 216, 245)  # Light gold or light cyan
    badge_text_color = (15, 12, 25)  # High contrast dark navy/black text
    overlay_draw.rectangle([40, 92, width - 40, 126], fill=badge_bg_color, outline=border_color, width=2)
    overlay_draw.text((width // 2, 109), card_type_str, fill=badge_text_color, font=font_sub, anchor="mm")

    # Main Content Area (Separated into Left Column for Logos and Right Column for Text)
    callsign = visitor_info.get("callsign", "N0CALL")
    name = visitor_info.get("name", "Pirate Visitor")

    right_center = 480  # Center X coordinate for text pane (x: 200 to 760)

    if is_ham:
        # Display Callsign & Operator Name in Right Pane
        overlay_draw.text((right_center, 155), f"CALLSIGN: {callsign}", fill=text_gold, font=font_large, anchor="mm")
        overlay_draw.text((right_center, 202), f"OPERATOR: {name}", fill=text_primary, font=font_body, anchor="mm")
        
        # Grid & QSO Details Box in Right Pane (Taller box with 3 separate rows for FREQ, MODE, DATE!)
        overlay_draw.rectangle([200, 235, width - 40, 390], fill=(15, 15, 30, 190), outline=border_color, width=2)
        overlay_draw.text((220, 252), "FREQ: 5.8 GHz AREDN MESH", fill=text_cyan, font=font_body)
        overlay_draw.text((220, 298), "MODE: Off-Grid Emergency Mesh", fill=text_primary, font=font_body)
        overlay_draw.text((220, 344), f"DATE: {qso_date}", fill=text_gold, font=font_body)

        footer_greeting = f"Ahoy {callsign}!"
        footer_sub = "Ye be verified in the FCC Archives & signed into the AREDN Log!"
    else:
        # Non-Ham Greeting Card in Right Pane
        overlay_draw.text((right_center, 155), f"MATEY: {name}", fill=text_gold, font=font_large, anchor="mm")
        overlay_draw.text((right_center, 202), "RANK: First Mate of the Offline Mesh", fill=text_primary, font=font_body, anchor="mm")
        
        overlay_draw.rectangle([200, 235, width - 40, 390], fill=(15, 15, 30, 190), outline=border_color, width=2)
        overlay_draw.text((right_center, 275), "WELCOME TO THE PIRATE AREDN NETWORK", fill=text_cyan, font=font_body, anchor="mm")
        overlay_draw.text((right_center, 325), "No Internet? No Problem!", fill=text_gold, font=font_body, anchor="mm")
        overlay_draw.text((right_center, 358), "Ye be browsing local RF waves!", fill=text_primary, font=font_small, anchor="mm")

        footer_greeting = f"Arrr! Welcome aboard, {name}!"
        footer_sub = "Scan the QR code to join our mesh!"

    # Footer Quote in Right Pane
    overlay_draw.text((right_center, 408), footer_greeting, fill=text_gold, font=font_body, anchor="mm")
    overlay_draw.text((right_center, 436), footer_sub, fill=text_primary, font=font_small, anchor="mm")
    overlay_draw.text((right_center, 466), "When all else fails, Amateur Radio Emergency Data Network", fill=(246, 193, 119), font=font_motto, anchor="mm")

    # Composite semi-transparent overlay onto background image
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    # Left Column: Paste Pirate Internet Logo (Maximized in left pane x: 22, y: 135)
    logo_path = "/home/bill/Downloads/PirateInternet-TranspBG.jpg"
    if os.path.exists(logo_path):
        try:
            logo = Image.open(logo_path).convert("RGBA")
            logo.thumbnail((165, 250))
            logo_bg = Image.new("RGBA", logo.size, (20, 18, 32, 230))
            logo_composite = Image.alpha_composite(logo_bg, logo)
            img.paste(logo_composite.convert("RGB"), (22, 135))
        except Exception as e:
            print(f"Error embedding logo: {e}")

    # Left Column Bottom: Embed Darker Dedicated Computing Logo (Maximized in left bottom pane x: 20, y: 410)
    dc_logo_path = "/home/bill/Downloads/DC_Logo Black.jpg"
    if not os.path.exists(dc_logo_path):
        dc_logo_path = "/home/bill/Downloads/DC_Black White.jpg"

    if os.path.exists(dc_logo_path):
        try:
            from PIL import ImageOps
            dc_img = Image.open(dc_logo_path).convert("L")
            # Invert white background so text/emblem stands out in bright metallic silver on dark card
            dc_img_inv = ImageOps.invert(dc_img)
            dc_img_inv.thumbnail((210, 75))
            
            # Create sleek bright metallic silver tint
            dc_rgba = Image.new("RGBA", dc_img_inv.size, (230, 235, 250, 255))
            dc_rgba.putalpha(dc_img_inv)
            
            # Paste in left column bottom corner (x: 15, y: 405)
            img.paste(dc_rgba, (15, 405), mask=dc_rgba)
        except Exception as e:
            print(f"Error embedding DC logo: {e}")

    filename = f"card_{int(time.time())}_{callsign if is_ham else 'guest'}.png"
    filepath = os.path.join(CARDS_DIR, filename)
    img.save(filepath)
    print(f"Generated Pirate Card: {filepath}")
    return filename

if __name__ == "__main__":
    sample_ham = {"callsign": "W1AW", "name": "ARRL HQ OPERATOR", "city": "NEWINGTON", "state": "CT"}
    sample_guest = {"name": "Captain Blackbeard"}
    fn1 = create_pirate_card(sample_ham, is_ham=True)
    fn2 = create_pirate_card(sample_guest, is_ham=False)
    print("Test cards generated:", fn1, fn2)
