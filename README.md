# US Media Business Data Pipelines

Production-ready data engineering infrastructure for a US media business, featuring multi-environment Terraform setup with GKE, Dataflow, Airflow orchestration, and FastAPI services.

## Business Context & Vision

This platform is designed for **US Media Business** use cases, including streaming services, digital publishing, social media platforms, content distribution networks, and advertising platforms.

### Primary Business Objectives

1. **Content Personalization**
   - Recommend relevant content to users based on behavior
   - Increase engagement and watch time
   - Reduce churn through better content matching

2. **Audience Analytics**
   - Understand viewer demographics and preferences
   - Track engagement patterns across devices and platforms
   - Segment users for targeted campaigns

3. **Ad Revenue Optimization**
   - Target advertisements effectively
   - Measure ad performance and ROI
   - Optimize ad placement and bidding strategies

4. **Content Performance Analysis**
   - Track which content performs well
   - Identify trending topics and viral content
   - Guide content creation and acquisition decisions

5. **Subscriber Retention**
   - Predict churn risk
   - Identify at-risk users early
   - Trigger retention campaigns

6. **Cost Optimization**
   - Efficient content delivery (CDN optimization)
   - Infrastructure cost management
   - Resource allocation optimization

### Multi-Year AI/ML Roadmap

#### Phase 1: Foundation (Months 1-6)
- Establish data ingestion from all sources (apps, web, streaming services)
- Build data warehouse structure in BigQuery
- Create basic analytics dashboards
- Deploy initial ML model serving infrastructure
- Set up data quality monitoring

#### Phase 2: ML Model Deployment (Months 6-12)
- **Recommendation Systems**: Collaborative filtering, content-based recommendations
- **User Segmentation**: Behavioral clustering and value-based segmentation
- **Content Classification**: Genre classification, sentiment analysis
- **Predictive Analytics**: Churn prediction, engagement prediction, LTV estimation

#### Phase 3: Advanced ML & Personalization (Year 2)
- **Deep Learning Models**: Neural collaborative filtering, sequence models
- **Real-time Systems**: Low-latency model serving (<50ms), stream processing
- **Automated Content Understanding**: Video scene classification, automated tagging

#### Phase 4: Generative AI & Advanced Analytics (Years 2-3)
- **Generative AI**: Content creation assistance, automated video editing
- **Advanced NLP**: Conversational AI, semantic search, content moderation
- **Computer Vision**: Video quality analysis, object detection
- **Real-time Fraud Detection**: Account takeover prevention, bot detection

## Key Use Cases & Data Pipelines

### 1. User Engagement Pipeline
**Business Value**: Understand user behavior to drive personalization and retention

**Data Sources**: Clickstream data, video watch events, mobile app interactions, search queries
**Transformations**: Session aggregation, engagement score calculation, user state tracking
**Outputs**: `user_sessions`, `daily_user_engagement`, `user_features` tables
**Frequency**: Hourly batch + real-time streaming
**ML Applications**: Churn prediction, recommendation models, user segmentation

### 2. Content Analytics Pipeline
**Business Value**: Track content performance to guide strategy and acquisition

**Data Sources**: Content metadata, view counts, completion rates, social shares, ratings
**Transformations**: Performance scoring, trending analysis, creator metrics
**Outputs**: `content_performance`, `trending_content`, `creator_insights` tables
**Frequency**: Hourly for trending, daily for historical analysis
**ML Applications**: Content recommendation, viral prediction, content quality scoring

### 3. Recommendation Engine Pipeline
**Business Value**: Power personalized content recommendations to increase engagement

**Data Sources**: User-item interactions, user profiles, content features, contextual data
**Transformations**: Interaction matrix construction, collaborative filtering, content-based features
**Outputs**: `user_item_matrix`, `user_embeddings`, `item_embeddings` tables
**Frequency**: Daily batch for training, real-time for feature updates
**ML Applications**: Collaborative filtering, content-based filtering, hybrid recommendations

### 4. Ad Analytics & Optimization Pipeline
**Business Value**: Maximize ad revenue through performance tracking and optimization

**Data Sources**: Ad impressions, click-through events, conversions, bid data, campaign metadata
**Transformations**: Campaign performance calculation, attribution modeling, optimization signals
**Outputs**: `ad_performance`, `advertiser_dashboards`, `optimization_signals` tables
**Frequency**: Hourly for active campaigns, daily for historical
**ML Applications**: CTR prediction, conversion prediction, bid optimization

