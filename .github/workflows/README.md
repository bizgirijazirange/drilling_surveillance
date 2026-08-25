# GitHub Actions Workflows

This directory contains the CI/CD workflows for the Drilling Surveillance project.

## Workflows Overview

### 1. CI - Pull Request Validation (`ci.yml`)

**Trigger:** Pull requests to `main` or `develop`

**Purpose:** Validate code changes before merging

**Steps:**
1. Run unit tests with pytest
2. Generate code coverage reports
3. Validate bundle for dev, stg, and prod environments
4. Upload artifacts (coverage reports, bundle summary)

**Required to pass:** Yes - PR cannot be merged if this fails

---

### 2. Deploy to Staging (`deploy-staging.yml`)

**Trigger:** 
- Automatic: Push to `develop` branch
- Manual: Via GitHub Actions UI

**Purpose:** Deploy to staging environment for testing

**Steps:**
1. Validate bundle for staging
2. Deploy to staging environment
3. Generate deployment summary
4. Report deployment status

**Environment:** `staging` (stg target)

**Branch:** `develop` → `staging`

---

### 3. Deploy to Production (`deploy-production.yml`)

**Trigger:** 
- Automatic: Push to `main` branch
- Manual: Via GitHub Actions UI (requires confirmation)

**Purpose:** Deploy to production environment

**Steps:**
1. **(Manual only)** Validate confirmation input
2. Validate bundle for production
3. Create deployment record
4. Deploy to production environment
5. Generate deployment summary
6. Report deployment status

**Environment:** `production` (prod target)

**Branch:** `main` → `production`

**Safety Features:**
- Manual deployments require typing "DEPLOY" to confirm
- Mandatory deployment reason for manual runs
- Uses GitHub environment protection rules
- Creates audit trail with timestamp, user, and reason

---

## Workflow Execution Flow

```
┌─────────────────────────────────────────────────────┐
│                  Developer Workflow                  │
└─────────────────────────────────────────────────────┘

1. Create feature branch
   └── feature/my-feature

2. Make changes, commit, push
   └── Creates Pull Request to develop

3. ✓ CI Workflow runs automatically
   ├── Run unit tests
   └── Validate bundle (dev, stg, prod)

4. PR approved & merged to develop

5. ✓ Staging Deployment runs automatically
   └── Deploy to staging environment

6. Test in staging environment

7. Create PR from develop to main

8. ✓ CI Workflow runs again

9. PR approved & merged to main

10. ✓ Production Deployment runs automatically
    └── Deploy to production environment

11. ✅ Feature live in production!
```

## Manual Deployment

### Staging
```
Actions → Deploy to Staging → Run workflow
├── Branch: develop
└── Reason: (optional)
```

### Production
```
Actions → Deploy to Production → Run workflow
├── Branch: main
├── Reason: (REQUIRED)
└── Confirmation: Type "DEPLOY" (REQUIRED)
```

## Environment Configuration

### Staging
- **Target:** `stg`
- **Catalog:** Configured in `databricks.yml`
- **Auto-deploy:** Yes (on push to develop)
- **Approval:** Not required

### Production
- **Target:** `prod`
- **Catalog:** Configured in `databricks.yml`
- **Auto-deploy:** Yes (on push to main)
- **Approval:** Optional (via GitHub environments)

## Required Secrets

All workflows require these GitHub secrets:

| Secret | Description | Example |
|--------|-------------|---------|
| `DATABRICKS_HOST` | Databricks workspace URL | `https://dbc-xxx.cloud.databricks.com` |
| `DATABRICKS_TOKEN` | Databricks access token | `dapi123...` |

## Adding Deployment Approvals

To require manual approval for production deployments:

1. Go to **Settings** → **Environments** → **production**
2. Enable **Required reviewers**
3. Add reviewers who must approve
4. Optionally set wait timer

Now all production deployments will pause for approval.

## Monitoring

- **View runs:** Actions tab
- **Check status:** Each workflow shows status badges
- **View logs:** Click on any workflow run
- **Download artifacts:** Available for 30 days

## Troubleshooting

### Staging Deployment Failed
1. Check validation errors in logs
2. Test locally: `databricks bundle validate --strict --target stg`
3. Fix issues and push again

### Production Deployment Failed
1. Review deployment logs
2. Check if staging deployment succeeded
3. Verify production permissions
4. Check for environment conflicts

### Manual Deployment Rejected
- For production: Ensure you typed "DEPLOY" exactly (case-sensitive)
- Check you provided a deployment reason
- Verify you have permissions to trigger workflows

## Best Practices

1. ✅ Always test in staging before production
2. ✅ Keep pull requests small and focused
3. ✅ Write tests for new features
4. ✅ Document reasons for manual deployments
5. ✅ Monitor deployment status
6. ✅ Use staging for experimental changes
7. ✅ Review bundle summary before production deploy
8. ✅ Set up deployment approvals for production

## Files

- `ci.yml` - Pull request validation
- `deploy-staging.yml` - Staging deployment
- `deploy-production.yml` - Production deployment
- `cd.yml` - (Deprecated - use split workflows above)

## Documentation

- [WORKFLOW_GUIDE.md](../../WORKFLOW_GUIDE.md) - Detailed workflow documentation
- [CICD_SETUP.md](../../CICD_SETUP.md) - Initial setup guide
