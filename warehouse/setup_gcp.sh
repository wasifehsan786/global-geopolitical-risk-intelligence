#!/usr/bin/env bash
# One-time Google Cloud set-up for the BigQuery warehouse. Run it in Cloud Shell
# (https://shell.cloud.google.com), signed in to your own Google account.
#
#   bash setup_gcp.sh <new-project-id> <github-owner/repo>
#
# Creates a project (BigQuery sandbox: no billing account needed), a service
# account that may only run BigQuery jobs and edit data, and a Workload Identity
# pool that trusts GitHub Actions runs from this one repository. No key file is
# created: GitHub exchanges its own short-lived token for Google credentials.
# Safe to run again: steps that already exist are skipped.
set -euo pipefail

# A new project's IAM permissions can take a minute or two to apply; retry.
retry() { for i in 1 2 3 4 5 6 7 8; do "$@" && return 0; echo "  waiting for permissions ($i)..."; sleep 20; done; return 1; }

PROJECT_ID="${1:?project id, e.g. geo-risk-warehouse-1234}"
REPO="${2:?github owner/repo}"
SA_NAME="geo-warehouse"
POOL="github"
PROVIDER="github-repo"
SA="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

gcloud projects describe "$PROJECT_ID" >/dev/null 2>&1 \
  || gcloud projects create "$PROJECT_ID" --name="Geopolitical risk warehouse"
gcloud config set project "$PROJECT_ID"
gcloud services enable bigquery.googleapis.com iam.googleapis.com \
    iamcredentials.googleapis.com sts.googleapis.com

gcloud iam service-accounts describe "$SA" >/dev/null 2>&1 \
  || retry gcloud iam service-accounts create "$SA_NAME" --display-name="Warehouse runs from GitHub Actions"
for role in roles/bigquery.jobUser roles/bigquery.dataEditor; do
  retry gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:${SA}" \
      --role="$role" --condition=None >/dev/null
done

gcloud iam workload-identity-pools describe "$POOL" --location=global >/dev/null 2>&1 \
  || retry gcloud iam workload-identity-pools create "$POOL" --location=global --display-name="GitHub Actions"
gcloud iam workload-identity-pools providers describe "$PROVIDER" --location=global \
    --workload-identity-pool="$POOL" >/dev/null 2>&1 \
  || retry gcloud iam workload-identity-pools providers create-oidc "$PROVIDER" --location=global \
    --workload-identity-pool="$POOL" --display-name="This repository only" \
    --issuer-uri="https://token.actions.githubusercontent.com" \
    --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository" \
    --attribute-condition="assertion.repository == '${REPO}'"

PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
retry gcloud iam service-accounts add-iam-policy-binding "$SA" --role=roles/iam.workloadIdentityUser \
    --member="principalSet://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL}/attribute.repository/${REPO}" >/dev/null

cat <<EOF

Done. Add these three repository variables on GitHub
(Settings > Secrets and variables > Actions > Variables). None of them is a secret.

  GCP_PROJECT          ${PROJECT_ID}
  GCP_WIF_PROVIDER     projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL}/providers/${PROVIDER}
  GCP_SERVICE_ACCOUNT  ${SA}
EOF
