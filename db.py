"""
db.py - PostgreSQL compatibility layer for the Programming Quiz project.

This module exposes `get_db()` which returns a lightweight "database" object whose
collection attributes (users, quizzes, resources, attempts, feedback, config)
implement a small subset of the PyMongo collection API used by the original code:

- find(filter) -> list(dict)
- find_one(filter) -> dict or None
- insert_one(doc) -> {'inserted_id': id}
- insert_many(list_of_docs)
- update_one(filter, {"$set": {...}}, upsert=False)
- delete_many(filter)

Under the hood the module uses psycopg2 to talk to PostgreSQL and stores each
document as JSONB in a table with a serial primary key `_id`.

Important: install psycopg2-binary (add to requirements.txt) and set the
DATABASE_URL environment variable if not using defaults.

Example DATABASE_URL:
  postgresql://username:password@localhost:5432/progquiz
"""
import os
import json
import psycopg2
import psycopg2.extras
from urllib.parse import urlparse
from datetime import datetime

DEFAULT_DB_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/progquiz")

TABLES = {
    "users": """
        CREATE TABLE IF NOT EXISTS users (
            _id SERIAL PRIMARY KEY,
            data JSONB,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        );
    """,
    "quizzes": """
        CREATE TABLE IF NOT EXISTS quizzes (
            _id SERIAL PRIMARY KEY,
            data JSONB,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        );
    """,
    "resources": """
        CREATE TABLE IF NOT EXISTS resources (
            _id SERIAL PRIMARY KEY,
            data JSONB,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        );
    """,
    "attempts": """
        CREATE TABLE IF NOT EXISTS attempts (
            _id SERIAL PRIMARY KEY,
            data JSONB,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        );
    """,
    "feedback": """
        CREATE TABLE IF NOT EXISTS feedback (
            _id SERIAL PRIMARY KEY,
            data JSONB,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        );
    """,
    "config": """
        CREATE TABLE IF NOT EXISTS config (
            _id SERIAL PRIMARY KEY,
            data JSONB,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        );
    """
}

def _connect(db_url=DEFAULT_DB_URL):
    # Parse DATABASE_URL and connect via psycopg2
    try:
        return psycopg2.connect(db_url, cursor_factory=psycopg2.extras.RealDictCursor)
    except Exception as e:
        raise RuntimeError(f"Could not connect to PostgreSQL at {db_url}: {e}")

def _ensure_tables(conn):
    cur = conn.cursor()
    for name, ddl in TABLES.items():
        cur.execute(ddl)
    conn.commit()
    cur.close()

# Minimal collection wrapper
class Collection:
    def __init__(self, conn, name):
        self.conn = conn
        self.name = name

    def _row_to_doc(self, row):
        # row is a dict with keys _id, data, created_at (depending on select)
        if not row:
            return None
        data = dict(row.get("data") or {})
        data["_id"] = row.get("_id")
        # preserve created_at if present
        if "created_at" in row and row.get("created_at") is not None:
            data["created_at"] = row.get("created_at")
        return data

    def find_one(self, filt=None):
        filt = filt or {}
        cur = self.conn.cursor()
        if not filt:
            cur.execute(f"SELECT _id, data, created_at FROM {self.name} ORDER BY _id LIMIT 1;")
            row = cur.fetchone()
            return self._row_to_doc(row)
        # support simple equality filters on top-level fields stored in JSON
        where_clauses = []
        params = []
        for k,v in filt.items():
            if k == "_id":
                where_clauses.append("_id = %s")
                params.append(int(v))
            else:
                where_clauses.append(f"data->>%s = %s")
                params.extend([k, str(v)])
        where = " AND ".join(where_clauses) if where_clauses else "TRUE"
        sql = f"SELECT _id, data, created_at FROM {self.name} WHERE {where} LIMIT 1;"
        cur.execute(sql, params)
        row = cur.fetchone()
        return self._row_to_doc(row)

    def find(self, filt=None):
        filt = filt or {}
        cur = self.conn.cursor()
        if not filt:
            cur.execute(f"SELECT _id, data, created_at FROM {self.name} ORDER BY _id;")
            rows = cur.fetchall()
            return [self._row_to_doc(r) for r in rows]
        where_clauses = []
        params = []
        for k,v in filt.items():
            if k == "_id":
                where_clauses.append("_id = %s")
                params.append(int(v))
            else:
                where_clauses.append(f"data->>%s = %s")
                params.extend([k, str(v)])
        where = " AND ".join(where_clauses)
        sql = f"SELECT _id, data, created_at FROM {self.name} WHERE {where} ORDER BY _id;"
        cur.execute(sql, params)
        rows = cur.fetchall()
        return [self._row_to_doc(r) for r in rows]

    def insert_one(self, doc):
        cur = self.conn.cursor()
        # ensure doc is JSON-serializable
        if isinstance(doc, dict):
            doc = dict(doc)
        else:
            raise ValueError("inserted document must be a dict")
        doc_copy = dict(doc)
        # remove _id if present
        doc_copy.pop("_id", None)
        cur.execute(f"INSERT INTO {self.name} (data) VALUES (%s) RETURNING _id;", (psycopg2.extras.Json(doc_copy),))
        new_id = cur.fetchone()['_id']
        self.conn.commit()
        return {"inserted_id": new_id}

    def insert_many(self, docs):
        cur = self.conn.cursor()
        ids = []
        for doc in docs:
            d = dict(doc)
            d.pop("_id", None)
            cur.execute(f"INSERT INTO {self.name} (data) VALUES (%s) RETURNING _id;", (psycopg2.extras.Json(d),))
            ids.append(cur.fetchone()["_id"])
        self.conn.commit()
        return {"inserted_ids": ids}

    def update_one(self, filt, update, upsert=False):
        # supports only {"$set": {...}} updates
        cur = self.conn.cursor()
        set_obj = update.get("$set", {})
        if not set_obj:
            return
        # find matching row
        q = self.find_one(filt)
        if q:
            _id = q["_id"]
            # merge existing data with set_obj
            new_data = dict(q)
            # remove _id and created_at from data before storing
            new_data.pop("_id", None)
            new_data.pop("created_at", None)
            new_data.update(set_obj)
            cur.execute(f"UPDATE {self.name} SET data = %s WHERE _id = %s;", (psycopg2.extras.Json(new_data), int(_id)))
            self.conn.commit()
        elif upsert:
            # insert new document containing set_obj
            doc = dict(set_obj)
            self.insert_one(doc)

    def delete_many(self, filt=None):
        filt = filt or {}
        cur = self.conn.cursor()
        if not filt:
            cur.execute(f"DELETE FROM {self.name};")
            self.conn.commit()
            return
        where_clauses = []
        params = []
        for k,v in filt.items():
            if k == "_id":
                where_clauses.append("_id = %s")
                params.append(int(v))
            else:
                where_clauses.append(f"data->>%s = %s")
                params.extend([k, str(v)])
        where = " AND ".join(where_clauses)
        cur.execute(f"DELETE FROM {self.name} WHERE {where};", params)
        self.conn.commit()

class Database:
    def __init__(self, conn):
        self._conn = conn
        # create collection-like attributes
        for name in TABLES.keys():
            setattr(self, name, Collection(conn, name))
        # expose raw connection if needed
        self.conn = conn

def get_db(db_url=None):
    """
    Connect and return a Database object. Ensures tables exist.
    """
    db_url = db_url or os.environ.get("DATABASE_URL", DEFAULT_DB_URL)
    conn = _connect(db_url)
    _ensure_tables(conn)
    return Database(conn)
