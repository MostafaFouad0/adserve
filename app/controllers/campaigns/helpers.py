from app.controllers.campaigns.utils import convert_campaign_to_dict, status_change_eligibility
from app.models.db.campaign import Campaign
from app.models.pydantic.campaign import CampaignStatus, CampaignUpdatedResponse
from app.settings import settings
from app.infra.redis.redis import get_redis
import json
from app.repos.campaigns import CampaignRepo
from app.exceptions.api_exceptions import ErrorTypes, create_exception
from fastapi import status


async def change_campaign_status_helper(campaign_id:str, new_status:CampaignStatus):
    campaign_repo = CampaignRepo()
    current_campaign = await campaign_repo.get_by_id(campaign_id)
    if current_campaign is None:
        raise create_exception(ErrorTypes.BAD_REQUEST, "Campaign Not Found", status.HTTP_400_BAD_REQUEST)

    if not status_change_eligibility(current_campaign.status, new_status):
        raise  create_exception(ErrorTypes.BAD_REQUEST, "Status can't be changed", status.HTTP_400_BAD_REQUEST)

    old_status = current_campaign.status
    current_campaign = await campaign_repo.update_status(campaign_id,new_status)
    if new_status == CampaignStatus.ACTIVE:
        await insert_campaign_info_into_redis(current_campaign)
    elif old_status==CampaignStatus.ACTIVE:
        await remove_campaign_info_from_redis(current_campaign)

    response = CampaignUpdatedResponse(
        id=str(current_campaign.id),
        status=current_campaign.status
    )
    return response


async def insert_campaign_info_into_redis(current_campaign:Campaign)->None:
    redis = get_redis()
    targets = current_campaign.targets
    campaign_data = convert_campaign_to_dict(current_campaign)
    async with redis.pipeline() as pipe:
        pipe.set(f"{settings.campagin_redis_key_prefix}:{str(current_campaign.id)}", json.dumps(campaign_data))
        for country in targets["countries"]:
            for device in targets["devices"]:
                for interest in targets["interests"]:
                    redis_key = f"{settings.targets_redis_key_prefix}:{country}:{device}:{interest}"
                    pipe.sadd(redis_key, str(current_campaign.id))
        await pipe.execute()


async def remove_campaign_info_from_redis(current_campaign:Campaign)->None:
    redis = get_redis()
    targets = current_campaign.targets
    async with redis.pipeline() as pipe:
        pipe.delete(f"{settings.campagin_redis_key_prefix}:{str(current_campaign.id)}")
        for country in targets["countries"]:
            for device in targets["devices"]:
                for interest in targets["interests"]:
                    redis_key = f"{settings.targets_redis_key_prefix}:{country}:{device}:{interest}"
                    pipe.srem(redis_key, str(current_campaign.id))
        await pipe.execute()