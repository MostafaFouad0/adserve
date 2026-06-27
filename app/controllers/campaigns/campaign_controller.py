from app.controllers.campaigns.helpers import change_campaign_status_helper
from app.models.pydantic.campaign import CampaignCreate, CampaignCreateResponse, CampaignCreative, CampaignStatus, CampaignTarget,CampaignUpdatedResponse
from app.repos.campaigns import CampaignRepo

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


async def change_status(campaign_id:str, new_status:CampaignStatus)->CampaignUpdatedResponse:
    return await change_campaign_status_helper(campaign_id, new_status)