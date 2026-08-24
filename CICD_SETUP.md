# CI/CD Setup Guide for Drilling Surveillance Project

This guide explains how to set up automated deployment of your Databricks Asset Bundle using GitHub Actions.

## Overview

The CI/CD pipeline consists of two workflows:

1. **CI Workflow** (`.github/workflows/ci.yml`)
   - Triggers on pull requests to `main` or `develop` branches
   - Validates bundle configuration for all targets (dev, stg, prod)
   - Generates bundle summary artifacts

2. **CD Workflow** (`.github/workflows/cd.yml`)
   - Triggers on push to `main` (deploys to prod) or `develop` (deploys to stg)
   - Can be manually triggered via GitHub UI for any target
   - Validates and deploys the bundle to the target environment

## Prerequisites

1. GitHub repository with this code
2. Databricks workspace
3. Databricks personal access token or service principal token

## Setup Instructions

### Step 1: Create Databricks Access Token

#### Option A: Personal Access Token (PAT)

1. Log into your Databricks workspace
2. Click your username in the top-right corner
3. Select **User Settings**
4. Go to **Developer** → **Access tokens**
5. Click **Generate new token**
6. Give it a descriptive name (e.g., "GitHub Actions CI/CD")
7. Set an expiration date (recommended: 90 days)
8. Click **Generate**
9. **Copy the token immediately** (you won't see it again)

#### Option B: Service Principal (Recommended for Production)

1. In Databricks workspace, go to **Settings** → **Identity and access**
2. Click **Service principals** tab
3. Click **Add service principal**
4. Name it (e.g., "github-actions-deployment")
5. Grant necessary workspace permissions
6. Go to the service principal's page
7. Click **Generate token**
8. Copy the token

### Step 2: Configure GitHub Secrets

1. Go to your GitHub repository
2. Click **Settings** → **Secrets and variables** → **Actions**
3. Click **New repository secret**
4. Add the following secrets:

   **Required Secrets:**
   
   | Secret Name | Description | Example |
   |-------------|-------------|----------|
   | `DATABRICKS_HOST` | Your Databricks workspace URL | `https://dbc-abc123-def.cloud.databricks.com` |
   | `DATABRICKS_TOKEN` | Access token from Step 1 | `dapi123abc...` |

### Step 3: Set Up Repository Branches

Create the following branch structure:

```bash
# Create develop branch if it doesn't exist
git checkout -b develop
git push origin develop

# Main branch should already exist
git checkout main
```

**Branch Strategy:**
- `main` → Deploys to **production** (`prod` target)
- `develop` → Deploys to **staging** (`stg` target)
- Feature branches → Triggers validation only

### Step 4: Enable GitHub Actions

1. Go to your repository on GitHub
2. Click **Actions** tab
3. If actions are disabled, click **Enable Actions**
4. You should see two workflows listed:
   - "CI - Bundle Validation"
   - "CD - Deploy Bundle"

### Step 5: Protect Important Branches (Optional but Recommended)

1. Go to **Settings** → **Branches**
2. Add branch protection rules for `main` and `develop`:
   - Require pull request reviews before merging
   - Require status checks to pass before merging
   - Select "CI - Bundle Validation" as a required check

## Usage

### Automatic Deployments

**Deploy to Staging:**
```bash
git checkout develop
# Make your changes
git add .
git commit -m "Your changes"
git push origin develop
# Automatically deploys to staging environment
```

**Deploy to Production:**
```bash
# Merge develop into main via pull request
git checkout main
git merge develop
git push origin main
# Automatically deploys to production environment
```

### Manual Deployments

1. Go to **Actions** tab in GitHub
2. Click **CD - Deploy Bundle** workflow
3. Click **Run workflow** button
4. Select branch and target environment (dev/stg/prod)
5. Click **Run workflow**

### Pull Request Workflow

1. Create a feature branch:
   ```bash
   git checkout -b feature/my-feature
   ```

2. Make your changes and push:
   ```bash
   git add .
   git commit -m "Add new feature"
   git push origin feature/my-feature
   ```

3. Create a pull request to `develop` or `main`
4. CI workflow automatically runs validation
5. Review the validation results
6. Once approved, merge the PR
7. CD workflow automatically deploys

## Monitoring Deployments

### View Workflow Runs

1. Go to **Actions** tab
2. Click on a workflow run to see details
3. View logs for each step
4. Download artifacts (bundle summaries)

### Check Deployment Status

Each deployment step outputs:
- ✅ Validation results
- 📦 Bundle deployment status
- 📊 Bundle summary
- ✉️ Notification status

## Troubleshooting

### Common Issues

#### 1. Authentication Failed

**Error:** `Error: Authentication failed`

**Solution:**
- Verify `DATABRICKS_HOST` is correct (should start with `https://`)
- Verify `DATABRICKS_TOKEN` is valid and not expired
- Check token has necessary permissions

#### 2. Bundle Validation Failed

**Error:** `Error: bundle validation failed`

**Solution:**
- Review the validation error in the workflow logs
- Test locally: `databricks bundle validate --strict --target <target>`
- Fix YAML syntax or configuration issues
- Push the fix and retry

#### 3. Deployment Failed

**Error:** `Error: bundle deploy failed`

**Solution:**
- Check if resources already exist with conflicting names
- Verify workspace permissions
- Check Unity Catalog access (catalog/schema permissions)
- Review the deployment logs for specific error messages

#### 4. Path Not Found

**Error:** `databricks.yml not found`

**Solution:**
- Ensure `databricks.yml` is in the repository root
- Check that all referenced files exist
- Verify paths in `databricks.yml` are correct

### Local Testing

Before pushing, test locally:

```bash
# Validate all targets
databricks bundle validate --strict --target dev
databricks bundle validate --strict --target stg
databricks bundle validate --strict --target prod

# Deploy to dev for testing
databricks bundle deploy --target dev
```

## Security Best Practices

1. **Use Service Principal for Production**
   - More secure than personal tokens
   - Doesn't expire when users leave
   - Better audit trail

2. **Rotate Tokens Regularly**
   - Set expiration dates
   - Update GitHub secrets before expiration
   - Document token rotation process

3. **Limit Token Permissions**
   - Grant only necessary workspace permissions
   - Use separate tokens for different environments if needed

4. **Branch Protection**
   - Require PR reviews for main/develop branches
   - Require CI validation to pass
   - Prevent direct pushes to protected branches

5. **Audit Logs**
   - Regularly review GitHub Actions logs
   - Monitor Databricks audit logs
   - Track who triggered manual deployments

## Advanced Configuration

### Environment-Specific Tokens

For better security, use different tokens per environment:

1. Create secrets: `DATABRICKS_TOKEN_DEV`, `DATABRICKS_TOKEN_STG`, `DATABRICKS_TOKEN_PROD`
2. Modify workflow to select token based on target

### Deployment Notifications

Add Slack/Email notifications:

```yaml
- name: Notify Slack
  uses: slackapi/slack-github-action@v1
  with:
    webhook-url: ${{ secrets.SLACK_WEBHOOK_URL }}
    payload: |
      {
        "text": "Deployment to ${{ steps.target.outputs.target }} completed"
      }
```

### Deployment Approvals

For production deployments, require manual approval:

```yaml
deployment:
  name: production
  environment:
    name: production
    url: https://your-databricks-workspace.cloud.databricks.com
```

Then configure environment protection rules in GitHub.

## Next Steps

1. ✅ Complete the setup steps above
2. ✅ Test with a small change to verify CI/CD works
3. ✅ Set up branch protection rules
4. ✅ Document your deployment process for team members
5. ✅ Consider adding deployment approvals for production

## Support

For issues:
1. Check workflow logs in GitHub Actions
2. Review this troubleshooting guide
3. Test deployments locally first
4. Consult [Databricks CI/CD Documentation](https://docs.databricks.com/dev-tools/bundles/ci-cd.html)