# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "5"
# ///
# DBTITLE 1,Drilling Surveillance - Deployment Guide
# MAGIC %md
# MAGIC # Drilling Surveillance - Asset Bundle Deployment Guide
# MAGIC
# MAGIC This notebook provides step-by-step instructions to validate and deploy the Drilling Surveillance project using Databricks Asset Bundles.
# MAGIC
# MAGIC ## Overview
# MAGIC
# MAGIC The bundle includes:
# MAGIC - **Job**: `drilling_surveillance_job` - Runs the main_notebook for data quality checks
# MAGIC - **Source Code**: Python modules and notebooks in the `src/` directory
# MAGIC - **Configuration**: Environment-specific configs in `config/` directory
# MAGIC - **Targets**: dev, stg, and prod environments
# MAGIC
# MAGIC ## Prerequisites
# MAGIC
# MAGIC 1. Databricks CLI installed and configured
# MAGIC 2. Proper authentication set up (using Databricks profile or environment variables)
# MAGIC 3. Permissions to deploy resources in the workspace

# COMMAND ----------

# DBTITLE 1,Step 1: Install/Update Databricks CLI
# MAGIC %undefined
# MAGIC # The new Databricks CLI is auto-installed in Databricks notebooks
# MAGIC # It supports Asset Bundles (version 0.200.0+)
# MAGIC
# MAGIC # Verify installation
# MAGIC databricks version

# COMMAND ----------

# DBTITLE 1,Step 2: Navigate to Bundle Directory
# MAGIC %undefined
# MAGIC # Change to the bundle root directory (where databricks.yml is located)
# MAGIC cd /Workspace/Users/girija.zirange@bizmetric.com/Drilling_surviellance
# MAGIC
# MAGIC # List files to confirm you're in the right place
# MAGIC ls -la

# COMMAND ----------

# DBTITLE 1,Step 3: Validate the Bundle Configuration
# MAGIC %undefined
# MAGIC # Validate the bundle for the dev environment (default)
# MAGIC cd /Workspace/Users/girija.zirange@bizmetric.com/Drilling_surviellance
# MAGIC databricks bundle validate --target dev

# COMMAND ----------

# DBTITLE 1,Step 4: Preview Deployment (Optional)
# MAGIC %md
# MAGIC ## Preview Changes
# MAGIC
# MAGIC Before deploying, you can preview what resources will be created or updated:

# COMMAND ----------

# DBTITLE 1,Preview deployment
# MAGIC %undefined
# MAGIC # Preview deployment to dev
# MAGIC cd /Workspace/Users/girija.zirange@bizmetric.com/Drilling_surviellance
# MAGIC databricks bundle deploy --target dev --dry-run

# COMMAND ----------

# DBTITLE 1,Step 5: Deploy to Dev Environment
# MAGIC %undefined
# MAGIC # Deploy to dev environment
# MAGIC cd /Workspace/Users/girija.zirange@bizmetric.com/Drilling_surviellance
# MAGIC databricks bundle deploy --target dev

# COMMAND ----------

# DBTITLE 1,Step 6: Deploy to Other Environments
# MAGIC %md
# MAGIC ## Deploy to Staging or Production
# MAGIC
# MAGIC After testing in dev, deploy to other environments:

# COMMAND ----------

# DBTITLE 1,Deploy to staging
# MAGIC %undefined
# MAGIC # Validate staging configuration
# MAGIC cd /Workspace/Users/girija.zirange@bizmetric.com/Drilling_surviellance
# MAGIC databricks bundle validate --target stg
# MAGIC
# MAGIC # Deploy to staging
# MAGIC databricks bundle deploy --target stg

# COMMAND ----------

# DBTITLE 1,Deploy to production
# MAGIC %undefined
# MAGIC # Validate production configuration
# MAGIC cd /Workspace/Users/girija.zirange@bizmetric.com/Drilling_surviellance
# MAGIC databricks bundle validate --target prod
# MAGIC
# MAGIC # Deploy to production
# MAGIC databricks bundle deploy --target prod

# COMMAND ----------

# DBTITLE 1,Step 7: Run the Job
# MAGIC %undefined
# MAGIC # Run the job immediately after deployment
# MAGIC cd /Workspace/Users/girija.zirange@bizmetric.com/Drilling_surviellance
# MAGIC databricks bundle run drilling_surveillance_job --target dev
# MAGIC
# MAGIC # Or run for other environments
# MAGIC # databricks bundle run drilling_surveillance_job --target stg
# MAGIC # databricks bundle run drilling_surveillance_job --target prod

# COMMAND ----------

# DBTITLE 1,Troubleshooting
# MAGIC %md
# MAGIC ## Common Issues
# MAGIC
# MAGIC ### 1. Authentication Errors
# MAGIC Ensure you're authenticated with Databricks:
# MAGIC ```bash
# MAGIC databricks configure --token
# MAGIC ```
# MAGIC
# MAGIC ### 2. Permission Errors
# MAGIC Verify you have the necessary permissions:
# MAGIC - Workspace access
# MAGIC - Job creation permissions
# MAGIC - Unity Catalog access (if using catalogs)
# MAGIC
# MAGIC ### 3. Path Issues
# MAGIC Make sure all file paths in `databricks.yml` are relative to the bundle root.
# MAGIC
# MAGIC ### 4. Validation Failures
# MAGIC Check the error message and verify:
# MAGIC - YAML syntax is correct
# MAGIC - All referenced files exist
# MAGIC - Variable substitutions are valid
# MAGIC
# MAGIC ## Useful Commands
# MAGIC
# MAGIC ```bash
# MAGIC # Show bundle summary
# MAGIC databricks bundle summary --target dev
# MAGIC
# MAGIC # Destroy deployed resources (careful!)
# MAGIC databricks bundle destroy --target dev
# MAGIC
# MAGIC # View deployed job in workspace
# MAGIC databricks jobs list | grep drilling_surveillance
# MAGIC ```

# COMMAND ----------

