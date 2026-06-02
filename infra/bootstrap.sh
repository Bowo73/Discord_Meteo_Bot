#!/usr/bin/env bash
# infra/bootstrap.sh
# ----------------------------------------------------------------------
# Bootstrap complet de l'infra :
#  1. Registry Docker local
#  2. Cluster Kind (depuis 00-kind-cluster.yaml)
#  3. Connecte le registry au réseau Kind
#  4. Installe OpenFaaS CE via Helm
#  5. Applique tous les manifests YAML
#  6. Login faas-cli
# ----------------------------------------------------------------------
set -euo pipefail

CLUSTER_NAME="openfaas"
REGISTRY_NAME="registry"
REGISTRY_PORT="5000"

echo "▶ 1/6 — Registry Docker local"
if ! docker inspect "$REGISTRY_NAME" >/dev/null 2>&1; then
  docker run -d --restart=always \
    -p "${REGISTRY_PORT}:5000" \
    --name "$REGISTRY_NAME" \
    registry:2
else
  echo "   (registry déjà en cours d'exécution)"
fi

echo "▶ 2/6 — Cluster Kind"
if ! kind get clusters | grep -q "^${CLUSTER_NAME}$"; then
  kind create cluster --config infra/00-kind-cluster.yaml
else
  echo "   (cluster déjà existant)"
fi

echo "▶ 3/6 — Connexion registry ↔ réseau kind"
docker network connect kind "$REGISTRY_NAME" 2>/dev/null || \
  echo "   (déjà connecté)"

echo "▶ 4/6 — Installation OpenFaaS CE via Helm"

# Namespaces (idempotent)
kubectl create namespace openfaas    --dry-run=client -o yaml | kubectl apply -f -
kubectl create namespace openfaas-fn --dry-run=client -o yaml | kubectl apply -f -

# Repo Helm
helm repo add openfaas https://openfaas.github.io/faas-netes/ 2>/dev/null || true
helm repo update >/dev/null

# Secret basic-auth (créé une seule fois, persisté localement)
if ! kubectl get secret -n openfaas basic-auth >/dev/null 2>&1; then
  PASSWORD=$(head -c 12 /dev/urandom | shasum | cut -d' ' -f1)
  kubectl -n openfaas create secret generic basic-auth \
    --from-literal=basic-auth-user=admin \
    --from-literal=basic-auth-password="$PASSWORD"
  echo "$PASSWORD" > .openfaas-password
  chmod 600 .openfaas-password
  echo "   🔑 Password admin sauvegardé dans .openfaas-password"
else
  echo "   (secret basic-auth déjà présent)"
fi

# Install / upgrade OpenFaaS CE
helm upgrade openfaas --install openfaas/openfaas \
  --namespace openfaas \
  --set functionNamespace=openfaas-fn \
  --set generateBasicAuth=false \
  --set serviceType=NodePort \
  --set gateway.directFunctions=true \
  --set openfaasPro=false

kubectl rollout status -n openfaas deploy/gateway --timeout=300s

echo "▶ 5/6 — Application des manifests YAML"
kubectl apply -f infra/01-namespaces.yaml
kubectl apply -f infra/02-mongodb.yaml
kubectl apply -f infra/03-openfaas-gateway-nodeport.yaml
kubectl apply -f infra/05-prometheus-servicemonitor.yaml

if [[ -f infra/04-secrets.yaml ]]; then
  kubectl apply -f infra/04-secrets.yaml
else
  echo "   ⚠ infra/04-secrets.yaml absent."
  echo "     Copie 04-secrets.yaml.template, remplis-le, puis relance :"
  echo "     kubectl apply -f infra/04-secrets.yaml"
fi

echo "▶ 6/6 — Login faas-cli"

# Port-forward temporaire si rien n'écoute sur 8080
if ! curl -s -o /dev/null http://127.0.0.1:8080/healthz; then
  echo "   (démarrage d'un port-forward temporaire)"
  kubectl port-forward -n openfaas svc/gateway 8080:8080 >/dev/null 2>&1 &
  PF_PID=$!
  trap 'kill $PF_PID 2>/dev/null || true' EXIT
  sleep 3
fi

PASSWORD=$(kubectl get secret -n openfaas basic-auth \
  -o jsonpath="{.data.basic-auth-password}" | base64 -d)
echo -n "$PASSWORD" | faas-cli login \
  --username admin --password-stdin \
  --gateway http://127.0.0.1:8080

echo ""
echo "✅ Infra prête !"
echo "   Gateway OpenFaaS : http://127.0.0.1:8080"
echo "   Prometheus       : http://127.0.0.1:9090"
echo "   MongoDB          : mongo.data.svc.cluster.local:27017"
echo ""
echo "💡 Pense à lancer le port-forward dans un terminal dédié :"
echo "   kubectl port-forward -n openfaas svc/gateway 8080:8080"
echo ""
echo "Prochaine étape : faas-cli template store pull python3-http"
echo "                  puis créer les fonctions."
