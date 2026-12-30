"""Queries used by the HTTP API."""
import random


class DB:
    def __init__(self, collection):
        self.collection = collection

    def get_one(self):
        ips = [doc.get("ip") for doc in self.collection.find({}, {"ip": 1})]
        if not ips:
            return None
        return random.choice(ips)

    def get_all(self):
        return [doc.get("ip") for doc in self.collection.find({}, {"ip": 1})]

    def delete_one(self, record_id):
        self.collection.delete_one({"_id": record_id})

    def total(self):
        return self.collection.count_documents({})
