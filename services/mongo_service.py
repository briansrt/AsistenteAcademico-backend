import logging
from bson import ObjectId
from bson.errors import InvalidId
from pymongo.collection import Collection

logger = logging.getLogger(__name__)


def serialize_doc(doc: dict) -> dict:
    """Convierte _id de ObjectId a string para serialización JSON."""
    if doc and "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc


def get_all(collection: Collection, filters: dict | None = None) -> list[dict]:
    query = filters or {}
    docs = list(collection.find(query))
    return [serialize_doc(d) for d in docs]


def get_by_id(collection: Collection, doc_id: str) -> dict | None:
    try:
        doc = collection.find_one({"_id": ObjectId(doc_id)})
        return serialize_doc(doc) if doc else None
    except InvalidId:
        logger.warning("ID inválido: %s", doc_id)
        return None


def create(collection: Collection, data: dict) -> dict:
    result = collection.insert_one(data)
    data["_id"] = str(result.inserted_id)
    return data


def update(collection: Collection, doc_id: str, data: dict) -> dict | None:
    try:
        result = collection.find_one_and_update(
            {"_id": ObjectId(doc_id)},
            {"$set": data},
            return_document=True,
        )
        return serialize_doc(result) if result else None
    except InvalidId:
        logger.warning("ID inválido: %s", doc_id)
        return None


def delete(collection: Collection, doc_id: str) -> bool:
    try:
        result = collection.delete_one({"_id": ObjectId(doc_id)})
        return result.deleted_count > 0
    except InvalidId:
        logger.warning("ID inválido: %s", doc_id)
        return False