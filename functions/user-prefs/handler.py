import json, os
from pymongo import MongoClient

MONGO_URI = open("/var/openfaas/secrets/mongo-uri").read().strip()
DB        = os.getenv("MONGO_DB", "myweather")
COL       = os.getenv("MONGO_COLLECTION", "users")

client = MongoClient(MONGO_URI)
col    = client[DB][COL]

def handle(event, context):
    method = event.method.upper()

    if method == "GET":
        user = (event.query or {}).get("user")
        if not user:
            return {"statusCode": 400, "body": "missing ?user="}
        doc = col.find_one({"user": user}, {"_id": 0})
        if not doc:
            return {"statusCode": 404, "body": json.dumps({"city": None}),
                    "headers": {"Content-Type": "application/json"}}
        return {"statusCode": 200,
                "body": json.dumps(doc),
                "headers": {"Content-Type": "application/json"}}

    if method == "POST":
        data = json.loads(event.body)
        user = data.get("user")
        city = data.get("city")
        if not user or not city:
            return {"statusCode": 400, "body": "missing user or city"}
        col.update_one({"user": user}, {"$set": {"city": city}}, upsert=True)
        return {"statusCode": 200,
                "body": json.dumps({"ok": True, "user": user, "city": city}),
                "headers": {"Content-Type": "application/json"}}

    return {"statusCode": 405, "body": "method not allowed"}
