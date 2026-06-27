from app.models.db.campaign import Campaign
from app.models.pydantic.campaign import CampaignStatus


def convert_campaign_to_dict(current_campaign:Campaign)->dict:
    return {
        "id": str(current_campaign.id),
        "advertiser_id": str(current_campaign.advertiser_id),
        "name": current_campaign.name,
        "status": current_campaign.status,
        "budget": current_campaign.budget,
        "daily_budget": current_campaign.daily_budget,
        "targeting": current_campaign.targets,
        "creatives": current_campaign.creatives,
        "start_date": current_campaign.start_date.isoformat(),
        "end_date": current_campaign.end_date.isoformat(),
    }


def status_change_eligibility(current_status, new_status)->bool:
    return not (current_status==new_status or current_status == CampaignStatus.COMPLETED.value)