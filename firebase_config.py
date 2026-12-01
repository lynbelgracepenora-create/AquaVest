import os, json, threading
from pathlib import Path
from dotenv import load_dotenv
import firebase_admin
from firebase_admin import credentials, firestore
BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env")
_lock = threading.Lock()
_db = None
def get_db():
    global _db
    with _lock:
        if _db is None:
            try:
                app = firebase_admin.get_app()
            except ValueError:
                raw = os.getenv("FIREBASE_SERVICE_ACCOUNT")
                path = Path(os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "ServiceAccountKey.json"))
                if not path.is_absolute():
                    path = BASE / path
                cred = credentials.Certificate(json.loads(raw) if raw else str(path))
                app = firebase_admin.initialize_app(cred)
            _db = firestore.client(app)
        return _db
