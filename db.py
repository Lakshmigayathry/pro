"""
db.py — PostgreSQL compatibility layer for the Programming Quiz Platform.

Provides a MongoDB-like API so that existing code written for PyMongo
can work with PostgreSQL.

Collections supported:
users, quizzes, attempts, feedback, resources, config
"""

import psycopg2
import json
from psycopg2.extras import RealDictCursor
from datetime import datetime


# -----------------------
# Connection Setup
# -----------------------
def get_connection():
    return psycopg2.connect(
        dbname="progquiz",
        user="postgres",
        password="lachu",     # ⚠️ change to your actual PostgreSQL password
        host="localhost",
        port="5432"
    )


# -----------------------
# Helper for JSON serialization
# -----------------------
def json_safe(obj):
    """Converts unsupported Python types (like datetime) to serializable form."""
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")


# -----------------------
# Collection Wrapper
# -----------------------
class Collection:
    def __init__(self, conn, table):
        self.conn = conn
        self.table = table
        self.ensure_table()

    def ensure_table(self):
        cur = self.conn.cursor()
        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS {self.table} (
                _id TEXT PRIMARY KEY,
                data JSONB
            );
        """)
        self.conn.commit()
        cur.close()

    def _row_to_doc(self, row):
        doc = row["data"]
        doc["_id"] = row["_id"]
        return doc

    # -----------------------
    # Mongo-like Methods
    # -----------------------
    def find(self, filter=None):
        cur = self.conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(f"SELECT * FROM {self.table};")
        docs = [self._row_to_doc(row) for row in cur.fetchall()]
        cur.close()

        # Apply filter in Python
        if filter:
            result = []
            for d in docs:
                match = True
                for k, v in filter.items():
                    dv = d.get(k)
                    # handle type mismatch (int vs str)
                    if isinstance(dv, int) and isinstance(v, str) and v.isdigit():
                        v = int(v)
                    elif isinstance(dv, str) and isinstance(v, int):
                        try:
                            if dv.isdigit():
                                dv = int(dv)
                        except Exception:
                            pass
                    if dv != v:
                        match = False
                        break
                if match:
                    result.append(d)
            return result
        return docs

    def find_one(self, filter):
        docs = self.find(filter)
        return docs[0] if docs else None

    def insert_one(self, doc):
        cur = self.conn.cursor()
        cur.execute(f"SELECT COALESCE(MAX(CAST(_id AS INTEGER)), 0) + 1 FROM {self.table};")
        _id = str(cur.fetchone()[0])
        doc["_id"] = _id
        cur.execute(
            f"INSERT INTO {self.table} (_id, data) VALUES (%s, %s::jsonb);",
            (_id, json.dumps(doc, default=json_safe))
        )
        self.conn.commit()
        cur.close()
        return {"inserted_id": _id}

    def insert_many(self, docs):
        for d in docs:
            self.insert_one(d)

    def update_one(self, filter, update, upsert=False):
        doc = self.find_one(filter)
        if doc:
            if "$set" in update:
                doc.update(update["$set"])
            cur = self.conn.cursor()
            cur.execute(
                f"UPDATE {self.table} SET data=%s::jsonb WHERE _id=%s;",
                (json.dumps(doc, default=json_safe), doc["_id"])
            )
            self.conn.commit()
            cur.close()
        elif upsert:
            new_doc = update.get("$set", {})
            new_doc.update(filter)
            self.insert_one(new_doc)

    def delete_many(self, filter):
        docs = self.find({})
        cur = self.conn.cursor()
        for d in docs:
            match = True
            for k, v in filter.items():
                dv = d.get(k)
                # Handle string-int mismatch
                if isinstance(dv, int) and isinstance(v, str) and v.isdigit():
                    v = int(v)
                elif isinstance(dv, str) and isinstance(v, int):
                    try:
                        if dv.isdigit():
                            dv = int(dv)
                    except Exception:
                        pass
                if dv != v:
                    match = False
                    break
            if match:
                cur.execute(f"DELETE FROM {self.table} WHERE _id=%s ;", (d["_id"],))
        self.conn.commit()
        cur.close()

    # -----------------------
    # Simple Aggregate Emulation
    # -----------------------
    def aggregate(self, pipeline):
        """
        Supports simple Mongo-like aggregations:
        [{'$group': {'_id': '$quiz_id', 'avgScore': {'$avg': '$score'}}}]
        """
        results = self.find({})
        if not pipeline:
            return results

        stage = pipeline[0]
        if "$group" not in stage:
            return results

        group = stage["$group"]
        group_key = group["_id"].lstrip("$")
        accumulators = {k: v for k, v in group.items() if k != "_id"}

        grouped = {}
        for doc in results:
            key_val = doc.get(group_key)
            if key_val not in grouped:
                grouped[key_val] = {"_id": key_val}
                for k, expr in accumulators.items():
                    if "$avg" in expr:
                        grouped[key_val][k] = {"sum": 0, "count": 0}
                    elif "$sum" in expr:
                        grouped[key_val][k] = 0

            for k, expr in accumulators.items():
                field = expr.get("$avg") or expr.get("$sum")
                value = doc.get(field.lstrip("$"), 0)
                if "$avg" in expr:
                    grouped[key_val][k]["sum"] += value
                    grouped[key_val][k]["count"] += 1
                elif "$sum" in expr:
                    grouped[key_val][k] += value

        # finalize
        for key, g in grouped.items():
            for k, v in list(g.items()):
                if isinstance(v, dict) and "sum" in v:
                    count = v["count"] or 1
                    g[k] = v["sum"] / count
        return list(grouped.values())


# -----------------------
# Database Wrapper
# -----------------------
class DB:
    def __init__(self):
        self.conn = get_connection()
        self.users = Collection(self.conn, "users")
        self.quizzes = Collection(self.conn, "quizzes")
        self.attempts = Collection(self.conn, "attempts")
        self.feedback = Collection(self.conn, "feedback")
        self.resources = Collection(self.conn, "resources")
        self.config = Collection(self.conn, "config")


def get_db():
    return DB()
