# Quick Start Guide

Get your data pipeline infrastructure running in 15 minutes.

## Prerequisites

- GCP account with billing enabled
- `gcloud`, `terraform`, `kubectl`, `helm` installed
- GCP project created

## 5-Minute Setup

### 1. Authenticate

```bash
gcloud auth login
gcloud auth application-default login
gcloud config set project YOUR-PROJECT-ID
```

### 2. Enable APIs

```bash
gcloud services enable compute.googleapis.com container.googleapis.com \
  dataflow.googleapis.com bigquery.googleapis.com sqladmin.googleapis.com \
  redis.googleapis.com cloudresourcemanager.googleapis.com
```

### 3. Create State Bucket

```bash
gsutil mb -l us-central1 gs://terraform-state-dataplatform-dev
gsutil versioning set on gs://terraform-state-dataplatform-dev
```

### 4. Configure Project

```bash
cd ~/Dev/Data_Engineering/us_media_business_data_pipelines

# Update terraform.tfvars with your project ID
sed -i '' 's/your-company-dataplatform-dev/YOUR-PROJECT-ID/g' \
  terraform/environments/dev/terraform.tfvars

# Update backend.tf with your bucket name
sed -i '' 's/terraform-state-dataplatform-dev/YOUR-BUCKET-NAME/g' \
  terraform/environments/dev/backend.tf
```

### 5. Deploy Infrastructure

```bash
chmod +x scripts/*.sh
cd terraform/environments/dev
terraform init
terraform plan
terraform apply -auto-approve
```

⏱️ **Wait 8-10 minutes for GKE cluster to be ready**

### 6. Configure kubectl

```bash
gcloud container clusters get-credentials dataplatform-dev-gke \
  --region us-central1 \
  --project YOUR-PROJECT-ID

kubectl get nodes  # Verify connection
```

### 7. Deploy Airflow

```bash
cd ~/Dev/Data_Engineering/us_media_business_data_pipelines

# Create namespaces
kubectl apply -f k8s/base/namespaces.yaml

# Deploy Cloud SQL Proxy (update connection name first!)
kubectl apply -f k8s/airflow/cloudsql-proxy.yaml

# Install Airflow
helm repo add apache-airflow https://airflow.apache.org
helm repo update

helm install airflow apache-airflow/airflow \
  --namespace airflow \
  --values k8s/airflow/values.yaml \
  --set data.metadataConnection.pass=dev-password-change-me \
  --wait --timeout 10m
```

⏱️ **Wait 5 minutes for Airflow to initialize**

### 8. Access Airflow UI

```bash
kubectl port-forward svc/airflow-webserver 8080:8080 -n airflow
```

Open http://localhost:8080 (default: admin/admin)

## Verify Everything Works

```bash
# Check all pods are running
kubectl get pods --all-namespaces

# View Airflow DAGs
kubectl exec -n airflow deployment/airflow-scheduler -- airflow dags list

# Check Terraform outputs
cd terraform/environments/dev
terraform output
```

## Deploy Your First Pipeline

1. **Add a DAG**: Place your DAG in `airflow/dags/`
2. **Sync to Git**: If using git-sync (configured in values.yaml)
3. **Or copy directly**:
   ```bash
   kubectl cp your-dag.py airflow/airflow-scheduler-0:/opt/airflow/dags/
   ```
4. **Trigger it**: Via Airflow UI or CLI

## What You Have Now

✅ **GKE Cluster** with auto-scaling  
✅ **Airflow** for orchestration  
✅ **Dataflow** for data processing  
✅ **BigQuery** for analytics  
✅ **Cloud SQL** for metadata  
✅ **Monitoring** ready (Prometheus/Grafana)

## Next Steps

### Deploy FastAPI (Optional)

```bash
cd api
docker build -t gcr.io/YOUR-PROJECT/ml-api:v1 .
docker push gcr.io/YOUR-PROJECT/ml-api:v1

# Update image in k8s/apis/fastapi-deployment.yaml
kubectl apply -f k8s/apis/fastapi-deployment.yaml
```

### Deploy Monitoring (Optional)

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --values k8s/monitoring/prometheus-values.yaml
```

### Deploy Staging & Production

```bash
# After testing in dev, deploy to staging
./scripts/deploy-env.sh staging

# Then production
./scripts/deploy-env.sh prod  # Requires PRODUCTION confirmation
```

## Common Commands

```bash
# View logs
kubectl logs -n airflow deployment/airflow-scheduler -f

# Scale APIs
kubectl scale deployment/ml-api -n apis --replicas=5

# Compare environments
./scripts/compare-envs.sh

# Update infrastructure
cd terraform/environments/dev
terraform plan
terraform apply
```

## Troubleshooting

### Airflow Won't Start

```bash
# Check Cloud SQL Proxy
kubectl logs -n airflow deployment/cloudsql-proxy

# Check Airflow scheduler
kubectl logs -n airflow deployment/airflow-scheduler
```

### Can't Connect to GKE

```bash
gcloud container clusters get-credentials dataplatform-dev-gke \
  --region us-central1 \
  --project YOUR-PROJECT-ID
```

### Terraform State Lock

```bash
terraform force-unlock <LOCK-ID>
```

## Cost Estimate (Dev)

- **GKE**: ~$150-250/month
- **Cloud SQL**: ~$50-100/month
- **Dataflow**: Pay per use
- **Storage**: ~$10-20/month
- **Total**: ~$300-500/month (base + usage)

## Cleanup

⚠️ **Warning**: This destroys everything!

```bash
cd terraform/environments/dev
terraform destroy
# Type: yes
```

## Need Help?

- **Full Setup**: See [SETUP.md](SETUP.md)
- **Documentation**: See [README.md](README.md)
- **Architecture**: See [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)

---

🎉 **You're ready to build data pipelines!**