### 5. Content Moderation Pipeline
**Business Value**: Ensure platform safety through automated content moderation

**Data Sources**: User-generated content, video/image uploads, reported content, user behavior
**Transformations**: Toxicity scoring, content classification, copyright detection, risk scoring
**Outputs**: `moderation_queue`, `automated_actions`, `user_risk_scores` tables
**Frequency**: Real-time streaming for critical content
**ML Applications**: Text classification, image classification, anomaly detection

### 6. Subscriber Churn Prediction Pipeline
**Business Value**: Reduce churn through early identification and intervention

**Data Sources**: Subscription events, usage patterns, support tickets, payment history
**Transformations**: Churn risk scoring, LTV calculation, engagement trend analysis
**Outputs**: `churn_risk_scores`, `at_risk_users`, `retention_campaigns` tables
**Frequency**: Daily batch for training, hourly for scoring
**ML Applications**: Churn prediction, LTV prediction, intervention optimization

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│ GKE Cluster (Kubernetes)                                │
│                                                         │
│  ┌──────────────┐  ┌─────────────┐  ┌────────────────┐  │
│  │   Airflow    │  │  FastAPI    │  │  Prometheus/   │  │
│  │  (orchestrate│  │  (ML APIs)  │  │  Grafana       │  │
│  │   pipelines) │  │             │  │  (monitoring)  │  │
│  └──────┬───────┘  └─────────────┘  └────────────────┘  │
│         │                                               │
└─────────┼───────────────────────────────────────────────┘
          │ triggers
          ↓
┌─────────────────────────────────────┐
│  Dataflow Jobs (managed)            │
│  - Execute data transformations     │
│  - Auto-scale independently         │
│  - Pay only when running            │
└─────────────────────────────────────┘
          ↓
┌─────────────────────────────────────┐
│  BigQuery / Cloud Storage           │
└─────────────────────────────────────┘
```

## 📦 What's Included

This repository contains a **complete, production-ready data platform** with:

### Infrastructure (Terraform)
✅ **5 Reusable Modules**: networking, gke, dataflow, databases, monitoring  
✅ **3 Environments**: dev, staging, prod (each with dedicated state backends)  
✅ **45+ Configuration Files**: Fully parameterized and documented  

### Kubernetes Workloads
✅ **Airflow** with Helm charts and KubernetesExecutor  
✅ **FastAPI** service with auto-scaling (HPA)  
✅ **Prometheus/Grafana** monitoring stack  
✅ **Cloud SQL Proxy** for secure database access  

### Data Pipelines
✅ **Batch ETL** DAG with Dataflow integration  
✅ **Streaming Pipeline** manager for real-time processing  
✅ **BigQuery** integration for analytics  

### Automation & CI/CD
✅ **4 Helper Scripts** for multi-environment management  
✅ **3 GitHub Actions** workflows for automated deployment  
✅ **Environment comparison** and deployment tools  

### Documentation
✅ **Complete guides**: README, SETUP, QUICKSTART, PROJECT_SUMMARY  
✅ **78+ files** with ~5000+ lines of production-ready code  

### What You Get Out of the Box

**Infrastructure**:
- GKE cluster with 3 dedicated node pools (Airflow, APIs, Monitoring)
- Cloud SQL PostgreSQL for Airflow metadata
- Cloud Memorystore Redis for Airflow Celery
- Dataflow for scalable data processing
- BigQuery for data warehousing
- Private networking with Cloud NAT

**Orchestration**:
- Apache Airflow with KubernetesExecutor
- DAGs for batch and streaming pipelines
- Integration with Dataflow

**APIs**:
- FastAPI ML prediction service
- Auto-scaling with HPA
- Health checks and monitoring

**Monitoring**:
- Prometheus for metrics
- Grafana for visualization
- Ready for custom dashboards

## Project Structure

```
.
├── terraform/
│   ├── modules/
│   │   ├── networking/      # VPC, subnets, Cloud NAT
│   │   ├── gke/             # GKE cluster with node pools
│   │   ├── dataflow/        # Dataflow resources
│   │   ├── databases/       # Cloud SQL, Redis
│   │   └── monitoring/      # Monitoring resources
│   └── environments/
│       ├── dev/             # Dev environment
│       ├── staging/         # Staging environment
│       └── prod/            # Production environment
├── k8s/
│   ├── base/                # Namespaces
│   ├── airflow/             # Airflow Helm values & configs
│   ├── apis/                # API deployments
│   └── monitoring/          # Prometheus/Grafana
├── airflow/
│   └── dags/                # Airflow DAGs
├── api/                     # FastAPI application
├── scripts/                 # Deployment scripts
└── .github/workflows/       # CI/CD pipelines
```

## Features

### Infrastructure
- **Multi-Environment**: Dev, Staging, and Production environments
- **GKE**: Kubernetes cluster with dedicated node pools
- **Dataflow**: Managed Apache Beam pipelines
- **Cloud SQL**: PostgreSQL for Airflow metadata
- **Cloud Memorystore**: Redis for Airflow Celery
- **Monitoring**: Prometheus & Grafana stack

### Data Engineering
- **Airflow**: Workflow orchestration with KubernetesExecutor
- **Dataflow**: Scalable batch and streaming pipelines
- **BigQuery**: Data warehouse for analytics

### APIs
- **FastAPI**: High-performance ML prediction endpoints
- **Auto-scaling**: HPA for dynamic scaling
- **Health Checks**: Liveness and readiness probes

## Prerequisites

- Google Cloud Platform account
- `gcloud` CLI configured
- Terraform >= 1.5
- kubectl
- Helm 3.x
- Docker

## Quick Start

### 1. Initialize All Environments

```bash
# Make scripts executable
chmod +x scripts/*.sh

# Initialize Terraform for all environments
./scripts/init-all-envs.sh
```

### 2. Configure Environment Variables

Update `terraform/environments/*/terraform.tfvars` with your project details:

```hcl
project_id   = "your-company-dataplatform-dev"
region       = "us-central1"
# ... other variables
```

### 3. Deploy Infrastructure

```bash
# Deploy to dev
./scripts/deploy-env.sh dev

