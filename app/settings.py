from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    
    model_config = SettingsConfigDict(
        env_file=BASE_DIR/".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Postgres
    database_url: str

    # Redis
    redis_url: str
    targets_redis_key_prefix:str = f"targeting"
    campagin_redis_key_prefix:str = f"campaign"

    # Kafka
    kafka_bootstrap_servers: str

    # MinIO / S3
    s3_endpoint_url: str
    s3_access_key: str
    s3_secret_key: str
    s3_bucket_name: str

    # App
    app_env: str = "dev"
    debug: bool = False

    cost_per_impression:float = 0.1

settings = Settings()