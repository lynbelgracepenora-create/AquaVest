
import os
import math

from datetime import date, datetime, timezone
from flask import Flask, request, jsonify, render_template
from werkzeug.exceptions import HTTPException
from firebase_config import get_db
from firebase_admin import firestore

app = Flask(__name__)


# =====================================================
# DATABASE SCHEMA
# =====================================================

SCHEMA = {
    "fishponds": {
        "pond_name": "text",
        "location": "text",
        "pond_size": "positive",
        "water_type": [
            "Freshwater",
            "Brackish water",
            "Saltwater"
        ],
        "capacity": "count_positive",
        "status": [
            "Active",
            "Maintenance",
            "Inactive"
        ]
    },

    "fish_batches": {
        "pond_ref": "ref",
        "species": "text",
        "stocking_date": "date",
        "initial_quantity": "count_positive",
        "mortality_count": "count",
        "status": [
            "Growing",
            "Ready",
            "Closed"
        ]
    },

    "harvests": {
        "batch_ref": "ref",
        "harvest_date": "date",
        "fish_quantity": "count_positive",
        "weight_kg": "positive",
        "price_per_kg": "nonnegative",
        "status": [
            "Scheduled",
            "Completed",
            "Cancelled"
        ]
    }
}


# =====================================================
# CUSTOM EXCEPTIONS
# =====================================================

class Invalid(Exception):
    pass


class Missing(Exception):
    pass


# =====================================================
# ERROR HANDLING
# =====================================================

@app.errorhandler(Exception)
def error(e):

    if isinstance(e, Invalid):
        return jsonify(error=str(e)), 400

    if isinstance(e, Missing):
        return jsonify(error=str(e)), 404

    if isinstance(e, HTTPException):
        return jsonify(error=e.description), e.code

    app.logger.exception("Database operation failed")

    return jsonify(
        error="Database operation failed. Check credentials and server logs."
    ), 500


# =====================================================
# INPUT VALIDATION
# =====================================================

def validate(resource, data):

    if not isinstance(data, dict):
        raise Invalid("JSON object required.")

    out = {}

    for key, kind in SCHEMA[resource].items():

        v = data.get(key)

        if isinstance(kind, list):

            if v not in kind:
                raise Invalid("Invalid " + key)

        elif kind in ("text", "ref", "date"):

            if (
                not isinstance(v, str)
                or not v.strip()
                or len(v) > 200
            ):
                raise Invalid("Required: " + key)

            v = v.strip()

            if kind == "ref" and "/" in v:
                raise Invalid("Invalid reference")

            if kind == "date":

                try:
                    v = date.fromisoformat(v).isoformat()

                except ValueError:
                    raise Invalid("Invalid date: " + key)

        else:

            if isinstance(v, bool):
                raise Invalid("Invalid number: " + key)

            try:
                v = float(v)

            except (ValueError, TypeError):
                raise Invalid("Invalid number: " + key)

            if (
                not math.isfinite(v)
                or v < 0
                or (
                    kind in ("positive", "count_positive")
                    and v <= 0
                )
            ):
                raise Invalid("Invalid number: " + key)

            if kind.startswith("count"):

                if not v.is_integer():
                    raise Invalid(
                        "Whole number required: " + key
                    )

                v = int(v)

        out[key] = v

    return out


# =====================================================
# LOAD FIRESTORE COLLECTIONS
# =====================================================

def load_all(db, tx=None):

    return {
        resource: {
            doc.id: doc.to_dict()
            for doc in db.collection(resource).stream(
                transaction=tx
            )
        }
        for resource in SCHEMA
    }


# =====================================================
# AUTOMATIC CALCULATIONS
# =====================================================

def derive(state):

    ponds, batches, harvests = (
        state[resource] for resource in SCHEMA
    )

    # Calculate initial remaining fish population

    for batch in batches.values():

        if batch["pond_ref"] not in ponds:
            raise Invalid(
                "Referenced fishpond does not exist or is still in use."
            )

        batch["current_population"] = (
            batch["initial_quantity"]
            - batch["mortality_count"]
        )

    # Calculate harvest revenue and deduct harvested fish

    for harvest in harvests.values():

        batch = batches.get(harvest["batch_ref"])

        if batch is None:
            raise Invalid(
                "Referenced batch does not exist or is still in use."
            )

        if harvest["harvest_date"] < batch["stocking_date"]:
            raise Invalid(
                "Harvest cannot precede stocking."
            )

        harvest["total_revenue"] = round(
            harvest["weight_kg"]
            * harvest["price_per_kg"],
            2
        )

        if harvest["status"] == "Completed":

            batch["current_population"] -= (
                harvest["fish_quantity"]
            )

    # Validate remaining population

    for batch in batches.values():

        if batch["current_population"] < 0:
            raise Invalid(
                "Mortality and harvest exceed stocked fish."
            )

        if (
            batch["status"] == "Closed"
            and batch["current_population"] != 0
        ):
            raise Invalid(
                "Closed batches must have zero remaining fish."
            )

    # Calculate pond population and validate capacity

    for pond_id, pond in ponds.items():

        pond["current_population"] = sum(
            batch["current_population"]
            for batch in batches.values()
            if batch["pond_ref"] == pond_id
        )

        if pond["current_population"] > pond["capacity"]:
            raise Invalid(
                "Pond stocking capacity exceeded."
            )

        if (
            pond["status"] != "Active"
            and pond["current_population"] > 0
        ):
            raise Invalid(
                "Occupied ponds must remain active."
            )

    return state


