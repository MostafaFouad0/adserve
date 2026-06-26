from app.models.db.campaign import Campaign


def convert_campaign_to_dict(current_campaign:Campaign)->dict:
    return {
        "id": str(current_campaign.id),
        "advertiser_id": str(current_campaign.advertiser_id),
        "name": current_campaign.name,
        "status": current_campaign.status,
        "budget": current_campaign.budget,
        "daily_budget": current_campaign.daily_budget,
        "targets": current_campaign.targets,
        "creatives": current_campaign.creatives,
        "start_date": current_campaign.start_date.isoformat(),
        "end_date": current_campaign.end_date.isoformat(),
    }