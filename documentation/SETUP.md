# Setup Guide

Complete guide to setting up the US Media Business Data Pipelines project from scratch.

## Prerequisites Installation

### 1. Install Required Tools

#### macOS
```bash
# Install Homebrew if not already installed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install tools
brew install google-cloud-sdk terraform kubectl helm jq
```

#### Linux
```bash
# Google Cloud SDK
curl https://sdk.cloud.google.com | bash
exec -l $SHELL

# Terraform
wget https://releases.hashicorp.com/terraform/1.6.0/terraform_1.6.0_linux_amd64.zip
unzip terraform_1.6.0_linux_amd64.zip
sudo mv terraform /usr/local/bin/

# kubectl
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl

# Helm
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
```

### 2. Configure GCP

```bash
# Login to GCP
gcloud auth login
gcloud auth application-default login

# Set default project (replace with your project)
gcloud config set project your-company-dataplatform-dev

# Enable required APIs
gcloud services enable \
  compute.googleapis.com \
  container.googleapis.com \
  dataflow.googleapis.com \
  bigquery.googleapis.com \
  sqladmin.googleapis.com \
  redis.googleapis.com \
  cloudresourcemanager.googleapis.com \
  servicenetworking.googleapis.com
```

### 3. Create GCS Buckets for Terraform State

```bash
# Dev
gsutil mb -l us-central1 gs://terraform-state-dataplatform-dev
gsutil versioning set on gs://terraform-state-dataplatform-dev

# Staging
gsutil mb -l us-central1 gs://terraform-state-dataplatform-staging
gsutil versioning set on gs://terraform-state-dataplatform-staging

# Prod
gsutil mb -l us-central1 gs://terraform-state-dataplatform-prod
gsutil versioning set on gs://terraform-state-dataplatform-prod
```

## Project Setup

### 1. Clone and Configure

```bash
cd ~/Dev/Data_Engineering/us_media_business_data_pipelines

# Make scripts executable
chmod +x scripts/*.sh
```

### 2. Update Configuration Files

Update the following files with your specific values:

#### `terraform/environments/dev/terraform.tfvars`
```hcl
project_id = "your-actual-project-id-dev"
# Update other values as needed
```

#### `terraform/environments/staging/terraform.tfvars`
```hcl
project_id = "your-actual-project-id-staging"
# Update other values as needed
```

#### `terraform/environments/prod/terraform.tfvars`
```hcl
project_id = "your-actual-project-id-prod"
# Update other values as needed
```

#### `k8s/airflow/values.yaml`
```yaml
# Update project references
worker_container_repository: gcr.io/YOUR-PROJECT/airflow-worker
# Update git repo
repo: https://github.com/YOUR-ORG/airflow-dags.git
# Update service account
iam.gke.io/gcp-service-account: airflow@YOUR-PROJECT.iam.gserviceaccount.com
```

### 3. Initialize Terraform

```bash
# Initialize all environments at once
./scripts/init-all-envs.sh

# Or initialize individually
cd terraform/environments/dev
terraform init
```

### 4. Plan Infrastructure

```bash
# Plan all environments
./scripts/plan-all-envs.sh

# Review the plans carefully before applying
```

### 5. Deploy Dev Environment

```bash
# Deploy infrastructure
./scripts/deploy-env.sh dev

# Wait for completion (5-10 minutes for GKE cluster)
```

### 6. Configure kubectl

```bash
# Get cluster credentials
gcloud container clusters get-credentials dataplatform-dev-gke \
  --region us-central1 \
  --project your-project-dev

# Verify connection
kubectl get nodes
```

### 7. Create Namespaces

```bash
kubectl apply -f k8s/base/namespaces.yaml

# Verify
kubectl get namespaces
```

### 8. Deploy Cloud SQL Proxy

```bash
# Update k8s/airflow/cloudsql-proxy.yaml with your connection name
# Find it with: terraform output -raw cloudsql_connection_name

kubectl apply -f k8s/airflow/cloudsql-proxy.yaml

# Verify
kubectl get pods -n airflow
```

### 9. Deploy Airflow

```bash
# Add Helm repo
helm repo add apache-airflow https://airflow.apache.org
helm repo update

# Create secrets for Airflow
kubectl create secret generic airflow-db-password \
  --from-literal=password=your-db-password \
  -n airflow

# Install Airflow
helm install airflow apache-airflow/airflow \
  --namespace airflow \
  --values k8s/airflow/values.yaml \
  --set data.metadataConnection.pass=your-db-password \
  --wait \
  --timeout 10m

# Check status
kubectl get pods -n airflow
helm status airflow -n airflow
```

### 10. Access Airflow UI

```bash
# Port forward
kubectl port-forward svc/airflow-webserver 8080:8080 -n airflow

# Access at http://localhost:8080
# Default credentials: admin / admin
```

### 11. Deploy FastAPI

```bash
# Build Docker image
cd api
docker build -t gcr.io/your-project-dev/ml-api:v1.0.0 .

# Push to GCR
docker push gcr.io/your-project-dev/ml-api:v1.0.0

# Update image in k8s/apis/fastapi-deployment.yaml
# Then deploy
kubectl apply -f k8s/apis/fastapi-deployment.yaml

# Check status
kubectl get pods -n apis
kubectl get svc -n apis
```

