# 🤖 OpenFaaS Discord Bot

A Discord bot deployed on **OpenFaaS** (Kubernetes via Kind) that handles slash commands using interactions endpoint.

---

## 📋 Prerequisites

- [Docker](https://docs.docker.com/get-docker/)
- [Kind](https://kind.sigs.k8s.io/docs/user/quick-start/)
- [kubectl](https://kubernetes.io/docs/tasks/tools/)
- [faas-cli](https://docs.openfaas.com/cli/install/)
- [Helm](https://helm.sh/docs/intro/install/)
- A Discord Application with a Bot token ([Discord Developer Portal](https://discord.com/developers/applications))

---

## 🚀 Quick Start

### 1. Clone the repo

\```bash
git clone https://gitlab.com/Driliodev/open_faas_bot_discord.git
cd open_faas_bot_discord
\```

### 2. Create the Kind cluster

\```bash
kind create cluster --config kind-config.yaml
\```

### 3. Deploy the infrastructure

\```bash
kubectl apply -f infra/
\```

### 4. Configure secrets

\```bash
kubectl create secret generic discord-secret \
  --from-literal=DISCORD_PUBLIC_KEY=<your_public_key> \
  --from-literal=DISCORD_TOKEN=<your_bot_token> \
  --from-literal=DISCORD_APP_ID=<your_app_id> \
  -n openfaas-fn
\```

### 5. Deploy the functions

\```bash
cd functions/
faas-cli up -f stack.yaml
\```

---

## 🌐 Access

| Service | URL |
|---|---|
| OpenFaaS Gateway | http://127.0.0.1:8080 |
| Prometheus | http://127.0.0.1:9090 |

\```bash
# Terminal 1
kubectl port-forward -n openfaas svc/gateway 8080:8080

# Terminal 2
kubectl port-forward -n openfaas svc/prometheus 9090:9090
\```

---

## 🔧 Configure Discord Interactions Endpoint

In the [Discord Developer Portal](https://discord.com/developers/applications),  
set your **Interactions Endpoint URL** to:

\```
http://<your-public-ip>:8080/function/discord-interactions
\```

> 💡 Use [ngrok](https://ngrok.com/) for local exposure:
> \```bash
> ngrok http 8080
> \```

---

## 📊 Monitoring

Access Prometheus at **http://127.0.0.1:9090** and query:

\```promql
gateway_function_invocation_total
\```

Check scrape targets at: http://127.0.0.1:9090/targets

---

## 📁 Project Structure

\```
.
├── kind-config.yaml
├── infra/
│   ├── 01-namespaces.yaml
│   ├── 02-openfaas.yaml
│   └── 05-prometheus-servicemonitor.yaml
├── functions/
│   ├── stack.yaml
│   ├── discord-interactions/
│   ├── history-logger/
│   ├── history-query/
│   ├── user-prefs/
│   ├── weather/
│   └── admin-notifier/
└── README.md
\```

---

## 🛠️ Useful Commands

\```bash
# Check functions status
faas-cli list

# View function logs
kubectl logs -n openfaas-fn deployment/discord-interactions -f

# Check all pods
kubectl get pods -n openfaas
kubectl get pods -n openfaas-fn
\```

# Grafana
kubectl create namespace monitoring

kubectl create deployment grafana `
  --image=grafana/grafana:latest `
  -n monitoring

kubectl expose deployment grafana `
  --type=ClusterIP `
  --port=3000 `
  --target-port=3000 `
  -n monitoring

kubectl port-forward -n monitoring svc/grafana 3000:3000

http://prometheus.openfaas.svc.cluster.local:9090
---

## 📝 License

MIT
