import json, os
from pymongo import MongoClient, DESCENDING

MONGO_URI = open("/var/openfaas/secrets/mongo-uri").read().strip()
DB        = os.getenv("MONGO_DB", "myweather")
COL       = os.getenv("MONGO_COLLECTION", "history")

client = MongoClient(MONGO_URI)
col    = client[DB][COL]

def handle(event, context):
    user = (event.query or {}).get("user")
    if not user:
        return {"statusCode": 400, "body": "missing ?user="}

    docs = list(
        col.find({"user": user}, {"_id": 0})
        .sort("ts", DESCENDING)
        .limit(10)
    )
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(docs),
    }
