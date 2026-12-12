#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${DEPLOY_ENV_FILE:-$ROOT_DIR/deploy.env}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "Missing $ENV_FILE. Run:"
  echo "  cp deploy.env.example deploy.env"
  echo "Then fill in your GCP / Firebase project IDs."
  exit 1
fi

# shellcheck disable=SC1090
source "$ENV_FILE"

: "${GCP_PROJECT_ID:?Set GCP_PROJECT_ID in deploy.env}"
: "${GCP_REGION:?Set GCP_REGION in deploy.env}"
: "${FIREBASE_PROJECT_ID:?Set FIREBASE_PROJECT_ID in deploy.env}"
: "${CLOUD_RUN_SERVICE:=clipnote-api}"
: "${EMBEDDING_MODEL:=gemini-embedding-001}"
: "${DB_SECRET_NAME:=clipnote-database-url}"
: "${JWT_SECRET_NAME:=clipnote-jwt-secret}"

CORS_ORIGINS="https://${FIREBASE_PROJECT_ID}.web.app,https://${FIREBASE_PROJECT_ID}.firebaseapp.com"

upsert_secret() {
  local name="$1"
  local value="$2"
  if gcloud secrets describe "$name" --project="$GCP_PROJECT_ID" >/dev/null 2>&1; then
    printf '%s' "$value" | gcloud secrets versions add "$name" --project="$GCP_PROJECT_ID" --data-file=- >/dev/null
  else
    printf '%s' "$value" | gcloud secrets create "$name" --project="$GCP_PROJECT_ID" --replication-policy="automatic" --data-file=- >/dev/null
  fi
  echo "Saved secret '$name' in GCP Secret Manager."
}

cmd_init_gcp() {
  gcloud config set project "$GCP_PROJECT_ID"
  gcloud services enable \
    run.googleapis.com \
    aiplatform.googleapis.com \
    cloudbuild.googleapis.com \
    secretmanager.googleapis.com

  local project_number sa
  project_number="$(gcloud projects describe "$GCP_PROJECT_ID" --format='value(projectNumber)')"
  sa="serviceAccount:${project_number}-compute@developer.gserviceaccount.com"

  gcloud projects add-iam-policy-binding "$GCP_PROJECT_ID" \
    --member="$sa" --role="roles/aiplatform.user" >/dev/null
  gcloud projects add-iam-policy-binding "$GCP_PROJECT_ID" \
    --member="$sa" --role="roles/secretmanager.secretAccessor" >/dev/null

  echo "GCP APIs enabled and IAM roles granted to $sa."
}

cmd_set_secrets() {
  local db_url jwt_secret
  read -rsp "Paste Neon pooled DATABASE_URL (input hidden): " db_url
  echo
  if [[ -z "$db_url" ]]; then
    echo "DATABASE_URL cannot be empty." >&2
    exit 1
  fi
  # Ensure SQLAlchemy psycopg3 driver prefix
  db_url="${db_url/#postgres:\/\//postgresql+psycopg://}"
  db_url="${db_url/#postgresql:\/\//postgresql+psycopg://}"

  read -rsp "JWT_SECRET_KEY (press Enter to auto-generate 32-byte hex): " jwt_secret
  echo
  if [[ -z "$jwt_secret" ]]; then
    jwt_secret="$(openssl rand -hex 32)"
    echo "Generated a random 32-byte JWT_SECRET_KEY."
  fi

  upsert_secret "$DB_SECRET_NAME" "$db_url"
  upsert_secret "$JWT_SECRET_NAME" "$jwt_secret"
}

