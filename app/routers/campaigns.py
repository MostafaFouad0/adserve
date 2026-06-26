from fastapi.routing import APIRouter
from fastapi import status
from app.controllers.campaigns import campaign_controller
from app.models.pydantic.campaign import CampaignCreate,CampaignCreateResponse, CampaignUpdatedResponse

router = APIRouter()

@router.post("/",status_code=status.HTTP_201_CREATED,response_model=CampaignCreateResponse)
async def create_campaign(campaign:CampaignCreate)->CampaignCreateResponse:
    return await campaign_controller.create_campaign(campaign=campaign)
    
@router.patch("/activate/{campaign_id}", status_code=status.HTTP_200_OK, response_model=CampaignUpdatedResponse)
async def activate_campaign(campaign_id:str)->CampaignUpdatedResponse:
    return await campaign_controller.change_status_to_active(campaign_id)
