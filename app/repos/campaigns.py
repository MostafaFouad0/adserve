import uuid
from sqlalchemy import select
from app.infra.db.db import AsyncSessionFactory
from app.models.db.campaign import Campaign
from app.models.pydantic.campaign import CampaignCreate, CampaignStatus


class CampaignRepo:
    async def create(self, data: CampaignCreate) -> Campaign:
        campaign = Campaign(
            advertiser_id=data.advertiser_id,
            name=data.name,
            budget=data.budget,
            daily_budget=data.daily_budget,
            targets=data.targeting.model_dump(),
            creatives=[c.model_dump() for c in data.creatives],
            start_date=data.start_date,
            end_date=data.end_date,
        )
        async with AsyncSessionFactory() as session:
            session.add(campaign)
            await session.commit()
            await session.refresh(campaign)
            return campaign

    async def get_by_id(self, campaign_id: str) -> Campaign | None:
        async with AsyncSessionFactory() as session:
            result = await session.execute(
                select(Campaign).where(Campaign.id == campaign_id)
            )
            return result.scalar_one_or_none()

    async def get_by_advertiser(self, advertiser_id: str) -> list[Campaign]:
        async with AsyncSessionFactory() as session:
            result = await session.execute(
                select(Campaign).where(Campaign.advertiser_id == advertiser_id)
            )
            return list(result.scalars().all())
        
    async def update_status(self, campaign_id: str, new_status: CampaignStatus) -> Campaign | None:
        async with AsyncSessionFactory() as session:
            result = await session.execute(
                select(Campaign).where(Campaign.id == campaign_id)
            )
            campaign = result.scalar_one_or_none()
            campaign.status = new_status
            await session.commit()
            await session.refresh(campaign)
            return campaign