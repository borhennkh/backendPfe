import requests
import base64
import json
from PIL import Image, ImageDraw
import io
import os

MODAL_URL = "https://borhennkh--storyteller-scene-generator-scenegenerator-generate.modal.run"
OUTPUT_DIR = "test_outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

NEGATIVE_PROMPT = (
    "realistic, photorealistic, dark, scary, violence, blood, adult, "
    "horror, uncanny, text, words, ugly, bad anatomy"
)

# ── Scribble templates (drawn programmatically) ──────────────────────────────

def make_scribble(draw_fn, size=768) -> str:
    img = Image.new("RGB", (size, size), color="black")
    draw = ImageDraw.Draw(img)
    draw_fn(draw, size)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()

def scribble_encounter(draw, s):
    # Two figures facing each other
    cx = s // 2
    draw.ellipse([cx-200-20, 80, cx-200+20, 120], outline="white", width=3)
    draw.line([cx-200, 120, cx-200, 280], fill="white", width=3)
    draw.line([cx-200, 180, cx-240, 240], fill="white", width=3)
    draw.line([cx-200, 180, cx-160, 240], fill="white", width=3)
    draw.line([cx-200, 280, cx-240, 380], fill="white", width=3)
    draw.line([cx-200, 280, cx-160, 380], fill="white", width=3)
    draw.ellipse([cx+200-20, 80, cx+200+20, 120], outline="white", width=3)
    draw.line([cx+200, 120, cx+200, 280], fill="white", width=3)
    draw.line([cx+200, 180, cx+240, 240], fill="white", width=3)
    draw.line([cx+200, 180, cx+160, 240], fill="white", width=3)
    draw.line([cx+200, 280, cx+240, 380], fill="white", width=3)
    draw.line([cx+200, 280, cx+160, 380], fill="white", width=3)

def scribble_obstacle(draw, s):
    # One figure left, large shape blocking right
    draw.ellipse([120, 80, 160, 120], outline="white", width=3)
    draw.line([140, 120, 140, 280], fill="white", width=3)
    draw.line([140, 180, 100, 240], fill="white", width=3)
    draw.line([140, 180, 180, 240], fill="white", width=3)
    draw.line([140, 280, 100, 380], fill="white", width=3)
    draw.line([140, 280, 180, 380], fill="white", width=3)
    draw.rectangle([350, 100, 700, 650], outline="white", width=4)
    draw.line([350, 100, 700, 650], fill="white", width=2)
    draw.line([700, 100, 350, 650], fill="white", width=2)

def scribble_choice(draw, s):
    # Figure at bottom center, two paths going up
    cx = s // 2
    draw.ellipse([cx-20, 580, cx+20, 620], outline="white", width=3)
    draw.line([cx, 620, cx, 700], fill="white", width=3)
    draw.line([cx, 660, cx-40, 700], fill="white", width=3)
    draw.line([cx, 660, cx+40, 700], fill="white", width=3)
    draw.line([cx, 580, cx-200, 100], fill="white", width=3)
    draw.line([cx, 580, cx+200, 100], fill="white", width=3)

def scribble_consequence(draw, s):
    # Two figures close together, one reaching to the other
    cx = s // 2
    draw.ellipse([cx-80, 100, cx-40, 140], outline="white", width=3)
    draw.line([cx-60, 140, cx-60, 300], fill="white", width=3)
    draw.line([cx-60, 200, cx-20, 260], fill="white", width=3)
    draw.line([cx-60, 300, cx-100, 420], fill="white", width=3)
    draw.line([cx-60, 300, cx-20, 420], fill="white", width=3)
    draw.ellipse([cx+40, 100, cx+80, 140], outline="white", width=3)
    draw.line([cx+60, 140, cx+60, 300], fill="white", width=3)
    draw.line([cx+60, 200, cx+20, 260], fill="white", width=3)
    draw.line([cx+60, 300, cx+20, 420], fill="white", width=3)
    draw.line([cx+60, 300, cx+100, 420], fill="white", width=3)

