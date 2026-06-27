from pydantic import BaseModel
from app.infra.kafka.broker import broker


async def publish(topic: str, message: BaseModel) -> None:
    await broker.publish(message, topic=topic)
