"""MongoDB access."""
import pymongo

from config import MONGO_DB, MONGO_HOST, MONGO_PORT
from proxy_basic_config import collection_name

_client = None


def get_client():
    global _client
    if _client is None:
        _client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT, serverSelectionTimeoutMS=5000)
    return _client


def get_collection(name=None):
    return get_client()[MONGO_DB][name or collection_name]


def save_proxy(document, name=None):
    get_collection(name).replace_one({"_id": document["_id"]}, document, upsert=True)
