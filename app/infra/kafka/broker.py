from faststream.kafka import KafkaBroker
from app.settings import settings

broker = KafkaBroker(settings.kafka_bootstrap_servers)
