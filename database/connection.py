from pymongo import MongoClient
from pymongo.database import Database
from config import Config

_client: MongoClient | None = None


def get_db() -> Database:
    global _client
    if _client is None:
        _client = MongoClient(Config.MONGO_URI)
    return _client[Config.DATABASE_NAME]