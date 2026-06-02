import json, os, time, requests

OWM_KEY = open("/var/openfaas/secrets/owm-key").read().strip()
OWM_URL = "https://api.openweathermap.org/data/2.5/weather"
GW      = os.getenv("GATEWAY_URL", "http://gateway.openfaas:8080")

def fetch_weather(city):
    r = requests.get(OWM_URL, params={
        "q": city, "appid": OWM_KEY, "units": "metric", "lang": "fr"
    }, timeout=8)
    r.raise_for_status()
    d = r.json()
    return {
        "city": d["name"], "country": d["sys"]["country"],
        "description": d["weather"][0]["description"],
        "temp": round(d["main"]["temp"], 1),
        "feels_like": round(d["main"]["feels_like"], 1),
        "humidity": d["main"]["humidity"],
        "wind_speed": round(d["wind"]["speed"] * 3.6, 1),
        "ts": int(time.time()),
    }

def call_async(function: str, payload: dict):
    """Fire-and-forget HTTP call to an OpenFaaS function."""
    try:
        requests.post(
            f"{GW}/function/{function}",
            json=payload, timeout=3
        )
    except Exception:
        pass

def handle(event, context):
    params  = event.query or {}
    city    = params.get("city")
    user_id = params.get("user")

    if not city:
        return {"statusCode": 400, "body": "missing ?city="}

    try:
        data = fetch_weather(city)
    except requests.HTTPError as e:
        if e.response.status_code == 404:
            return {"statusCode": 404,
                    "body": json.dumps({"error": f"ville inconnue : {city}"}),
                    "headers": {"Content-Type": "application/json"}}
        # Notifie l'admin via Discord
        call_async("admin-notifier", {
            "error": str(e),
            "city":  city,
            "user":  user_id,
        })
        return {"statusCode": 502,
                "body": json.dumps({"error": "OWM unavailable"}),
                "headers": {"Content-Type": "application/json"}}

    if user_id:
        data["user"] = user_id
        call_async("history-logger", data)

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(data),
    }
