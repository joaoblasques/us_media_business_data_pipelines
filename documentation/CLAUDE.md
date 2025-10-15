# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Production-ready data engineering infrastructure for US media business, featuring multi-environment Terraform setup (dev/staging/prod) with GKE, Dataflow, Airflow orchestration, and FastAPI services. The project uses a modular architecture with separate infrastructure components that can be deployed independently.

## Build & Test Commands

### Infrastructure Management

```bash
# Initialize all Terraform environments
./scripts/init-all-envs.sh

# Plan changes across all environments
./scripts/plan-all-envs.sh

# Deploy specific environment (dev/staging/prod)
./scripts/deploy-env.sh dev     # No confirmation required
./scripts/deploy-env.sh staging # No confirmation required
./scripts/deploy-env.sh prod    # Requires typing 'PRODUCTION'

# Compare configurations across environments
./scripts/compare-envs.sh

# Work with individual environment
cd terraform/environments/dev
terraform init
terraform plan
terraform apply
terraform output  # View outputs like cluster name, connection strings
```

### Kubernetes Operations

```bash
# Get GKE credentials (replace environment name)
gcloud container clusters get-credentials dataplatform-dev-gke \
  --region us-central1 --project YOUR-PROJECT-ID

# Deploy all base resources
kubectl apply -f k8s/base/namespaces.yaml

# Deploy Airflow components
kubectl apply -f k8s/airflow/cloudsql-proxy.yaml
helm install airflow apache-airflow/airflow \
  --namespace airflow \
  --values k8s/airflow/values.yaml

# Deploy API
kubectl apply -f k8s/apis/fastapi-deployment.yaml

# View logs
kubectl logs -n airflow deployment/airflow-scheduler -f
kubectl logs -n apis deployment/ml-api -f

# Access Airflow UI
kubectl port-forward -n airflow svc/airflow-webserver 8080:8080
```

### Airflow DAG Development

```bash
# List DAGs from scheduler
kubectl exec -n airflow deployment/airflow-scheduler -- airflow dags list

# Trigger DAG manually
kubectl exec -n airflow deployment/airflow-scheduler -- \
  airflow dags trigger daily_etl_pipeline

# Test specific task
kubectl exec -n airflow deployment/airflow-scheduler -- \
  airflow tasks test daily_etl_pipeline validate_input_data 2024-01-01

# Copy DAG to cluster (for testing)
kubectl cp airflow/dags/new_dag.py \
  airflow/airflow-scheduler-0:/opt/airflow/dags/
```

### API Development

```bash
# Build and push Docker image
cd api
docker build -t gcr.io/YOUR-PROJECT/ml-api:VERSION .
docker push gcr.io/YOUR-PROJECT/ml-api:VERSION

# Test locally
docker run -p 8000:8000 gcr.io/YOUR-PROJECT/ml-api:VERSION

# Update deployment
kubectl set image deployment/ml-api -n apis \
  ml-api=gcr.io/YOUR-PROJECT/ml-api:VERSION

# Test API endpoints
curl http://localhost:8000/health
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"features": {"feature1": 1.0}, "model_name": "default"}'
```

## Architecture

### Multi-Environment Strategy

The project uses three distinct environments with separate GCP projects and Terraform state:
- **Dev**: Single-zone, minimal resources, ZONAL database, no deletion protection
- **Staging**: Production-like with HA, REGIONAL database, Dataflow Prime enabled
- **Prod**: Full multi-zone HA, large machines, deletion protection enabled

Each environment has its own:
- `terraform/environments/{env}/terraform.tfvars` - Environment-specific values
- `terraform/environments/{env}/backend.tf` - Separate GCS state bucket
- Dedicated GCP project (update project_id in tfvars)

### Terraform Module Structure

Infrastructure is split into 5 reusable modules:

1. **networking** (`terraform/modules/networking/`)
   - VPC with custom subnets and secondary ranges for GKE pods/services
   - Cloud NAT for private node outbound connectivity
   - Cloud Router for dynamic routing