# Deploy to staging
./scripts/deploy-env.sh staging

# Deploy to prod (requires confirmation)
./scripts/deploy-env.sh prod
```

### 4. Configure kubectl

```bash
gcloud container clusters get-credentials dataplatform-dev-gke \
  --region us-central1 \
  --project your-project-dev
```

### 5. Deploy Airflow

```bash
# Add Airflow Helm repo
helm repo add apache-airflow https://airflow.apache.org
helm repo update

# Install Airflow
helm install airflow apache-airflow/airflow \
  --namespace airflow \
  --create-namespace \
  --values k8s/airflow/values.yaml \
  --wait

# Deploy Cloud SQL Proxy
kubectl apply -f k8s/airflow/cloudsql-proxy.yaml
```

### 6. Deploy APIs

```bash
# Build and push Docker image
docker build -t gcr.io/your-project/ml-api:latest ./api
docker push gcr.io/your-project/ml-api:latest

# Deploy to GKE
kubectl apply -f k8s/apis/fastapi-deployment.yaml
```

### 7. Deploy Monitoring

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --values k8s/monitoring/prometheus-values.yaml
```

## 📊 Environment Comparison

| Resource | Dev | Staging | Prod |
|----------|-----|---------|------|
| **Airflow Nodes** | 1-3 | 2-5 | 3-10 |
| **Airflow Machine** | n2-standard-2 | n2-standard-4 | n2-standard-8 |
| **API Nodes** | 1-5 | 2-8 | 3-20 |
| **API Machine** | n2-standard-2 | n2-standard-2 | n2-standard-4 |
| **Database** | Small (db-g1-small) | Medium (2 vCPU, 7.68GB) | Large (4 vCPU, 15GB) |
| **DB Availability** | ZONAL | REGIONAL (HA) | REGIONAL (HA) |
| **Dataflow Prime** | No | Yes | Yes |
| **Cost/Month** | $300-500 | $800-1200 | $2000-4000 |

## Common Operations

### Compare Environments

```bash
./scripts/compare-envs.sh
```

### Plan All Environments

```bash
./scripts/plan-all-envs.sh
```

### Access Airflow UI

```bash
# Port-forward to Airflow webserver
kubectl port-forward -n airflow svc/airflow-webserver 8080:8080

# Access at http://localhost:8080
```

### View Logs

```bash
# Airflow scheduler logs
kubectl logs -n airflow deployment/airflow-scheduler -f

# API logs
kubectl logs -n apis deployment/ml-api -f
```

### Scale Resources

```bash
# Scale API replicas
kubectl scale deployment/ml-api -n apis --replicas=5

# Scale node pool (via Terraform)
cd terraform/environments/dev
# Update api_min_nodes in terraform.tfvars
terraform apply
```

