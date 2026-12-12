# Cloud Deployment Guide

Architecture: **Firebase Hosting** (`client/dist`) → **GCP Cloud Run** (`backend/`) → **Vertex AI** (`gemini-embedding-001`) + **Neon Postgres** (`pgvector`), with secrets in **GCP Secret Manager**.

---

## 1. Create Cloud Projects (Browser)

1. Create a GCP project at [console.cloud.google.com](https://console.cloud.google.com) and attach a **Billing** account.
2. Go to [console.firebase.google.com](https://console.firebase.google.com) → **Add project** → select that **same** GCP project (so `GCP_PROJECT_ID` and `FIREBASE_PROJECT_ID` match).

## 2. Configure Non-Secret Project IDs

```bash
cp deploy.env.example deploy.env
```

Edit `deploy.env` (gitignored) and set `GCP_PROJECT_ID`, `GCP_REGION`, and `FIREBASE_PROJECT_ID`.  

## 3. Authenticate CLIs & Enable GCP APIs

```bash
gcloud auth login
gcloud auth application-default login
npx firebase-tools login
./deploy.sh init-gcp
```

## 4. Store Secrets in GCP Secret Manager

1. In [console.neon.tech](https://console.neon.tech), open your project and copy the **pooled** PostgreSQL connection string (`main` branch).
2. Run:
   ```bash
   ./deploy.sh set-secrets
   ```
   - **Prompt 1 (`DATABASE_URL`)**: Paste the Neon pooled connection string (input is hidden; `postgresql://` is auto-rewritten to `postgresql+psycopg://`).
   - **Prompt 2 (`JWT_SECRET_KEY`)**: Press **Enter** to auto-generate a 32-byte hex key.

## 5. Deploy Backend, Seed Neon, Deploy Frontend

```bash
./deploy.sh deploy-backend   # Builds backend/ on Cloud Run & mounts Secret Manager secrets
./deploy.sh seed             # Creates tables/pgvector indexes, seeds data + Vertex AI embeddings (pass --reembed to refresh vectors only)
./deploy.sh deploy-frontend  # Builds client/ against live Cloud Run URL & deploys to Firebase Hosting
```

*(Or run `./deploy.sh all` after Step 4.)*

## 6. Portability to Another Machine (Laptop)

```bash
git clone <repo-url> && cd vid-catalogue
cp deploy.env.example deploy.env   # fill in GCP_PROJECT_ID
gcloud auth login
gcloud auth application-default login
./deploy.sh pull-env               # pulls secrets from GCP Secret Manager into gitignored backend/.env (chmod 600)
cd backend && uv run --env-file .env uvicorn main:app --reload
```

*(To test locally against a separate Neon `dev` branch, replace `DATABASE_URL` in your local gitignored `backend/.env` with the `dev` branch's pooled string.)*