cmd_deploy_backend() {
  gcloud run deploy "$CLOUD_RUN_SERVICE" \
    --project="$GCP_PROJECT_ID" \
    --source "$ROOT_DIR/backend" \
    --region "$GCP_REGION" \
    --allow-unauthenticated \
    --set-secrets="DATABASE_URL=${DB_SECRET_NAME}:latest,JWT_SECRET_KEY=${JWT_SECRET_NAME}:latest" \
    --set-env-vars="^;^CORS_ORIGINS=${CORS_ORIGINS};VERTEX_PROJECT_ID=${GCP_PROJECT_ID};VERTEX_LOCATION=${GCP_REGION};EMBEDDING_MODEL=${EMBEDDING_MODEL}"

  local url
  url="$(gcloud run services describe "$CLOUD_RUN_SERVICE" --project="$GCP_PROJECT_ID" --region="$GCP_REGION" --format='value(status.url)')"
  echo "Backend URL: $url"
  curl -fsS "${url}/health" && echo
}

cmd_seed() {
  local db_url
  db_url="$(gcloud secrets versions access latest --secret="$DB_SECRET_NAME" --project="$GCP_PROJECT_ID")"
  (
    cd "$ROOT_DIR/backend"
    DATABASE_URL="$db_url" \
    VERTEX_PROJECT_ID="$GCP_PROJECT_ID" \
    VERTEX_LOCATION="$GCP_REGION" \
    EMBEDDING_MODEL="$EMBEDDING_MODEL" \
    uv run python seed.py "$@"
  )
}

cmd_deploy_frontend() {
  local backend_url
  backend_url="$(gcloud run services describe "$CLOUD_RUN_SERVICE" --project="$GCP_PROJECT_ID" --region="$GCP_REGION" --format='value(status.url)')"
  echo "Building frontend against $backend_url ..."
  (
    cd "$ROOT_DIR/client"
    npm ci
    VITE_API_BASE_URL="$backend_url" npm run build
  )
  (
    cd "$ROOT_DIR"
    npx firebase-tools deploy --only hosting --project "$FIREBASE_PROJECT_ID"
  )
}

cmd_pull_env() {
  local db_url jwt_secret
  db_url="$(gcloud secrets versions access latest --secret="$DB_SECRET_NAME" --project="$GCP_PROJECT_ID")"
  jwt_secret="$(gcloud secrets versions access latest --secret="$JWT_SECRET_NAME" --project="$GCP_PROJECT_ID")"

  cat > "$ROOT_DIR/backend/.env" <<EOF
DATABASE_URL=${db_url}
JWT_SECRET_KEY=${jwt_secret}
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
VERTEX_PROJECT_ID=${GCP_PROJECT_ID}
VERTEX_LOCATION=${GCP_REGION}
EMBEDDING_MODEL=${EMBEDDING_MODEL}
EOF
  chmod 600 "$ROOT_DIR/backend/.env"
  echo "Wrote gitignored backend/.env (mode 600) from GCP Secret Manager."
}

usage() {
  cat <<EOF
Usage: ./deploy.sh <command>

Commands:
  init-gcp         Enable GCP APIs (Run, Vertex AI, Build, Secret Manager) & grant IAM roles
  set-secrets      Prompt for Neon DATABASE_URL & JWT_SECRET_KEY and store in GCP Secret Manager
  deploy-backend   Build & deploy backend/ to Cloud Run using Secret Manager secrets
  seed [args]      Seed Neon DB with Vertex AI embeddings (pass --reembed to refresh vectors only)
  deploy-frontend  Build client/ against live Cloud Run URL and deploy to Firebase Hosting
  pull-env         Pull secrets from GCP Secret Manager into local gitignored backend/.env (for laptop portability)
  all              Run init-gcp -> deploy-backend -> seed -> deploy-frontend
EOF
}

case "${1:-}" in
  init-gcp)        cmd_init_gcp ;;
  set-secrets)     cmd_set_secrets ;;
  deploy-backend)  cmd_deploy_backend ;;
  seed)            shift; cmd_seed "$@" ;;
  deploy-frontend) cmd_deploy_frontend ;;
  pull-env)        cmd_pull_env ;;
  all)
    cmd_init_gcp
    cmd_deploy_backend
    cmd_seed
    cmd_deploy_frontend
    ;;
  *) usage; exit 1 ;;
esac