### 12. Deploy Monitoring

```bash
# Add Helm repo
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

# Install Prometheus & Grafana
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --values k8s/monitoring/prometheus-values.yaml \
  --wait

# Access Grafana
kubectl port-forward svc/prometheus-grafana 3000:80 -n monitoring
# Visit http://localhost:3000
# Username: admin, Password: (from values.yaml)
```

## Verification

### Check All Components

```bash
# Check all pods
kubectl get pods --all-namespaces

# Check services
kubectl get svc --all-namespaces

# Check Terraform outputs
cd terraform/environments/dev
terraform output
```

### Test API

```bash
# Get external IP
kubectl get svc ml-api -n apis

# Test health endpoint
curl http://<EXTERNAL-IP>/health

# Test prediction endpoint
curl -X POST http://<EXTERNAL-IP>/predict \
  -H "Content-Type: application/json" \
  -d '{
    "features": {"feature1": 1.0, "feature2": 2.0},
    "model_name": "default"
  }'
```

### Test Dataflow

Create a test DAG or trigger an existing one:
```bash
# List DAGs
kubectl exec -it -n airflow deployment/airflow-scheduler -- airflow dags list

# Trigger a DAG
kubectl exec -it -n airflow deployment/airflow-scheduler -- \
  airflow dags trigger daily_etl_pipeline
```

## Staging and Production

Once dev is working:

### Deploy Staging

```bash
./scripts/deploy-env.sh staging

# Configure kubectl for staging
gcloud container clusters get-credentials dataplatform-staging-gke \
  --region us-central1 \
  --project your-project-staging

# Repeat steps 7-12 for staging environment
```

### Deploy Production

```bash
# THIS REQUIRES EXTRA CONFIRMATION
./scripts/deploy-env.sh prod

# Configure kubectl for prod
gcloud container clusters get-credentials dataplatform-prod-gke \
  --region us-central1 \
  --project your-project-prod

# Repeat steps 7-12 for production environment
```

## Setting up CI/CD

### GitHub Secrets

Add these secrets to your GitHub repository (Settings > Secrets and variables > Actions):

```bash
# Create service accounts for each environment
gcloud iam service-accounts create github-actions-dev \
  --project=your-project-dev

gcloud iam service-accounts create github-actions-staging \
  --project=your-project-staging

gcloud iam service-accounts create github-actions-prod \
  --project=your-project-prod

# Grant necessary roles (adjust as needed)
gcloud projects add-iam-policy-binding your-project-dev \
  --member="serviceAccount:github-actions-dev@your-project-dev.iam.gserviceaccount.com" \
  --role="roles/editor"

# Create and download keys
gcloud iam service-accounts keys create gcp-key-dev.json \
  --iam-account=github-actions-dev@your-project-dev.iam.gserviceaccount.com

# Add to GitHub as GCP_SA_KEY_DEV (paste JSON content)
# Repeat for staging and prod
```

### GitHub Repository Settings

1. Go to Settings > Secrets and variables > Actions
2. Add secrets:
   - `GCP_SA_KEY_DEV`: Contents of gcp-key-dev.json
   - `GCP_SA_KEY_STAGING`: Contents of gcp-key-staging.json
   - `GCP_SA_KEY_PROD`: Contents of gcp-key-prod.json

### Test CI/CD

```bash
# Make a change and push
git add .
git commit -m "Test CI/CD"
git push origin develop

# Check Actions tab in GitHub to see workflow run
```

## Troubleshooting

### Common Issues

#### Terraform State Lock
```bash
cd terraform/environments/dev
terraform force-unlock <LOCK_ID>
```

#### GKE Connection Refused
```bash
gcloud container clusters get-credentials dataplatform-dev-gke \
  --region us-central1 \
  --project your-project-dev
```

#### Airflow Can't Connect to Database
```bash
# Check Cloud SQL Proxy
kubectl logs -n airflow deployment/cloudsql-proxy

# Verify connection
kubectl exec -it -n airflow deployment/cloudsql-proxy -- \
  nc -zv localhost 5432
```

#### Dataflow Job Fails
```bash
# Check service account permissions
gcloud projects get-iam-policy your-project-dev \
  --flatten="bindings[].members" \
  --filter="bindings.members:serviceAccount:dataflow@*"

# View Dataflow job logs in GCP Console
```

## Next Steps

1. **Customize DAGs**: Add your actual data pipelines in `airflow/dags/`
2. **Update API**: Implement your ML models in `api/main.py`
3. **Configure Monitoring**: Set up alerts in Prometheus/Grafana
4. **Security Hardening**: 
   - Move secrets to Secret Manager
   - Configure VPC Service Controls
   - Enable Binary Authorization
5. **Cost Optimization**:
   - Set up budget alerts
   - Review resource sizing
   - Enable committed use discounts

## Support

- **Documentation**: See README.md
- **Issues**: Create GitHub issue
- **Emergency**: Contact DevOps team

## Cleanup (Dev Environment Only)

To destroy the dev environment:
```bash
cd terraform/environments/dev
terraform destroy

# Confirm by typing: yes
```

**WARNING: Never run destroy on staging or prod without explicit approval!**
