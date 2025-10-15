#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TERRAFORM_DIR="$(dirname "$SCRIPT_DIR")/terraform"

ENVIRONMENTS=("dev" "staging" "prod")
COLORS=("34" "33" "31")

echo "======================================"
echo "Running Terraform Plan for All Environments"
echo "======================================"
echo

for i in "${!ENVIRONMENTS[@]}"; do
    ENV="${ENVIRONMENTS[$i]}"
    COLOR="${COLORS[$i]}"
    
    echo -e "\n\033[1;${COLOR}m→ Planning ${ENV^^} environment\033[0m"
    echo "--------------------------------------"
    
    cd "$TERRAFORM_DIR/environments/$ENV"
    
    # Run plan and save to file
    terraform plan -out="${ENV}.tfplan"
    
    echo -e "\033[1;32m✓ ${ENV^^} plan saved to ${ENV}.tfplan\033[0m"
done

echo -e "\n\033[1;32m======================================"
echo "✓ All environment plans complete"
echo "======================================\033[0m"
echo
echo "To apply changes:"
echo "  cd terraform/environments/<env>"
echo "  terraform apply <env>.tfplan"
