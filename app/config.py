"""All the knobs in one place. Reads from env vars (or a .env file) so I never
have to hardcode a connection string or a broker address anywhere else."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Postgres in docker, but the defaults point at localhost so you can run the
    # API on its own too.
    database_url: str = "postgresql+psycopg2://finance:finance@localhost:5432/finance"

    # Kafka topic names live here so a typo can't silently split producer/consumer.
    kafka_bootstrap_servers: str = "localhost:9092"
    topic_transaction_created: str = "transaction_created"
    topic_budget_warning: str = "budget_warning"
    topic_bill_due_soon: str = "bill_due_soon"

    # 80% felt like the right "you're getting close" nudge without being naggy.
    budget_alert_threshold: float = 0.8

    # Off by default -> producer just logs, so you don't need a broker to try it.
    kafka_enabled: bool = False

    # Same idea for the BigQuery sink: off by default falls back to logging, so the
    # app runs fine with no GCP project or credentials.
    gcp_analytics_enabled: bool = False
    gcp_project: str = "your-gcp-project"
    bigquery_dataset: str = "finance"
    bigquery_table: str = "transactions"


settings = Settings()
