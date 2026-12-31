import os
import json
from datetime import datetime, timezone
from bson import ObjectId
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import PyMongoError
import gridfs

from config import Config


class FallbackGridFSFile:
    """File-like wrapper compatible with GridOut for mongomock development fallback."""

    def __init__(self, data: bytes, filename: str, content_type: str, file_id: ObjectId):
        self._data = data
        self.filename = filename
        self.content_type = content_type
        self._id = file_id
        self.length = len(data)

    def read(self) -> bytes:
        return self._data


class FallbackGridFS:
    """Local filesystem-backed GridFS-compatible store used ONLY when mongomock fallback is active."""

    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)
        self.meta_path = os.path.join(self.base_dir, "_metadata.json")
        self._meta = self._load_meta()

    def _load_meta(self) -> dict:
        if os.path.exists(self.meta_path):
            try:
                with open(self.meta_path, "r", encoding="utf-8") as fh:
                    return json.load(fh)
            except Exception:
                return {}
        return {}

    def _save_meta(self):
        with open(self.meta_path, "w", encoding="utf-8") as fh:
            json.dump(self._meta, fh, indent=2)

    def put(self, data: bytes, filename: str = "file", content_type: str = "application/octet-stream", **kwargs) -> ObjectId:
        file_id = ObjectId()
        fid_str = str(file_id)
        bin_path = os.path.join(self.base_dir, fid_str)
        with open(bin_path, "wb") as fh:
            fh.write(data)
        self._meta[fid_str] = {
            "filename": filename,
            "content_type": content_type,
            "length": len(data),
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
            **{k: str(v) for k, v in kwargs.items()},
        }
        self._save_meta()
        return file_id

    def get(self, file_id) -> FallbackGridFSFile:
        fid_str = str(file_id)
        bin_path = os.path.join(self.base_dir, fid_str)
        if not os.path.exists(bin_path):
            raise FileNotFoundError(f"Media file {fid_str} not found.")
        with open(bin_path, "rb") as fh:
            data = fh.read()
        meta = self._meta.get(fid_str, {})
        return FallbackGridFSFile(
            data=data,
            filename=meta.get("filename", fid_str),
            content_type=meta.get("content_type", "application/octet-stream"),
            file_id=ObjectId(fid_str),
        )

    def delete(self, file_id):
        fid_str = str(file_id)
        bin_path = os.path.join(self.base_dir, fid_str)
        if os.path.exists(bin_path):
            os.remove(bin_path)
        if fid_str in self._meta:
            del self._meta[fid_str]
            self._save_meta()


class MongoDBManager:
    """Centralized MongoDB + GridFS manager covering all 10+ SMRITISETU collections."""

    COLLECTIONS = [
        "users",
        "historical_objects",
        "media_assets",
        "historical_documents",
        "historical_sources",
        "qr_codes",
        "chatbot_conversations",
        "historical_timeline",
        "research_findings",
        "gap_analysis_reports",
        "visitor_feedback",
    ]

    def __init__(self, uri: str = None, db_name: str = None, allow_fallback: bool = None):
        self.uri = uri or Config.MONGO_URI
        self.db_name = db_name or Config.MONGO_DB_NAME
        self.allow_fallback = Config.ALLOW_MONGOMOCK_FALLBACK if allow_fallback is None else allow_fallback
        self.client = None
        self.db = None
        self.fs = None
        self.is_mock = False
        self.connection_status = "disconnected"
        self.connection_message = ""
        self._connect()

    def _connect(self):
        try:
            client = MongoClient(
                self.uri,
                serverSelectionTimeoutMS=Config.MONGO_CONNECT_TIMEOUT_MS,
                connectTimeoutMS=Config.MONGO_CONNECT_TIMEOUT_MS,
            )
            client.admin.command("ping")
            self.client = client
            self.db = client[self.db_name]
            self.fs = gridfs.GridFS(self.db)
            self.is_mock = False
            self.connection_status = "connected"
            self.connection_message = f"Connected to MongoDB ({self.db_name})"
        except (PyMongoError, Exception) as exc:
            if not self.allow_fallback:
                raise RuntimeError(f"Unable to connect to MongoDB at {self.uri}: {exc}") from exc
            import mongomock

            self.client = mongomock.MongoClient()
            self.db = self.client[self.db_name]
            self.fs = FallbackGridFS(Config.UPLOADS_FALLBACK_DIR)
            self.is_mock = True
            self.connection_status = "fallback"
            self.connection_message = (
                "Running in local MongoDB-compatible demo mode (mongomock). "
                "Start MongoDB or set MONGO_URI in .env for persistent Atlas/local storage."
            )
        self._ensure_indexes()

    def _ensure_indexes(self):
        try:
            self.db.users.create_index([("username", ASCENDING)], unique=True)
            self.db.users.create_index([("email", ASCENDING)], unique=True)
            self.db.historical_objects.create_index([("object_id", ASCENDING)], unique=True)
            self.db.historical_objects.create_index([("period", ASCENDING)])
            self.db.historical_objects.create_index([("category", ASCENDING)])
            self.db.historical_objects.create_index([("exhibition_status", ASCENDING)])
            self.db.qr_codes.create_index([("object_id", ASCENDING)], unique=True)
            self.db.historical_documents.create_index([("object_id", ASCENDING)])
            self.db.historical_sources.create_index([("object_id", ASCENDING)])
            self.db.historical_timeline.create_index([("order_index", ASCENDING)])
            self.db.research_findings.create_index([("status", ASCENDING)])
            self.db.gap_analysis_reports.create_index([("created_at", DESCENDING)])
            self.db.chatbot_conversations.create_index([("session_id", ASCENDING)])
        except Exception:
            pass

    def store_media(
        self,
        data: bytes,
        filename: str,
        content_type: str,
        asset_type: str,
        object_id: str = None,
        caption: str = "",
        uploaded_by: str = "system",
    ) -> dict:
        file_id = self.fs.put(data, filename=filename, content_type=content_type)
        doc = {
            "file_id": str(file_id),
            "filename": filename,
            "content_type": content_type,
            "asset_type": asset_type,  # 'image' or 'model_3d' or 'qr_code'
            "size_bytes": len(data),
            "object_id": object_id,
            "caption": caption,
            "uploaded_by": uploaded_by,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        res = self.db.media_assets.insert_one(doc)
        doc["_id"] = str(res.inserted_id)
        return doc

    def get_media(self, file_id_str: str):
        return self.fs.get(ObjectId(file_id_str))

    def delete_media(self, file_id_str: str):
        try:
            self.fs.delete(ObjectId(file_id_str))
        except Exception:
            pass
        self.db.media_assets.delete_many({"file_id": file_id_str})

    def health_info(self) -> dict:
        counts = {}
        for col in self.COLLECTIONS:
            try:
                counts[col] = self.db[col].count_documents({})
            except Exception:
                counts[col] = 0
        return {
            "status": self.connection_status,
            "is_mock": self.is_mock,
            "database": self.db_name,
            "message": self.connection_message,
            "collections": counts,
        }


_db_manager = None


def get_db(force_new: bool = False, **kwargs) -> MongoDBManager:
    global _db_manager
    if _db_manager is None or force_new:
        _db_manager = MongoDBManager(**kwargs)
    return _db_manager