# =====================================================
# HOME PAGE
# =====================================================

@app.get("/")
def home():

    return render_template("index.html")


# =====================================================
# FIRESTORE HEALTH CHECK
# =====================================================

@app.get("/api/health")
def health():

    db = get_db()

    list(
        db.collection("fishponds")
        .limit(1)
        .stream()
    )

    return jsonify(
        status="ok",
        database="Firestore"
    )


# =====================================================
# READ ALL RECORDS
# =====================================================

@app.get("/api/<resource>")
def listing(resource):

    if resource not in SCHEMA:
        raise Missing("Unknown collection")

    db = get_db()

    rows = [
        dict(doc.to_dict(), id=doc.id)
        for doc in db.collection(resource).stream()
    ]

    query = request.args.get("q", "").casefold()

    status = request.args.get("status", "")

    return jsonify([
        row for row in rows

        if (
            not query
            or query in str(row).casefold()
        )

        and (
            not status
            or row.get("status") == status
        )
    ])


# =====================================================
# READ SINGLE RECORD
# =====================================================

@app.get("/api/<resource>/<rid>")
def single(resource, rid):

    if resource not in SCHEMA:
        raise Missing("Unknown collection")

    db = get_db()

    doc = (
        db.collection(resource)
        .document(rid)
        .get()
    )

    if not doc.exists:
        raise Missing("Record not found")

    return jsonify(
        dict(doc.to_dict(), id=doc.id)
    )


# =====================================================
# CREATE, UPDATE AND DELETE RECORDS
# =====================================================

@app.route(
    "/api/<resource>",
    methods=["POST"]
)
@app.route(
    "/api/<resource>/<rid>",
    methods=["PUT", "DELETE"]
)
def mutate(resource, rid=None):

    if resource not in SCHEMA:
        raise Missing("Unknown collection")

    db = get_db()

    method = request.method

    data = (
        validate(resource, request.get_json())
        if method != "DELETE"
        else None
    )

    ref = (
        db.collection(resource).document(rid)
        if rid
        else db.collection(resource).document()
    )

    @firestore.transactional
    def apply(tx):

        # Prevent conflicting database updates

        lock = (
            db.collection("_meta")
            .document("write_lock")
        )

        lock.get(transaction=tx)

        state = load_all(db, tx)

        before = {
            resource_name: {
                key: dict(value)
                for key, value in rows.items()
            }
            for resource_name, rows in state.items()
        }

        # Check if the selected record exists

        if (
            method != "POST"
            and ref.id not in state[resource]
        ):
            raise Missing("Record not found")

        # Delete operation

        if method == "DELETE":

            del state[resource][ref.id]

        # Create and update operations

        else:

            old = state[resource].get(ref.id, {})

            state[resource][ref.id] = {
                **old,
                **data,

                "created_at": old.get(
                    "created_at",
                    datetime.now(
                        timezone.utc
                    ).isoformat()
                )
            }

        # Recalculate population and revenue

        derive(state)

        # Save modified records

        for resource_name, rows in state.items():

            for key, value in rows.items():

                if before[resource_name].get(key) != value:

                    tx.set(
                        db.collection(resource_name)
                        .document(key),
                        value
                    )

        # Delete selected document

        if method == "DELETE":

            tx.delete(ref)

        # Update transaction lock

        tx.set(
            lock,
            {
                "updated_at": firestore.SERVER_TIMESTAMP
            }
        )

        if method == "DELETE":

            return {
                "message": "Record deleted"
            }

        return dict(
            state[resource][ref.id],
            id=ref.id
        )

    result = apply(db.transaction())

    return jsonify(result), (
        201 if method == "POST" else 200
    )


# =====================================================
# RUN APPLICATION
# =====================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=int(os.getenv("PORT", "5000")),
        debug=False
    )
