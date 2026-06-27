from app.infra.kafka.broker import broker
from app.infra.kafka.topics import AD_SERVE_TOPIC
from app.models.pydantic.events import AdServeEvent
from app.repos.impressions import ImpressionRepo


@broker.subscriber(AD_SERVE_TOPIC)
async def handle_ad_serve_event(event: AdServeEvent) -> None:
    print(f"[AdServeEvent] {event}")
    repo = ImpressionRepo()
    await repo.create(event)
