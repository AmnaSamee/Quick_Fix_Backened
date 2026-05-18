import os
import time
from pathlib import Path
from google import genai
from PIL import Image
from dotenv import load_dotenv

# Load env for API Key
load_dotenv(Path(__file__).parent.parent / ".env")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# --- Config ---
SCRIPT_DIR = Path(__file__).parent
RAW_IMAGES = SCRIPT_DIR / "raw_images"
LABELS_DIR = SCRIPT_DIR / "dataset" / "labels" / "train"  # Start with train
LABELS_DIR.mkdir(parents=True, exist_ok=True)

CLASS_NAMES = ["2-pin", "3-pin", "USB", "Type-C", "Round", "Industrial"]

# Prompt for Gemini to get YOLO format labels
PROMPT = """
You are a computer vision data labeling assistant. 
Identify the electrical socket in the image and return its coordinates in YOLO format.

Socket Categories (Class IDs):
0: 2-pin
1: 3-pin
2: USB
3: Type-C
4: Round
5: Industrial

Output Format:
Return ONLY the following line:
<class_id> <x_center> <y_center> <width> <height>

Definitions:
- x_center, y_center, width, height are all normalized (0 to 1) relative to image size.
- If there are multiple, return only the primary one.
- If no socket found, return "None".
"""

def generate_labels():
    if not GOOGLE_API_KEY:
        print("[ERR] GOOGLE_API_KEY not found in .env")
        return

    client = genai.Client(api_key=GOOGLE_API_KEY)
    
    # Get all images
    images = list(RAW_IMAGES.glob("*.jpg")) + list(RAW_IMAGES.glob("*.png"))
    print(f"[INFO] Found {len(images)} images to label.")

    count = 0
    for img_path in images:
        label_file = LABELS_DIR / (img_path.stem + ".txt")
        
        # Skip if already exists
        if label_file.exists():
            continue

        print(f"[AI] Labeling {img_path.name}...")
        try:
            img = Image.open(img_path)
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=[PROMPT, img]
            )
            
            label_text = response.text.strip()
            
            if "None" in label_text or not any(char.isdigit() for char in label_text):
                print(f"   [SKIP] No socket detected by AI.")
                continue

            # Basic validation: check if it looks like YOLO format
            parts = label_text.split()
            if len(parts) == 5:
                with open(label_file, "w") as f:
                    f.write(label_text)
                print(f"   [OK] Saved label: {label_text}")
                count += 1
            else:
                print(f"   [WARN] Invalid response format: {label_text}")

            # Avoid hitting rate limits (Free tier is roughly 15 RPM)
            time.sleep(4) 

        except Exception as e:
            print(f"   [ERR] Failed to process {img_path.name}: {e}")
            if "429" in str(e):
                print("[WARN] Rate limit reached. Sleeping longer...")
                time.sleep(30)

    print(f"\n[DONE] AI Labeling complete. Generated {count} labels.")

if __name__ == "__main__":
    generate_labels()
