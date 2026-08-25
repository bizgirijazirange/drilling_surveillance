# Drilling Surveillance Project

This project implements data quality monitoring and surveillance for drilling operations using Databricks.

## Project Structure

```
Drilling_surviellance/
├── databricks.yml          # Asset bundle configuration
├── README.md              # This file
├── deployment_guide       # Notebook with deployment instructions
├── src/                   # Source code
│   ├── main_notebook      # Main notebook for DQ checks
│   ├── config_loader.py   # Configuration loader module
│   └── dq_checks.py       # Data quality check functions
├── config/                # Environment configurations
│   ├── dev.yml           # Development environment config
│   ├── stg.yml           # Staging environment config
│   └── prod.yml          # Production environment config
└── tests/                 # Test files
```

## Asset Bundle Overview

This project uses **Databricks Declarative Automation Bundles** to manage and deploy resources across environments.

### Resources

* **Job**: `drilling_surveillance_job` - Scheduled hourly job that runs data quality checks
  * Task: `bronze_dq_checks` - Executes the main_notebook

### Targets (Environments)

* **dev** (default): Development environment
  * Catalog: `dev`
  * Job paused by default
  * Mode: development

* **stg**: Staging environment
  * Catalog: `staging`
  * Job paused by default
  * Mode: development

* **prod**: Production environment
  * Catalog: `main`
  * Job runs hourly (automatically unpaused)
  * Mode: production
  * Run as: girija.zirange@bizmetric.com

## Quick Start

### Prerequisites

1. **Databricks CLI** (v0.200.0+)
   ```bash
   pip install --upgrade databricks-cli
   ```

2. **Authentication**
   ```bash
   databricks configure --token
   ```

### Deployment Commands

```bash
# Navigate to project directory
cd /Workspace/Users/girija.zirange@bizmetric.com/Drilling_surviellance

# Validate configuration
databricks bundle validate

# Deploy to dev
databricks bundle deploy --target dev

# Run the job
databricks bundle run drilling_surveillance_job --target dev

# Deploy to production
databricks bundle validate --target prod
databricks bundle deploy --target prod
```

### Detailed Instructions

For complete deployment instructions with troubleshooting, see the [deployment_guide](./deployment_guide) notebook.

## Environment Variables

The bundle uses the following variables (can be customized per target):

* `catalog`: Unity Catalog name (default: `main`)
* `schema`: Schema name for tables (default: `drilling_surveillance`)

## Configuration Files

* **databricks.yml**: Main bundle configuration defining resources and targets
* **config/dev.yml**: Development-specific settings
* **config/stg.yml**: Staging-specific settings
* **config/prod.yml**: Production-specific settings

## Maintenance

### Update Job Configuration

Edit `databricks.yml` and redeploy:
```bash
databricks bundle deploy --target <environment>
```

### View Deployed Resources

```bash
# List deployed jobs
databricks jobs list | grep drilling_surveillance

# View bundle summary
databricks bundle summary --target dev
```

### Destroy Resources

```bash
# Remove all deployed resources for an environment
databricks bundle destroy --target dev
```

## Troubleshooting

### Common Issues

1. **Path not found**: Ensure you're running commands from the bundle root directory
2. **Authentication failed**: Run `databricks configure --token` to re-authenticate
3. **Permission denied**: Verify workspace permissions and Unity Catalog access
4. **Validation errors**: Check YAML syntax and variable references in `databricks.yml`

### Get Help

```bash
# View all bundle commands
databricks bundle --help

# View specific command help
databricks bundle deploy --help
```

## CI/CD Automation

This project includes automated deployment via GitHub Actions with separate workflows for staging and production. See [CICD_SETUP.md](./CICD_SETUP.md) for complete setup instructions.

**Workflows:**
* **CI:** Pull requests run unit tests + bundle validation
* **Staging:** Push to `develop` → auto-deploy to staging
* **Production:** Push to `main` → auto-deploy to production (with safety checks)

**Manual Deployments:**
* Staging: One-click deployment via GitHub Actions UI
* Production: Requires confirmation + mandatory reason for audit trail

## Learn More

* [Databricks Asset Bundles Documentation](https://docs.databricks.com/dev-tools/bundles/index.html)
* [Bundle Configuration Reference](https://docs.databricks.com/dev-tools/bundles/settings.html)
* [CI/CD with Asset Bundles](https://docs.databricks.com/dev-tools/bundles/ci-cd.html)