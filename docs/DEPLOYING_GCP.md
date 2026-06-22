# Deploying to GCP

A reference mapping of this stack onto Google Cloud. Local `docker compose`
mirrors it 1:1, so nothing here changes the application code — only where each
component runs.

| Component            | Local (compose)        | GCP                                   |
|----------------------|------------------------|---------------------------------------|
| FastAPI API          | `api` container        | **Cloud Run** (or GKE Deployment)     |
| PostgreSQL           | `postgres` container   | **Cloud SQL for PostgreSQL**          |
| Kafka                | `kafka` container      | **GKE** (Strimzi) or **Managed Kafka**|
| Budget consumer      | `budget-consumer`      | **GKE Deployment** (`k8s/`)           |
| Airflow DAGs         | `airflow` container    | **Cloud Composer**                    |
| Analytics warehouse  | `NullAnalyticsSink`    | **BigQuery** (streaming inserts)      |
| Container images     | local build            | **Artifact Registry**                 |

## BigQuery analytics sink

Every transaction is mirrored to BigQuery so spend can be analysed at warehouse
scale. The sink is off by default and swaps in with environment variables only —
see [`app/gcp/analytics.py`](../app/gcp/analytics.py):

```bash
GCP_ANALYTICS_ENABLED=true
GCP_PROJECT=my-project
BIGQUERY_DATASET=finance
BIGQUERY_TABLE=transactions
```

Create the destination table once:

```sql
CREATE TABLE finance.transactions (
  transaction_id INT64,
  user_id        INT64,
  category_id    INT64,
  amount         FLOAT64,
  currency       STRING,
  occurred_at    TIMESTAMP
);
```

Authentication uses Application Default Credentials (`gcloud auth
application-default login` locally, or a Workload Identity service account on
Cloud Run / GKE). No keys live in the repo.

## Image build & deploy sketch

```bash
# Build and push the API image to Artifact Registry
gcloud builds submit --tag $REGION-docker.pkg.dev/$PROJECT/finance/api:latest

# Run the API on Cloud Run, pointed at Cloud SQL
gcloud run deploy finance-api \
  --image $REGION-docker.pkg.dev/$PROJECT/finance/api:latest \
  --add-cloudsql-instances $PROJECT:$REGION:finance \
  --set-env-vars DATABASE_URL=postgresql+psycopg2://...,KAFKA_ENABLED=true
```

Schema changes are applied with Alembic (`alembic upgrade head`) as a release
step against Cloud SQL, not by the app at startup.
