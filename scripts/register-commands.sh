#!/usr/bin/env bash
# Enregistre les slash commands sur ton application Discord
# Usage : APP_ID=xxx BOT_TOKEN=yyy bash scripts/register-commands.sh

set -euo pipefail

APP_ID=$(kubectl get secret -n openfaas-fn discord-appid -o jsonpath='{.data.discord-appid}' | base64 -d)
BOT_TOKEN=$(kubectl get secret -n openfaas-fn discord-token -o jsonpath='{.data.discord-token}' | base64 -d)

BASE="https://discord.com/api/v10/applications/${APP_ID}/commands"

echo "▶ Enregistrement des slash commands pour app ${APP_ID}"

# /meteo [ville]
curl -sX POST "$BASE" \
  -H "Authorization: Bot ${BOT_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "meteo",
    "description": "Affiche la météo actuelle",
    "options": [{
      "name": "ville",
      "description": "Ville à consulter (défaut : ta ville favorite)",
      "type": 3,
      "required": false
    }]
  }' | jq .name

# /favori <ville>
curl -sX POST "$BASE" \
  -H "Authorization: Bot ${BOT_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "favori",
    "description": "Enregistre ta ville favorite",
    "options": [{
      "name": "ville",
      "description": "Ta ville favorite",
      "type": 3,
      "required": true
    }]
  }' | jq .name

# /historique
curl -sX POST "$BASE" \
  -H "Authorization: Bot ${BOT_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "historique",
    "description": "Affiche tes 10 dernières consultations météo"
  }' | jq .name
