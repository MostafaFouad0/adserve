from redis.exceptions import LockError

from app.models.pydantic.campaign import CampaignModel
from app.infra.redis.redis import get_redis
from datetime import datetime
from app.settings import settings
async def is_within_budget(campaign: CampaignModel, campaign_id:str)->None:
    redis = get_redis()
    lock_name="budget_check_lock"
    try:
        async with redis.lock(lock_name, timeout=2, blocking_timeout=1):
            total_spend = float(await redis.get(f"spend:{campaign_id}:total") or 0)
            if total_spend+settings.cost_per_impression >= campaign.budget:
                return False

            today = datetime.now().isoformat()
            if campaign.daily_budget:
                daily_spend = float(await redis.get(f"spend:{campaign_id}:{today}") or 0)
                if daily_spend+settings.cost_per_impression >= campaign.daily_budget:
                    return False
    except LockError:
        print(f"coundn't acquire {lock_name}")
        raise Exception(f"coundn't acquire {lock_name}")

    return True


async def update_campaign_budget(campaign:CampaignModel, campaign_id:str)->None:
    redis = get_redis()
    today = datetime.now().isoformat()
    await redis.incrbyfloat(f"spend:{campaign_id}:total", settings.cost_per_impression)
    if campaign.daily_budget:
        await redis.incrbyfloat(f"spend:{campaign_id}:{today}", settings.cost_per_impression)