2. **gke** (`terraform/modules/gke/`)
   - Regional GKE cluster with private nodes (no public IPs)
   - Three dedicated node pools with taints/tolerations:
     - `airflow-pool`: Tainted with `workload=airflow:NO_SCHEDULE`
     - `api-pool`: Fast SSD storage for low latency
     - `monitoring-pool`: Cost-optimized e2-medium nodes
   - Workload Identity enabled for pod-to-GCP authentication
   - Auto-scaling and auto-repair on all pools

3. **dataflow** (`terraform/modules/dataflow/`)
   - Service account with roles: dataflow.worker, bigquery.dataEditor, storage.objectAdmin
   - GCS buckets for temp files and templates
   - BigQuery datasets for processed data

4. **databases** (`terraform/modules/databases/`)
   - Cloud SQL PostgreSQL 15 for Airflow metadata (HA in staging/prod)
   - Cloud Memorystore Redis for Airflow Celery backend
   - Private IP only, no public access

5. **monitoring** (`terraform/modules/monitoring/`)
   - Extensible module for custom monitoring resources

### Kubernetes Architecture

**Namespaces**: `airflow`, `apis`, `monitoring`

**Airflow Deployment** (`k8s/airflow/`):
- Uses official Helm chart with custom `values.yaml`
- KubernetesExecutor for dynamic task pod scheduling
- Cloud SQL Proxy sidecar for secure database access (connects via private IP)
- Git-sync configured for DAG synchronization from repository
- Node affinity ensures pods run only on `airflow-pool` nodes (matching taint)

**API Deployment** (`k8s/apis/`):
- FastAPI service with 3+ replicas
- HorizontalPodAutoscaler targets 70% CPU utilization
- LoadBalancer service type for external access
- Resource limits: 500m CPU, 512Mi memory per pod

**Monitoring Stack** (`k8s/monitoring/`):
- Prometheus/Grafana via kube-prometheus-stack Helm chart
- 30-day metric retention
- Pre-configured for cluster monitoring

### Data Pipeline Flow

**Daily ETL** (`airflow/dags/daily_etl.py`):
1. `validate_input_data` - Checks GCS bucket for raw data files
2. `transform_data` - Launches Dataflow job with template
3. `validate_output` - Verifies BigQuery table has new data
4. `send_notification` - Logs completion status

Dataflow parameters configured for private network:
- `ipConfiguration: WORKER_IP_PRIVATE`
- `usePublicIps: false`
- Uses VPC subnet created by networking module
- Service account from dataflow module

**Streaming Pipeline** (`airflow/dags/start_streaming.py`):
- Long-running Dataflow Streaming Engine job
- 60-second tumbling windows for aggregation
- Pub/Sub → Dataflow → BigQuery

### Service Account Strategy

- GKE node pools use default compute service account
- Workload Identity binds Kubernetes service accounts to GCP service accounts
- Dataflow has dedicated service account with minimal permissions
- Airflow uses Cloud SQL Proxy with Cloud SQL Client role

## Development Workflow

### Making Infrastructure Changes

1. **Modify Terraform**: Edit files in `terraform/modules/` or `terraform/environments/{env}/`
2. **Plan first**: Always run `terraform plan` or `./scripts/plan-all-envs.sh`
3. **Test in dev**: Deploy to dev environment first
4. **Update backend references**: If modifying state buckets, update `backend.tf`
5. **Staging validation**: Deploy to staging for production-like testing
6. **Production deployment**: Use `./scripts/deploy-env.sh prod` with explicit confirmation

### Adding New Airflow DAGs

1. **Create DAG**: Add Python file to `airflow/dags/`
2. **Use proper imports**: Import from `airflow.providers.google.cloud` for GCP operators
3. **Configure for private networking**: Set `dataflow_default_options` with private IP config
4. **Test parameters**: Use template variables like `{{ ds }}` for execution date
5. **Sync to cluster**: Either push to git (if git-sync enabled) or `kubectl cp` for testing

### Modifying APIs

