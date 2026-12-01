import os, math, hmac
from datetime import date, datetime, timezone
from flask import Flask, request, jsonify, render_template, Response
from werkzeug.exceptions import HTTPException
from firebase_config import get_db
from firebase_admin import firestore

app = Flask(__name__)
SCHEMA = {
 "fishponds": {"pond_name":"text","location":"text","pond_size":"positive","water_type":["Freshwater","Brackish water","Saltwater"],"capacity":"count_positive","status":["Active","Maintenance","Inactive"]},
 "fish_batches":{"pond_ref":"ref","species":"text","stocking_date":"date","initial_quantity":"count_positive","mortality_count":"count","status":["Growing","Ready","Closed"]},
 "harvests":{"batch_ref":"ref","harvest_date":"date","fish_quantity":"count_positive","weight_kg":"positive","price_per_kg":"nonnegative","status":["Scheduled","Completed","Cancelled"]}
}
class Invalid(Exception): pass
class Missing(Exception): pass
@app.before_request
def protect():
    password=os.getenv("APP_PASSWORD")
    if os.getenv("VERCEL") and not password:
        return jsonify(error="Set APP_PASSWORD before deploying."),503
    if password:
        auth=request.authorization
        if not auth or not hmac.compare_digest(auth.username or "", "admin") or not hmac.compare_digest(auth.password or "",password):
            return Response("Authentication required",401,{"WWW-Authenticate":'Basic realm="AquaHarvest"'})
@app.errorhandler(Exception)
def error(e):
    if isinstance(e,Invalid): return jsonify(error=str(e)),400
    if isinstance(e,Missing): return jsonify(error=str(e)),404
    if isinstance(e,HTTPException): return jsonify(error=e.description),e.code
    app.logger.exception("Database operation failed")
    return jsonify(error="Database operation failed. Check credentials and server logs."),500
def validate(resource, data):
    if not isinstance(data,dict): raise Invalid("JSON object required.")
    out={}
    for key,kind in SCHEMA[resource].items():
        v=data.get(key)
        if isinstance(kind,list):
            if v not in kind: raise Invalid("Invalid "+key)
        elif kind in ("text","ref","date"):
            if not isinstance(v,str) or not v.strip() or len(v)>200: raise Invalid("Required: "+key)
            v=v.strip()
            if kind=="ref" and "/" in v: raise Invalid("Invalid reference")
            if kind=="date":
                try: v=date.fromisoformat(v).isoformat()
                except ValueError: raise Invalid("Invalid date: "+key)
        else:
            if isinstance(v,bool): raise Invalid("Invalid number: "+key)
            try: v=float(v)
            except (ValueError,TypeError): raise Invalid("Invalid number: "+key)
            if not math.isfinite(v) or v<0 or (kind in ("positive","count_positive") and v<=0): raise Invalid("Invalid number: "+key)
            if kind.startswith("count"):
                if not v.is_integer(): raise Invalid("Whole number required: "+key)
                v=int(v)
        out[key]=v
    return out
def load_all(db,tx=None):
    return {r:{d.id:d.to_dict() for d in db.collection(r).stream(transaction=tx)} for r in SCHEMA}
def derive(state):
    ponds,batches,harvests=(state[r] for r in SCHEMA)
    for b in batches.values():
        if b["pond_ref"] not in ponds: raise Invalid("Referenced fishpond does not exist or is still in use.")
        b["current_population"]=b["initial_quantity"]-b["mortality_count"]
    for h in harvests.values():
        b=batches.get(h["batch_ref"])
        if b is None: raise Invalid("Referenced batch does not exist or is still in use.")
        if h["harvest_date"]<b["stocking_date"]: raise Invalid("Harvest cannot precede stocking.")
        h["total_revenue"]=round(h["weight_kg"]*h["price_per_kg"],2)
        if h["status"]=="Completed": b["current_population"]-=h["fish_quantity"]
    for b in batches.values():
        if b["current_population"]<0: raise Invalid("Mortality and harvest exceed stocked fish.")
        if b["status"]=="Closed" and b["current_population"]!=0: raise Invalid("Closed batches must have zero remaining fish.")
    for pid,p in ponds.items():
        p["current_population"]=sum(b["current_population"] for b in batches.values() if b["pond_ref"]==pid)
        if p["current_population"]>p["capacity"]: raise Invalid("Pond stocking capacity exceeded.")
        if p["status"]!="Active" and p["current_population"]>0: raise Invalid("Occupied ponds must remain active.")
    return state
@app.get("/")
def home(): return render_template("index.html")
@app.get("/api/health")
def health():
    list(get_db().collection("fishponds").limit(1).stream())
    return jsonify(status="ok",database="Firestore")
@app.get("/api/<resource>")
def listing(resource):
    if resource not in SCHEMA: raise Missing("Unknown collection")
    rows=[dict(d.to_dict(),id=d.id) for d in get_db().collection(resource).stream()]
    q=request.args.get("q","").casefold()
    status=request.args.get("status","")
    return jsonify([r for r in rows if (not q or q in str(r).casefold()) and (not status or r.get("status")==status)])
@app.get("/api/<resource>/<rid>")
def single(resource,rid):
    if resource not in SCHEMA: raise Missing("Unknown collection")
    d=get_db().collection(resource).document(rid).get()
    if not d.exists: raise Missing("Record not found")
    return jsonify(dict(d.to_dict(),id=d.id))
@app.route("/api/<resource>",methods=["POST"])
@app.route("/api/<resource>/<rid>",methods=["PUT","DELETE"])
def mutate(resource,rid=None):
    if resource not in SCHEMA: raise Missing("Unknown collection")
    db=get_db()
    method=request.method
    data=validate(resource,request.get_json()) if method!="DELETE" else None
    ref=db.collection(resource).document(rid) if rid else db.collection(resource).document()
    @firestore.transactional
    def apply(tx):
        # Shared lock serializes all application writes, including capacity checks.
        lock=db.collection("_meta").document("write_lock")
        lock.get(transaction=tx)
        state=load_all(db,tx)
        before={r:{k:dict(v) for k,v in rows.items()} for r,rows in state.items()}
        if method!="POST" and ref.id not in state[resource]: raise Missing("Record not found")
        if method=="DELETE": del state[resource][ref.id]
        else:
            old=state[resource].get(ref.id,{})
            state[resource][ref.id]={**old,**data,"created_at":old.get("created_at",datetime.now(timezone.utc).isoformat())}
        derive(state)
        for r,rows in state.items():
            for k,v in rows.items():
                if before[r].get(k)!=v: tx.set(db.collection(r).document(k),v)
        if method=="DELETE": tx.delete(ref)
        tx.set(lock,{"updated_at":firestore.SERVER_TIMESTAMP})
        return {"message":"Record deleted"} if method=="DELETE" else dict(state[resource][ref.id],id=ref.id)
    return jsonify(apply(db.transaction())),201 if method=="POST" else 200
if __name__=="__main__":
    app.run(host="127.0.0.1",port=int(os.getenv("PORT","5000")))
