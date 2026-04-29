from pymongo import MongoClient
from config import MONGO_URI, MONGO_DB

_client = None
_db = None


def get_db():
    global _client, _db
    if _db is None:
        _client = MongoClient(MONGO_URI)
        _db = _client[MONGO_DB]
    return _db


def get_file_object_collection():
    return get_db()['fs_file_object']


def get_operation_log_collection():
    return get_db()['fs_file_operation_log']
