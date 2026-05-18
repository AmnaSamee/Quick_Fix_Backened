import os
import uuid
import shutil
from pathlib import Path

from ultralytics import YOLO
from PIL import Image

# Paths 
BASE_DIR          = Path(__file__).parent
TRAINED_MODEL_PT  = BASE_DIR / "Socket_Detection" / "runs" / "detect" / "train" / "weights" / "best.pt"
FALLBACK_MODEL_PT = BASE_DIR / "Socket_Detection" / "yolov8n.pt"
UPLOAD_FOLDER     = BASE_DIR / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)

# Socket class names (must match data.yaml) 
SOCKET_CLASSES = {
    0: "2-pin",
    1: "3-pin",
    2: "USB",
    3: "Type-C",
    4: "Round",
    5: "Industrial",
}

# Locations per socket type 
AVAILABLE_LOCATIONS = {
    "2-pin": [
        "Local Hardware Stores",
        "Online Retailers (Daraz, Amazon)",
        "Electrical Supply Shops"
    ],
    "3-pin": [
        "Supermarkets / Hypermarkets",
        "Home Depot / Specialty Electrical Stores",
        "Online Tech Retailers"
    ],
    "USB": [
        "Electronics Stores",
        "Online Marketplaces",
        "Mobile Accessory Shops"
    ],
    "Type-C": [
        "Tech & Gadget Stores",
        "Authorized Apple/Samsung Stores",
        "Online Stores (Daraz, AliExpress)"
    ],
    "Round": [
        "Travel Accessory Shops",
        "Electrical Hardware Stores",
        "Airport Kiosks"
    ],
    "Industrial": [
        "Industrial Supply Centers",
        "Wholesale Electrical Distributors",
        "Online Wholesale B2B Markets"
    ],
}


# Lazy model loader 
_model = None

def _get_model() -> YOLO:
    """Load model once and cache it. Prefer trained weights, fall back to base."""
    global _model
    if _model is None:
        if TRAINED_MODEL_PT.exists():
            _model = YOLO(str(TRAINED_MODEL_PT))
            print(f"[OK] Loaded trained socket model: {TRAINED_MODEL_PT}")
        elif FALLBACK_MODEL_PT.exists():
            _model = YOLO(str(FALLBACK_MODEL_PT))
            print("[WARN] Trained model not found - using base YOLOv8n for demo")
        else:
            raise FileNotFoundError(
                "No YOLO model found!\n"
                f"  Trained model expected at: {TRAINED_MODEL_PT}\n"
                f"  Fallback model expected at: {FALLBACK_MODEL_PT}\n"
                "  Run:  python Socket_Detection/train.py"
            )
    return _model


#  Detection logic 
def detect_socket(image_file) -> dict:
    """
    Accepts a FastAPI UploadFile, runs YOLOv8 detection, returns:
      {
        "detected_item": str,       # Socket type label
        "confidence":    float,     # 0–100
        "all_detections": [...],    # Every detected box in the image
        "available_at":   [...],    # Store locations where available
        "model_used": str           # "trained" | "base_yolov8n"
      }
    """
    model = _get_model()

    # Save uploaded image to disk temporarily
    filename = f"{uuid.uuid4()}.jpg"
    filepath = UPLOAD_FOLDER / filename

    try:
        contents = image_file.file.read()
        with open(filepath, "wb") as f:
            f.write(contents)

        # Run inference with a lower threshold (0.1 instead of 0.25) to be more lenient
        print(f"[AI] Running inference on: {filepath}")
        results = model(str(filepath), verbose=False, conf=0.1)
        print(f"[AI] Inference complete - boxes found: {len(results[0].boxes)}")

    except Exception as e:
        if filepath.exists():
            os.remove(filepath)
        raise RuntimeError(f"Inference failed: {e}")

    # Clean up temp file
    if filepath.exists():
        os.remove(filepath)

    boxes = results[0].boxes

    #  No detection 
    if len(boxes) == 0:
        return {
            "detected_item":  "Socket is not available",
            "confidence":      0.0,
            "all_detections": [],
            "available_at":    ["QuickFix Marketplace (General Search)"],
            "model_used":      "trained" if TRAINED_MODEL_PT.exists() else "base_yolov8n",
            "message":         "Socket is not available in the image. Please upload a clear photo of a socket.",
        }

    #  Collect all detections 
    all_detections = []
    for i in range(len(boxes)):
        cls_id     = int(boxes.cls[i])
        confidence = float(boxes.conf[i])
        label      = SOCKET_CLASSES.get(cls_id, model.names.get(cls_id, f"class_{cls_id}"))
        all_detections.append({
            "label":      label,
            "confidence": round(confidence * 100, 2),
            "class_id":   cls_id,
        })

    # Sort by confidence descending — best detection first
    all_detections.sort(key=lambda d: d["confidence"], reverse=True)
    best = all_detections[0]

    #  Where to buy 
    available_at = [f"QuickFix Marketplace - {best['label']} Category", "Local In-App Sellers"]

    return {
        "detected_item":   best["label"],
        "confidence":      best["confidence"],
        "all_detections":  all_detections,
        "available_at":    available_at,
        "model_used":      "trained" if TRAINED_MODEL_PT.exists() else "base_yolov8n",
    }