1. **Update code**: Edit `api/main.py` or add new endpoints
2. **Update Pydantic models**: Define request/response schemas
3. **Build image**: Use semantic versioning for tags (v1.0.0, v1.1.0)
4. **Update deployment**: Change image reference in `k8s/apis/fastapi-deployment.yaml`
5. **Apply changes**: `kubectl apply -f k8s/apis/fastapi-deployment.yaml`

### Environment Configuration Updates

When updating environment-specific values:
- Modify `terraform/environments/{env}/terraform.tfvars`
- Common changes: node pool sizes, machine types, database tiers
- Run `terraform plan` to verify changes before applying
- Scale parameters: `{service}_min_nodes`, `{service}_max_nodes`, `{service}_node_count`

## Key Configuration Files

- `terraform/environments/{env}/terraform.tfvars` - Environment values (project_id, region, node sizes)
- `k8s/airflow/values.yaml` - Airflow Helm configuration (executor, git-sync, connections)
- `k8s/airflow/cloudsql-proxy.yaml` - Database proxy deployment (update connection name)
- `.github/workflows/terraform-deploy.yml` - Multi-environment CI/CD
- `scripts/deploy-env.sh` - Handles production confirmation and colored output

## Important Notes

### Terraform State Management

- State stored in GCS buckets: `gs://terraform-state-dataplatform-{env}`
- Versioning enabled on all state buckets
- State is locked during operations to prevent concurrent modifications
- If locked: `terraform force-unlock <LOCK_ID>`

### GKE Private Cluster Configuration

- All nodes use private IPs only (no public IPs)
- Master endpoint is public but authorized networks control access
- Cloud NAT provides outbound internet for pulling images
- Use Cloud SQL Proxy for database connections (never direct connections)

### Dataflow Networking Requirements

- Must specify VPC network and subnet in job parameters
- Use `ipConfiguration: WORKER_IP_PRIVATE` and `usePublicIps: false`
- Service account needs `compute.networkUser` role on subnet
- Temp location must be GCS bucket in same region

### Node Pool Taints and Tolerations

The `airflow-pool` has taint `workload=airflow:NO_SCHEDULE`. When deploying workloads to this pool:
```yaml
tolerations:
- key: "workload"
  operator: "Equal"
  value: "airflow"
  effect: "NoSchedule"
nodeSelector:
  workload: "airflow"
```

### Cost Optimization

- Dev uses ZONAL database and single-zone cluster to minimize costs
- Staging/Prod use REGIONAL for HA but cost is higher
- Enable node autoscaling: nodes scale down to min during low usage
- Dataflow jobs only incur costs when running (use FlexRS for batch jobs)
- Set lifecycle policies on GCS buckets to archive old data

## Troubleshooting

### "Can't connect to GKE cluster"
Run: `gcloud container clusters get-credentials dataplatform-{env}-gke --region us-central1 --project {PROJECT_ID}`

### "Airflow can't connect to database"
Check Cloud SQL Proxy: `kubectl logs -n airflow deployment/cloudsql-proxy`
Verify connection name in `k8s/airflow/cloudsql-proxy.yaml` matches `terraform output cloudsql_connection_name`

### "Dataflow job fails immediately"
Check service account has required roles: `dataflow.worker`, `compute.networkUser`, `storage.objectAdmin`
Verify network/subnet names match VPC created by Terraform

### "Pods pending on wrong nodes"
Check tolerations match node pool taints
Verify nodeSelector label matches node pool labels

### "Terraform state locked"
Another operation is in progress or crashed. Unlock: `terraform force-unlock <LOCK_ID>`
Find LOCK_ID in error message

## References

- Terraform GCP Provider: https://registry.terraform.io/providers/hashicorp/google/latest/docs
- Airflow Helm Chart: https://airflow.apache.org/docs/helm-chart/stable/index.html
- GKE Best Practices: https://cloud.google.com/kubernetes-engine/docs/best-practices
- Dataflow Templates: https://cloud.google.com/dataflow/docs/guides/templates/overview
