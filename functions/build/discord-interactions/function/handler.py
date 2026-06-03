import json
import os
import requests
from nacl.signing import VerifyKey
from nacl.exceptions import BadSignatureError

PUBKEY = open("/var/openfaas/secrets/discord-pubkey").read().strip()

URLS = {
    "user_prefs": os.getenv("USER_PREFS_URL"),
    "weather":    os.getenv("WEATHER_URL"),
    "history":    os.getenv("HISTORY_URL"),
}

# ── Discord signature verification ──────────────────────────────────────────
def verify(headers: dict, raw_body: bytes) -> bool:
    try:
        headers = {k.lower(): v for k, v in headers.items()}
        sig       = headers.get("x-signature-ed25519", "")
        timestamp = headers.get("x-signature-timestamp", "")
        if not sig or not timestamp:
            return False
        vk = VerifyKey(bytes.fromhex(PUBKEY))
        vk.verify(f"{timestamp}".encode() + raw_body, bytes.fromhex(sig))
        return True
    except (BadSignatureError, ValueError):
        return False

# ── Slash command handlers ───────────────────────────────────────────────────
def cmd_meteo(options: list, user_id: str) -> str:
    # /meteo [ville]
    city = next((o["value"] for o in options if o["name"] == "ville"), None)

    if not city:
        # récupère la ville favorite
        r = requests.get(URLS["user_prefs"], params={"user": user_id}, timeout=5)
        if r.ok:
            city = r.json().get("city")
        if not city:
            return "❌ Aucune ville fournie et aucune ville favorite enregistrée.\nUtilise `/favori <ville>` d'abord."

    r = requests.get(URLS["weather"], params={"city": city, "user": user_id}, timeout=10)
    if not r.ok:
        return f"❌ Erreur météo ({r.status_code})"

    d = r.json()
    return (
        f"🌤 **{d['city']}** — {d['description'].capitalize()}\n"
        f"🌡 {d['temp']}°C  (ressenti {d['feels_like']}°C)\n"
        f"💧 Humidité : {d['humidity']}%  💨 Vent : {d['wind_speed']} km/h"
    )

def cmd_favori(options: list, user_id: str) -> str:
    # /favori <ville>
    city = next((o["value"] for o in options if o["name"] == "ville"), None)
    if not city:
        return "❌ Précise une ville."
    r = requests.post(URLS["user_prefs"],
                      json={"user": user_id, "city": city}, timeout=5)
    if r.ok:
        return f"✅ Ville favorite enregistrée : **{city}**"
    return f"❌ Erreur ({r.status_code})"

def cmd_historique(user_id: str) -> str:
    # /historique
    r = requests.get(URLS["history"], params={"user": user_id}, timeout=5)
    if not r.ok:
        return f"❌ Erreur ({r.status_code})"
    records = r.json()
    if not records:
        return "📭 Aucune consultation enregistrée."
    lines = [f"• **{rec['city']}** — {rec['temp']}°C — <t:{rec['ts']}:R>"
             for rec in records[:10]]
    return "📜 **Tes 10 dernières consultations :**\n" + "\n".join(lines)

# ── Entry point ──────────────────────────────────────────────────────────────
def handle(event, context):
    if not verify(dict(event.headers), event.body if isinstance(event.body, bytes)
    else event.body.encode()):
        return {"statusCode": 401, "body": "invalid signature"}

    payload = json.loads(event.body)

    # PING de Discord lors de l'enregistrement de l'endpoint
    if payload["type"] == 1:
        return {"statusCode": 200,
                "body": json.dumps({"type": 1}),
                "headers": {"Content-Type": "application/json"}}

    # Slash command (type 2)
    if payload["type"] == 2:
        cmd     = payload["data"]["name"]
        options = payload["data"].get("options", [])
        user_id = payload["member"]["user"]["id"]

        if cmd == "meteo":
            content = cmd_meteo(options, user_id)
        elif cmd == "favori":
            content = cmd_favori(options, user_id)
        elif cmd == "historique":
            content = cmd_historique(user_id)
        else:
            content = "❓ Commande inconnue."

        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({
                "type": 4,                          # CHANNEL_MESSAGE_WITH_SOURCE
                "data": {"content": content}
            })
        }

    return {"statusCode": 400, "body": "unknown interaction type"}