## CI/CD

GitHub Actions workflows are configured for:

- **Terraform**: Auto-deploy infrastructure on push to main/staging/develop
- **Airflow**: Deploy Airflow on DAG changes
- **API**: Build and deploy API on code changes

### Required Secrets

Add these secrets to your GitHub repository:

- `GCP_SA_KEY_DEV`: Service account key for dev
- `GCP_SA_KEY_STAGING`: Service account key for staging
- `GCP_SA_KEY_PROD`: Service account key for prod

## Airflow DAGs

### Daily ETL Pipeline (`daily_etl.py`)

Runs daily at 2 AM:
1. Validates input data exists
2. Triggers Dataflow job for transformation
3. Validates output in BigQuery
4. Sends completion notification

### Streaming Pipeline (`start_streaming.py`)

Manages long-running streaming Dataflow jobs:
- Reads from Pub/Sub
- Processes events in 60s windows
- Writes to BigQuery

## API Endpoints

### FastAPI ML Service

- `GET /`: API information
- `GET /health`: Health check
- `POST /predict`: ML predictions

Example request:
```bash
curl -X POST http://ml-api/predict \
  -H "Content-Type: application/json" \
  -d '{
    "features": {"feature1": 1.0, "feature2": 2.0},
    "model_name": "default"
  }'
```

## Monitoring

### Grafana Dashboards

Access Grafana:
```bash
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80
# Default credentials: admin / CHANGE_ME
```

### Prometheus Metrics

View metrics:
```bash
kubectl port-forward -n monitoring svc/prometheus-prometheus 9090:9090
```

## Security Best Practices

1. **Secrets Management**: Use Google Secret Manager for production
2. **Workload Identity**: Enabled for pod-to-GCP authentication
3. **Private GKE**: Nodes use private IPs only
4. **Network Policies**: Implement between namespaces
5. **RBAC**: Configure for least-privilege access

## Cost Optimization

- **Dev**: Single-zone, smaller machines, ZONAL database (~$300-500/month)
- **Staging**: Production-like but smaller scale (~$800-1200/month)
- **Prod**: Multi-zone, HA, auto-scaling enabled (~$2000-4000/month base + usage)
- **Dataflow**: Use FlexRS for batch jobs (60% cost savings)
- **GKE**: Configure autoscaling and use spot VMs for non-critical workloads

## 🚀 Next Steps

1. **Review**: Check [QUICKSTART.md](QUICKSTART.md) for 15-minute setup
2. **Configure**: Update project IDs in `terraform.tfvars` files
3. **Deploy**: Run `./scripts/deploy-env.sh dev`
4. **Customize**: Add your actual data pipelines and ML models
5. **Learn More**: See [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) for detailed architecture

## Troubleshooting

### Terraform State Issues

```bash
# List state
cd terraform/environments/dev
terraform state list

# Fix state lock
terraform force-unlock <lock-id>
```

### GKE Connection Issues

```bash
# Re-authenticate
gcloud container clusters get-credentials dataplatform-dev-gke \
  --region us-central1 \
  --project your-project-dev
```

### Airflow Database Connection

```bash
# Test Cloud SQL Proxy
kubectl exec -it -n airflow deployment/cloudsql-proxy -- /bin/sh
# Inside pod:
nc -zv localhost 5432
```

## Contributing

1. Create feature branch from `develop`
2. Make changes
3. Test in dev environment
4. Create PR to `staging` branch
5. After validation, merge to `main` for production

## Support

For issues related to:
- **Infrastructure**: Contact DevOps team
- **Data Pipelines**: Contact Data Engineering team
- **APIs**: Contact ML Engineering team

## Documentation

- **[README.md](README.md)** - This file, main documentation
- **[QUICKSTART.md](QUICKSTART.md)** - 15-minute quick start guide
- **[SETUP.md](SETUP.md)** - Detailed setup instructions
- **[PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)** - Complete architecture overview

## License

Proprietary - All Rights Reserved

## References

- [Google Cloud Dataflow](https://cloud.google.com/dataflow)
- [Apache Airflow](https://airflow.apache.org/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [Terraform GCP Provider](https://registry.terraform.io/providers/hashicorp/google/latest/docs)

---

**Created**: October 2025 | **Version**: 1.0.0  
**78+ files** | **~5000+ lines of code** | **Production-ready**
