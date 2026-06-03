import json, os, requests

TOKEN         = open("/var/openfaas/secrets/discord-token").read().strip()
ADMIN_CHANNEL = open("/var/openfaas/secrets/admin-channel").read().strip()
DISCORD_API   = "https://discord.com/api/v10"

def post_discord(message: str):
    requests.post(
        f"{DISCORD_API}/channels/{ADMIN_CHANNEL}/messages",
        headers={"Authorization": f"Bot {TOKEN}",
                 "Content-Type": "application/json"},
        json={"content": message},
        timeout=5,
    )

def handle(event, context):
    try:
        body = json.loads(event.body)
    except Exception as e:
        return {"statusCode": 400, "body": f"bad json: {e}"}

    msg = (
        f"🚨 **Erreur OWM**\n"
        f"Ville : `{body.get('city', '?')}`\n"
        f"User  : `{body.get('user', '?')}`\n"
        f"Erreur: `{body.get('error', '?')}`"
    )
    post_discord(msg)
    return {"statusCode": 200, "body": "notified"}
