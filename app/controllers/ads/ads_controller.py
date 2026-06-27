import json
import random

from app.infra.redis.redis import get_redis
from app.models.pydantic.ads import AdInfo, AdServeRequest, AdServeResponse
from app.models.pydantic.campaign import CampaignCreative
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
    creatives = campaign_data.get("creatives", [])
    if not creatives:
        return AdServeResponse(filled=False)

    creative = CampaignCreative.model_validate(creatives[0])
    ad = AdInfo(
        campaign_id=campaign_id,
        creative=creative,
    )
    return AdServeResponse(filled=True, ad=ad)
