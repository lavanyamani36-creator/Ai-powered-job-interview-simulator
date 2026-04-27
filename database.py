"""
database.py — MongoDB connection singleton
"""

from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure
import os

_client = None
_db     = None


def get_db():
    """Return (and lazily initialise) the MongoDB database object."""
    global _client, _db

    if _db is not None:
        return _db

    uri  = os.environ.get("MONGO_URI", "mongodb+srv://interview_user:Interview2024@cluster0.qitnqkz.mongodb.net/?appName=Cluster0")
    name = os.environ.get("MONGO_DB",  "interview_ai")

    try:
        _client = MongoClient(uri, serverSelectionTimeoutMS=3000)
        # Verify connection
        _client.admin.command("ping")
        _db = _client[name]
        _ensure_indexes(_db)
        print(f"✅  MongoDB connected → {uri}  db={name}")
    except Exception as exc:
        print(f"⚠️   MongoDB unavailable ({exc}). Running in demo/memory mode.")
        _db = _MockDB()         # fallback — see below
 
    return _db


# ── Index bootstrap ───────────────────────────────────────────
def _ensure_indexes(db):
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.interview_sessions.create_index([("user_id", ASCENDING)])
    db.interview_sessions.create_index([("created_at", DESCENDING)])
    db.reports.create_index([("user_id", ASCENDING)])
    db.reports.create_index([("session_id", ASCENDING)])


# ── In-memory fallback (no MongoDB needed for demo) ──────────
class _MockCollection:
    """Minimal in-memory MongoDB collection shim."""

    def __init__(self, name):
        self._name = name
        self._docs: list = []

    # helpers
    def _match(self, filt: dict, doc: dict) -> bool:
        for k, v in filt.items():
            if doc.get(k) != v:
                return False
        return True

    def find_one(self, filt=None, projection=None):
        filt = filt or {}
        for d in self._docs:
            if self._match(filt, d):
                return dict(d)
        return None

    def find(self, filt=None, projection=None):
        filt = filt or {}
        return _MockCursor([dict(d) for d in self._docs if self._match(filt, d)])

    def insert_one(self, doc):
        self._docs.append(dict(doc))
        return type("R", (), {"inserted_id": doc.get("_id")})()

    def update_one(self, filt, update, upsert=False):
        for i, d in enumerate(self._docs):
            if self._match(filt, d):
                if "$set" in update:
                    self._docs[i].update(update["$set"])
                if "$push" in update:
                    for k, v in update["$push"].items():
                        self._docs[i].setdefault(k, []).append(v)
                if "$inc" in update:
                    for k, v in update["$inc"].items():
                        self._docs[i][k] = self._docs[i].get(k, 0) + v
                return
        if upsert:
            new = dict(filt)
            if "$set" in update:
                new.update(update["$set"])
            self._docs.append(new)

    def delete_one(self, filt):
        for i, d in enumerate(self._docs):
            if self._match(filt, d):
                self._docs.pop(i)
                return

    def create_index(self, *args, **kwargs):
        pass   # no-op


class _MockCursor:
    def __init__(self, docs):
        self._docs = docs
        self._skip_n = 0
        self._limit_n = None
        self._sort_key = None
        self._sort_dir = 1

    def sort(self, key, direction=1):
        if isinstance(key, list):
            key, direction = key[0]
        self._sort_key = key
        self._sort_dir = direction
        return self

    def skip(self, n):
        self._skip_n = n
        return self

    def limit(self, n):
        self._limit_n = n
        return self

    def __iter__(self):
        docs = list(self._docs)
        if self._sort_key:
            docs.sort(key=lambda d: d.get(self._sort_key, 0),
                      reverse=(self._sort_dir == -1))
        docs = docs[self._skip_n:]
        if self._limit_n:
            docs = docs[:self._limit_n]
        return iter(docs)

    def __len__(self):
        return len(list(self.__iter__()))


class _MockDB:
    """Attribute-access creates collections on demand."""
    _collections: dict = {}

    def __getattr__(self, name):
        if name not in self._collections:
            self._collections[name] = _MockCollection(name)
        return self._collections[name]

    def __getitem__(self, name):
        return self.__getattr__(name)
