# Unleash Live - Multi-Region AWS Infrastructure

This repository contains Infrastructure as Code (IaC) for deploying a multi-region, globally distributed compute stack with centralized authentication using Amazon Cognito.

## Architecture Overview

The infrastructure deploys identical compute stacks in two AWS regions (us-east-1 and eu-west-1) with centralized authentication in us-east-1:

- **Authentication Layer (us-east-1)**: Amazon Cognito User Pool for centralized authentication
- **Compute Layer (Both Regions)**:
  - API Gateway with Cognito JWT authorizer
  - Lambda functions for business logic
  - DynamoDB tables for data storage
  - ECS Fargate for containerized workloads
  - VPC with public subnets (cost-optimized, no NAT Gateway)

## Prerequisites

- AWS Account with appropriate permissions
- Terraform >= 1.0
- Python 3.11+
- AWS CLI configured with credentials
- boto3 and requests Python packages

## Project Structure

```
.
├── terraform/
│   ├── main.tf                    # Root module with multi-region providers
│   ├── outputs.tf                 # Output values
│   ├── modules/
│   │   ├── cognito/              # Cognito User Pool module
│   │   │   ├── main.tf
│   │   │   ├── variables.tf
│   │   │   └── outputs.tf
│   │   └── compute/              # Regional compute stack module
│   │       ├── main.tf
│   │       ├── variables.tf
│   │       └── outputs.tf
│   └── lambda/                   # Lambda function source code
│       ├── greeter.py
│       └── dispatcher.py
├── test/
│   └── test_deployment.py        # Automated integration tests
├── .github/
│   └── workflows/
│       └── deploy.yml            # CI/CD pipeline
└── README.md
```

## Multi-Region Provider Structure

The Terraform configuration uses provider aliases to manage resources across multiple regions:

```hcl
provider "aws" {
  region = "us-east-1"
  alias  = "us_east_1"
}

provider "aws" {
  region = "eu-west-1"
  alias  = "eu_west_1"
}
```

The Cognito module is deployed only in us-east-1, while the compute module is instantiated twice (once per region) using the respective provider aliases. This ensures:

- Centralized authentication with a single Cognito User Pool
- Identical compute stacks in both regions
- Low-latency access for global users

## Manual Deployment

### Step 1: Initialize Terraform

```bash
cd terraform
terraform init
```

### Step 2: Review the Plan

```bash
terraform plan
```

### Step 3: Apply the Infrastructure

```bash
terraform apply
```

Review the planned changes and type `yes` to confirm.

### Step 4: Note the Outputs

After successful deployment, Terraform will output:

- Cognito User Pool ID
- Cognito Client ID
- API endpoints for both regions
- Test user email

### Step 5: Set User Password

The test user is created with a temporary password. Set a permanent password:

```bash
aws cognito-idp admin-set-user-password \
  --user-pool-id <USER_POOL_ID> \
  --username <YOUR_USERNAME> \
  --password <YOUR_PASSWORD> \
  --permanent \
  --region us-east-1
```

## Running Tests

The automated test script authenticates with Cognito and tests both regional endpoints concurrently.

### Install Dependencies

```bash
pip install boto3 requests
```

### Run the Test Script

```bash
python3 test/test_deployment.py
```

The script will:

1. Authenticate with Cognito to retrieve a JWT token
2. Concurrently call `/greet` endpoints in both regions
3. Concurrently call `/dispatch` endpoints in both regions
4. Validate that responses match the requested regions
5. Display latency measurements for geographic performance comparison

## CI/CD Pipeline

The GitHub Actions workflow (`.github/workflows/deploy.yml`) automates the deployment process:

### Pipeline Stages

1. **Lint and Validate**
   - Runs `terraform fmt -check` to ensure code formatting
   - Validates Terraform configuration syntax

2. **Security Scan**
   - **tfsec**: Scans for security misconfigurations in Terraform code
   - **Checkov**: Performs static analysis for security and compliance

3. **Plan** (Pull Requests only)
   - Generates Terraform plan
   - Uploads plan as artifact for review

4. **Deploy** (Main branch only)
   - Applies Terraform changes automatically
   - Deploys to both regions

5. **Test** (Post-deployment)
   - Runs automated integration tests
   - Validates deployment success

### Required Secrets

Configure these secrets in your GitHub repository:

- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`

## API Endpoints

### /greet (GET)

- Writes a record to regional DynamoDB table
- Publishes verification message to SNS topic
- Returns 200 OK with region name

### /dispatch (GET)

- Triggers an ECS Fargate task
- Task publishes verification message to SNS topic
- Returns 200 OK with task ARN and region name

Both endpoints require JWT authentication via the `Authorization` header.

## Cost Optimization

- **No NAT Gateway**: Fargate tasks run in public subnets with public IPs
- **Pay-per-request DynamoDB**: No provisioned capacity
- **Fargate Spot** (optional): Can be configured for additional savings
- **Lambda**: Pay only for execution time

## Security Features

- JWT-based authentication via Cognito
- API Gateway authorizer validates tokens
- IAM roles follow least-privilege principle
- Security groups restrict network access
- Encrypted data at rest (DynamoDB)
- TLS in transit (API Gateway, Lambda)

## Cleanup

To destroy all resources:

```bash
cd terraform
terraform destroy
```

Type `yes` to confirm deletion of all resources.

## Troubleshooting

### Authentication Fails

- Ensure you've set a permanent password for the test user
- Verify the Cognito User Pool ID and Client ID are correct

### API Returns 401 Unauthorized

- Check that the JWT token is valid and not expired
- Ensure the `Authorization` header is properly formatted

### ECS Task Fails to Start

- Verify the security group allows outbound traffic
- Check ECS task logs in CloudWatch

### SNS Messages Not Received

- Confirm the SNS topic ARN is correct
- Verify IAM roles have `sns:Publish` permissions

## Architecture Decisions

### Why Cognito in us-east-1 Only?

Centralized authentication simplifies user management and reduces complexity. The JWT tokens are validated regionally, so authentication latency is minimal.

### Why Public Subnets for Fargate?

To avoid NAT Gateway costs (~$32/month per AZ), tasks run in public subnets with public IPs. This is suitable for tasks that need internet access.

### Why HTTP API Gateway?

HTTP APIs are more cost-effective and performant than REST APIs for simple use cases with JWT authorization.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests locally
5. Submit a pull request

## License

MIT License - See LICENSE file for details

## Contact

For questions or issues, please contact: andrzej.kom@yahoo.com

Repository: https://github.com/AndrzejKomarnicki/aws-assessment
