from fastapi import APIRouter, UploadFile, File, HTTPException
from ai_model import detect_socket

router = APIRouter(prefix="/ai", tags=["AI Detection"])


@router.post(
    "/detect",
    summary="Detect socket type from an image",
    description=(
        "Upload a photo of an electrical socket.\n\n"
        "The AI model (YOLOv8) will:\n"
        "1. Detect the socket type (2-pin, 3-pin, USB, Type-C, Round, Industrial)\n"
        "2. Return confidence score\n"
        "3. Return locations where similar sockets are available"
    ),
)
async def detect(file: UploadFile = File(..., description="Image of the socket (JPG/PNG)")):
    """Run YOLOv8 socket detection on the uploaded image."""

    # Validate file type
    allowed_types = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{file.content_type}'. Upload a JPG or PNG image.",
        )

    # Validate file size (max 10 MB)
    MAX_SIZE = 10 * 1024 * 1024
    file.file.seek(0, 2)          # seek to end
    size = file.file.tell()
    file.file.seek(0)             # reset
    if size > MAX_SIZE:
        raise HTTPException(status_code=413, detail="Image too large. Max size is 10 MB.")

    try:
        result = detect_socket(file)
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

    return result