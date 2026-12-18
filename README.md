# Cloud & Microservices Lab

Laboratório de arquitetura distribuída com dois serviços HTTP independentes, gateway resiliente, Docker Compose, Kubernetes e testes de integração.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white) ![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?logo=kubernetes&logoColor=white) [![CI](https://github.com/eniohenrique/cloud-microservices-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/eniohenrique/cloud-microservices-lab/actions/workflows/ci.yml)


## Demonstração online | Live demo

[**Acessar demonstração interativa**](https://enio-henrique-portfolio.enio-henrique12.chatgpt.site/demo.html?project=cloud) · [Portfólio profissional](https://enio-henrique-portfolio.enio-henrique12.chatgpt.site)

Simulador interativo dos três cenários: sucesso, falha transitória com retentativa e indisponibilidade 503. Mostra contadores e trace de eventos com X-Request-ID. Os serviços HTTP reais, Docker e Kubernetes não são implantados nesta demonstração web.

![Screenshot real da demonstração web](docs/demo.jpg)

### Arquitetura da versão web

```mermaid
flowchart LR
 A[Seleção de cenário] --> B[Gateway simulado]
 B --> C[Catalog simulado]
 C -->|Falha| D[Retentativa simulada]
 C -->|Sucesso| E[HTTP 200]
 D -->|Recuperação| E
 D -->|Falha| F[HTTP 503]
 E --> G[Trace e métricas]
 F --> G
```

A arquitetura original do laboratório está documentada abaixo.

```mermaid
flowchart LR
  U[Cliente] --> G[Gateway HTTP]
  G -->|Timeout e retry GET| C[Catalog Service]
  C --> G
  G --> M[Métricas e X-Request-ID]
```

## Recursos
- Serviços de catálogo e gateway executados em processos/containers separados.
- Timeout e retentativa limitada em GET, retorno 503 para indisponibilidade.
- Identificador de correlação, contadores de requisições e erros upstream.
- Endpoints /healthz, /readyz e /metrics (JSON).
- Deployments e Services Kubernetes, probes, limites de recursos e execução não root.

## Execução local sem containers
Em terminais diferentes:
```bash
python service.py catalog --port 8081
CATALOG_URL=http://127.0.0.1:8081 python service.py gateway --port 8080
curl -i http://127.0.0.1:8080/items
curl http://127.0.0.1:8080/metrics
python -m unittest -v
```

## Docker Compose
```bash
docker compose up --build
curl http://127.0.0.1:8080/items
docker compose down
```

## Kubernetes (cluster local)
Exemplo com kind instalado; use um cluster de laboratório:
```bash
docker build -t cloud-microservices-lab:local .
kind load docker-image cloud-microservices-lab:local
kubectl apply -f k8s/services.yaml
kubectl rollout status deployment/gateway
kubectl port-forward svc/gateway 8080:8080
```
Use o contexto correto antes de aplicar. Os serviços são ClusterIP e não criam exposição pública.

## Validação
Quatro testes locais de integração HTTP passaram: propagação de correlação, health/metrics, retentativas e 503, e 404. O Docker e os manifests foram preparados, mas não executados em um cluster nesta revisão.

Laboratório educacional: métricas são locais por instância, readiness verifica o processo (não o upstream), servidor HTTP é da biblioteca padrão e não foi projetado para produção. Não há secrets, dados reais ou infraestrutura corporativa.

## English
A microservices lab demonstrating gateway resilience, request tracing, health checks, Docker Compose, Kubernetes manifests and HTTP integration tests.
