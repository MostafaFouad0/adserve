from datetime import datetime
import json
import random
from fastapi import status

from app.controllers.ads.helpers import is_within_budget, update_campaign_budget
from app.exceptions.api_exceptions import ErrorTypes, create_exception
from app.infra.kafka.producer import publish
from app.infra.kafka.topics import AD_SERVE_TOPIC
from app.infra.redis.redis import get_redis
from app.models.pydantic.ads import AdInfo, AdServeRequest, AdServeResponse
from app.models.pydantic.campaign import CampaignCreative, CampaignModel
from app.models.pydantic.events import AdServeEvent
from app.settings import settings


async def serve_ad(request: AdServeRequest) -> AdServeResponse:
    redis = get_redis()
    ctx = request.user_context

    targeting_keys = [
        f"{settings.targets_redis_key_prefix}:{ctx.country}:{ctx.device}:{interest}"
        for interest in ctx.interests
    ]

    campaign_ids = await redis.sunion(*targeting_keys)
    if not campaign_ids:
        return AdServeResponse(filled=False)

    campaign_id = random.choice(list(campaign_ids))

    campaign_raw = await redis.get(f"{settings.campagin_redis_key_prefix}:{campaign_id}")
    if not campaign_raw:
        return AdServeResponse(filled=False)

    campaign_data = json.loads(campaign_raw)
    campaign = CampaignModel.model_validate({**campaign_data})

    if not campaign.creatives:
        return AdServeResponse(filled=False)

    creative = campaign.creatives[0]
    is_budgete_ok = await is_within_budget(campaign, campaign_id)
    if is_budgete_ok:
        await update_campaign_budget(campaign,campaign_id)
    else:
        raise create_exception(ErrorTypes.BAD_REQUEST, message="Coudn't serve ads", status_code=status.HTTP_400_BAD_REQUEST)

    event = AdServeEvent(
        publisher_id=request.publisher_id,
        campaign_id=campaign_id,
        country=ctx.country,
        device=ctx.device,
        interests=ctx.interests,
        cost=settings.cost_per_impression,
        served_at=datetime.now()
    )
    await publish(AD_SERVE_TOPIC, event)

    ad = AdInfo(
        campaign_id=campaign_id,
        creative=creative,
    )
    return AdServeResponse(filled=True, ad=ad)
