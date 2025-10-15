#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TERRAFORM_DIR="$(dirname "$SCRIPT_DIR")/terraform"

ENVIRONMENTS=("dev" "staging" "prod")
COLORS=("34" "33" "31")  # Blue, Yellow, Red

echo "======================================"
echo "Initializing All Terraform Environments"
echo "======================================"
echo

for i in "${!ENVIRONMENTS[@]}"; do
    ENV="${ENVIRONMENTS[$i]}"
    COLOR="${COLORS[$i]}"
    
    echo -e "\n\033[1;${COLOR}m→ Initializing ${ENV^^} environment\033[0m"
    echo "--------------------------------------"
    
    cd "$TERRAFORM_DIR/environments/$ENV"
    
    # Check if backend bucket exists
    BACKEND_BUCKET=$(grep 'bucket = ' backend.tf | sed 's/.*"\(.*\)".*/\1/')
    echo "Backend bucket: $BACKEND_BUCKET"
    
    if ! gsutil ls "gs://$BACKEND_BUCKET" &>/dev/null; then
        echo "⚠️  Backend bucket doesn't exist. Creating..."
        gsutil mb -l us-central1 "gs://$BACKEND_BUCKET"
        gsutil versioning set on "gs://$BACKEND_BUCKET"
        echo "✓ Bucket created with versioning enabled"
    fi
    
    # Initialize Terraform
    terraform init -upgrade
    
    echo -e "\033[1;32m✓ ${ENV^^} initialized successfully\033[0m"
done

echo -e "\n\033[1;32m======================================"
echo "✓ All environments initialized"
echo "======================================\033[0m"
