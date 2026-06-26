from app.controllers.campaigns.utils import convert_campaign_to_dict
from app.exceptions.api_exceptions import ErrorTypes, create_exception
from app.models.pydantic.campaign import CampaignCreate, CampaignCreateResponse, CampaignCreative, CampaignStatus, CampaignTarget,CampaignUpdatedResponse
from app.repos.campaigns import CampaignRepo
from fastapi import status
from app.settings import settings
from app.infra.redis.redis import get_redis

import json

async def create_campaign(campaign:CampaignCreate)->CampaignCreateResponse:
    campaign_repo = CampaignRepo()
    data = await campaign_repo.create(data=campaign)
    response = CampaignCreateResponse(
        id=str(data.id),
        advertiser_id=str(data.advertiser_id),
        name=data.name,
        budget=data.budget,
        daily_budget=data.daily_budget,
        targeting=CampaignTarget.model_validate(data.targets),
        creatives=[
            CampaignCreative.model_validate(c)
            for c in data.creatives
        ],
        start_date=data.start_date,
        end_date=data.end_date,
        status=data.status
    )
    return response


async def change_status_to_active(campaign_id:str)->CampaignUpdatedResponse:
    campaign_repo = CampaignRepo()
    current_campaign = await campaign_repo.get_by_id(campaign_id)
    if current_campaign is None:
        raise create_exception(ErrorTypes.BAD_REQUEST, "Campaign Not Found", status.HTTP_400_BAD_REQUEST)

    if current_campaign.status==CampaignStatus.ACTIVE.value or current_campaign.status==CampaignStatus.COMPLETED.value:
        raise  create_exception(ErrorTypes.BAD_REQUEST, "Campaign can't be activated", status.HTTP_400_BAD_REQUEST)

    current_campaign = await campaign_repo.update_status(campaign_id,CampaignStatus.ACTIVE)
    redis = get_redis()
    targets = current_campaign.targets

    campaign_data = convert_campaign_to_dict(current_campaign)
    async with redis.pipeline() as pipe:
        pipe.set(f"{settings.campagin_redis_key_prefix}:{current_campaign.id}", json.dumps(campaign_data))
        for country in targets["countries"]:
            for device in targets["devices"]:
                for interest in targets["interests"]:
                    redis_key = f"{settings.targets_redis_key_prefix}:{country}:{device}:{interest}"
                    pipe.sadd(redis_key, campaign_id)
        await pipe.execute()

    response = CampaignUpdatedResponse(
        id=str(current_campaign.id),
        status=current_campaign.status
    )
    return response