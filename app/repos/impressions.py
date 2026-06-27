from app.infra.db.db import AsyncSessionFactory
from app.models.db.impressions import Impression
from app.models.pydantic.events import AdServeEvent


class ImpressionRepo:
    async def create(self, event: AdServeEvent) -> Impression:
        impression = Impression(
            campaign_id=event.campaign_id,
            publisher_id=event.publisher_id,
            country=event.country,
            device=event.device,
            interests=event.interests,
            cost=event.cost,
            served_at=event.served_at,
        )
        async with AsyncSessionFactory() as session:
            session.add(impression)
            await session.commit()
            await session.refresh(impression)
            return impression
