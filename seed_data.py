import argparse
from firebase_config import get_db
from app import derive, load_all
from firebase_admin import firestore
p=argparse.ArgumentParser()
p.add_argument("--confirm",action="store_true")
args=p.parse_args()
if not args.confirm: p.error("Use --confirm on a test database.")
db=get_db()
@firestore.transactional
def seed(tx):
    lock=db.collection("_meta").document("write_lock")
    lock.get(transaction=tx)
    state=load_all(db,tx)
    if any(state.values()): raise RuntimeError("Seed only an empty database.")
    for i,(species,water) in enumerate([("Tilapia","Freshwater"),("Milkfish","Brackish water"),("Catfish","Freshwater")],1):
        pid=f"DEMO-P{i}";bid=f"DEMO-B{i}"
        state["fishponds"][pid]=dict(pond_name=f"Pond A0{i}",location="Demo farm",pond_size=1000,water_type=water,capacity=4000,status="Active")
        state["fish_batches"][bid]=dict(pond_ref=pid,species=species,stocking_date="2026-07-01",initial_quantity=2500,mortality_count=50,status="Growing")
        state["harvests"][f"DEMO-H{i}"]=dict(batch_ref=bid,harvest_date=f"2026-0{6+i+1}-15" if i<3 else "2026-10-15",fish_quantity=200,weight_kg=150+i*50,price_per_kg=120,status="Completed")
    derive(state)
    for r,rows in state.items():
        for k,v in rows.items(): tx.set(db.collection(r).document(k),v)
    tx.set(lock,{"updated_at":firestore.SERVER_TIMESTAMP})
seed(db.transaction())
print("Nine fictional records created.")
