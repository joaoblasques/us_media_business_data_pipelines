#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TERRAFORM_DIR="$(dirname "$SCRIPT_DIR")/terraform"

echo "======================================"
echo "Environment Configuration Comparison"
echo "======================================"
echo

# Function to extract value from tfvars
get_value() {
    local file=$1
    local key=$2
    grep "^$key" "$file" | sed 's/.*= *"\?\([^"]*\)"\?.*/\1/' || echo "N/A"
}

KEYS=(
    "environment"
    "airflow_min_nodes"
    "airflow_max_nodes"
    "airflow_machine_type"
    "api_min_nodes"
    "api_max_nodes"
    "api_machine_type"
    "db_tier"
    "db_availability_type"
)

# Print header
printf "%-30s | %-15s | %-15s | %-15s\n" "Configuration" "DEV" "STAGING" "PROD"
printf "%-30s-+-%-15s-+-%-15s-+-%-15s\n" "------------------------------" "---------------" "---------------" "---------------"

# Print each configuration
for KEY in "${KEYS[@]}"; do
    DEV_VAL=$(get_value "$TERRAFORM_DIR/environments/dev/terraform.tfvars" "$KEY")
    STAGING_VAL=$(get_value "$TERRAFORM_DIR/environments/staging/terraform.tfvars" "$KEY")
    PROD_VAL=$(get_value "$TERRAFORM_DIR/environments/prod/terraform.tfvars" "$KEY")
    
    printf "%-30s | %-15s | %-15s | %-15s\n" "$KEY" "$DEV_VAL" "$STAGING_VAL" "$PROD_VAL"
done

echo
