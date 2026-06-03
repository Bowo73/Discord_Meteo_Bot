import json, os
from pymongo import MongoClient

MONGO_URI = open("/var/openfaas/secrets/mongo-uri").read().strip()
col = MongoClient(MONGO_URI)[os.getenv("MONGO_DB","myweather")][os.getenv("MONGO_COLLECTION","history")]

def handle(event, context):
    try:
        body = json.loads(event.body)
    except Exception as e:
        return {"statusCode": 400, "body": f"bad json: {e}"}

    if "error" in body:
        return {"statusCode": 200, "body": "error event skipped"}

    col.insert_one({k: v for k, v in body.items() if k != "_id"})
    return {"statusCode": 200, "body": "logged"}
