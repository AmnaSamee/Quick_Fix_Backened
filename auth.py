
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, field_validator
from firebase_admin import auth, db

router = APIRouter(prefix="/auth", tags=["Authentication"])


#  Request schemas 

class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    role: str  # "buyer" | "seller"

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        if v not in ("buyer", "seller"):
            raise ValueError("role must be 'buyer' or 'seller'")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("password must be at least 6 characters")
        return v


class LoginRequest(BaseModel):
    """
    NOTE: Firebase Auth token verification is handled on the client side.
    This endpoint accepts the Firebase ID token and verifies it server-side.
    """
    id_token: str


#  Endpoints 

@router.post("/signup", summary="Register a new user (buyer or seller)")
def signup(data: SignupRequest):
    """
    Creates a Firebase Auth user and stores role in Realtime Database.
    Returns uid and confirmed role.
    """
    try:
        user = auth.create_user(email=data.email, password=data.password)
    except auth.EmailAlreadyExistsError:
        raise HTTPException(status_code=400, detail="Email already registered")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Firebase error: {str(e)}")

    # Store extra profile in Realtime DB
    db.reference("users").child(user.uid).set({
        "email": data.email,
        "role":  data.role,
    })

    return {
        "message": "User registered successfully",
        "uid":     user.uid,
        "role":    data.role,
    }


@router.post("/login", summary="Verify Firebase ID token (server-side)")
def login(data: LoginRequest):
    """
    Verifies the Firebase ID token sent from the client after sign-in.
    Returns decoded user info (uid, email, role).
    
    On the client:
        1. Sign in with Firebase SDK (email/password)
        2. Get ID token: user.getIdToken()
        3. Send token here for server-side verification
    """
    try:
        decoded = auth.verify_id_token(data.id_token)
    except auth.InvalidIdTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Token verification failed: {str(e)}")

    uid = decoded["uid"]

    # Fetch role from DB
    profile = db.reference("users").child(uid).get()
    role = profile.get("role", "buyer") if profile else "buyer"

    return {
        "message": "Login verified",
        "uid":     uid,
        "email":   decoded.get("email"),
        "role":    role,
    }


@router.get("/user/{uid}", summary="Get user profile")
def get_user(uid: str):
    """Fetch user profile from Firebase Realtime Database."""
    profile = db.reference("users").child(uid).get()
    if not profile:
        raise HTTPException(status_code=404, detail="User not found")
    return {"uid": uid, **profile}
