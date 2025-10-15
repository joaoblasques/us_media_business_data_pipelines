#!/bin/bash
set -e

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <environment>"
    echo "  environment: dev, staging, or prod"
    exit 1
fi

ENV=$1
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TERRAFORM_DIR="$(dirname "$SCRIPT_DIR")/terraform"

# Validate environment
if [[ ! "$ENV" =~ ^(dev|staging|prod)$ ]]; then
    echo "Error: Invalid environment '$ENV'"
    echo "Must be: dev, staging, or prod"
    exit 1
fi

# Set color based on environment
case $ENV in
    dev)     COLOR="34" ;;  # Blue
    staging) COLOR="33" ;;  # Yellow
    prod)    COLOR="31" ;;  # Red
esac

echo -e "\033[1;${COLOR}m======================================"
echo "Deploying to ${ENV^^} Environment"
echo "======================================\033[0m"
echo

cd "$TERRAFORM_DIR/environments/$ENV"

# Confirmation for prod
if [ "$ENV" = "prod" ]; then
    echo -e "\033[1;31m⚠️  WARNING: You are about to deploy to PRODUCTION\033[0m"
    read -p "Type 'PRODUCTION' to confirm: " CONFIRM
    if [ "$CONFIRM" != "PRODUCTION" ]; then
        echo "Deployment cancelled"
        exit 1
    fi
fi

# Run plan
echo -e "\n\033[1m→ Running Terraform Plan...\033[0m"
terraform plan -out="${ENV}.tfplan"

# Show summary
echo -e "\n\033[1m→ Plan Summary\033[0m"
terraform show -no-color "${ENV}.tfplan" | grep -E "Plan:|No changes"

# Confirm apply
echo
read -p "Apply this plan? (yes/no): " APPLY
if [ "$APPLY" != "yes" ]; then
    echo "Deployment cancelled"
    exit 0
fi

# Apply
echo -e "\n\033[1m→ Applying changes...\033[0m"
terraform apply "${ENV}.tfplan"

# Clean up plan file
rm "${ENV}.tfplan"

echo -e "\n\033[1;32m======================================"
echo "✓ ${ENV^^} Deployment Complete"
echo "======================================\033[0m"

# Show outputs
echo -e "\n\033[1m→ Key Outputs:\033[0m"
terraform output -json | jq -r 'to_entries[] | "\(.key): \(.value.value)"'
