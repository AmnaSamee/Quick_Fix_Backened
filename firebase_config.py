import os
import firebase_admin
from firebase_admin import credentials
from dotenv import load_dotenv

# Load .env file FIRST so os.getenv() picks up values
load_dotenv()

# Only initialize once (safe for hot-reload)
if not firebase_admin._apps:
    key_path = os.path.join(os.path.dirname(__file__), "firebase-key.json")

    if not os.path.exists(key_path):
        raise FileNotFoundError(
            "firebase-key.json not found!\n"
            "    Download it from Firebase Console -> Project Settings -> Service Accounts\n"
            f"    and place it at: {key_path}"
        )

    cred = credentials.Certificate(key_path)

    firebase_admin.initialize_app(cred, {
        "databaseURL":   os.getenv("FIREBASE_DB_URL",      "https://quickfix-backened-default-rtdb.firebaseio.com/"),
        "storageBucket": os.getenv("FIREBASE_STORAGE_BUCKET", "quickfix-backened.appspot.com"),
    })

    print("[OK] Firebase initialized successfully")