def scribble_resolution(draw, s):
    # Single figure center, arms open wide
    cx = s // 2
    draw.ellipse([cx-20, 80, cx+20, 120], outline="white", width=3)
    draw.line([cx, 120, cx, 300], fill="white", width=3)
    draw.line([cx, 180, cx-180, 220], fill="white", width=4)
    draw.line([cx, 180, cx+180, 220], fill="white", width=4)
    draw.line([cx, 300, cx-60, 440], fill="white", width=3)
    draw.line([cx, 300, cx+60, 440], fill="white", width=3)
    draw.arc([50, 500, s-50, s-50], start=200, end=340, fill="white", width=3)

# ── Test cases ────────────────────────────────────────────────────────────────

TESTS = [
    {
        "name": "beat1_encounter_courage",
        "scribble": scribble_encounter,
        "prompt": "a brave fairy and a friendly dragon meeting in a glowing enchanted forest, children's book watercolor illustration, soft pastel colors, warm light, magical atmosphere, cute friendly characters",
    },
    {
        "name": "beat2_obstacle_discovery",
        "scribble": scribble_obstacle,
        "prompt": "a curious unicorn facing a large mysterious ancient door covered in glowing runes, children's book illustration, soft watercolor, bright warm colors, adventurous mood, friendly and safe",
    },
    {
        "name": "beat3_choice_friendship",
        "scribble": scribble_choice,
        "prompt": "a small fairy standing at a magical crossroads in a colorful forest, two glowing paths ahead, children's book watercolor illustration, soft colors, gentle lighting, whimsical",
    },
    {
        "name": "beat4_consequence_forgiveness",
        "scribble": scribble_consequence,
        "prompt": "a dragon and a fairy holding hands in a sunny meadow, warm smile, children's book illustration, soft watercolor, bright joyful colors, heartwarming scene",
    },
    {
        "name": "beat5_resolution_courage",
        "scribble": scribble_resolution,
        "prompt": "a triumphant fairy standing on a hilltop with arms open wide, golden sunset behind, children's book watercolor illustration, warm golden light, victorious happy mood, soft colors",
    },
]

# ── Run tests ─────────────────────────────────────────────────────────────────

print(f"Testing Modal endpoint: {MODAL_URL}")
print(f"Running {len(TESTS)} scene generation tests...\n")
print("NOTE: First request may take 3-5 minutes (cold start — model loading)")
print("Subsequent requests will be much faster (~30-60 seconds)\n")

for i, test in enumerate(TESTS):
    print(f"[{i+1}/{len(TESTS)}] Generating: {test['name']}...")

    control_b64 = make_scribble(test["scribble"])

    try:
        response = requests.post(
            MODAL_URL,
            json={
                "prompt": test["prompt"],
                "negative_prompt": NEGATIVE_PROMPT,
                "control_image": control_b64,
            },
            timeout=600,
        )

        if response.status_code == 200:
            data = response.json()
            image_bytes = base64.b64decode(data["image"])
            output_path = f"{OUTPUT_DIR}/{test['name']}.png"
            with open(output_path, "wb") as f:
                f.write(image_bytes)
            print(f"  ✓ Saved → {output_path}")

            # Also save the scribble for comparison
            scribble_img = Image.new("RGB", (768, 768), color="black")
            draw = ImageDraw.Draw(scribble_img)
            test["scribble"](draw, 768)
            scribble_img.save(f"{OUTPUT_DIR}/{test['name']}_scribble.png")

        else:
            print(f"  ✗ Error {response.status_code}: {response.text}")

    except requests.exceptions.Timeout:
        print(f"  ✗ Timeout — Modal cold start taking too long, try again")
    except Exception as e:
        print(f"  ✗ Failed: {e}")

print(f"\nDone. Check the '{OUTPUT_DIR}/' folder for results.")
print("For each beat you'll see: the scribble template + the generated scene.")
print("Check: does the character position match the scribble structure?")
