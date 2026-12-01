from firebase_config import get_db
if __name__ == "__main__":
    try:
        db=get_db()
        for name in ("fishponds","fish_batches","harvests"):
            print(name, len(list(db.collection(name).stream())), "records")
        print("Firestore connected successfully.")
    except Exception as exc:
        print("Connection failed:", type(exc).__name__)
        raise SystemExit(1)
