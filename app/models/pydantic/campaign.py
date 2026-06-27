from typing import Optional

from pydantic import BaseModel
from datetime import datetime
from enum import StrEnum
from app.models.pydantic.common import Devices

class CreativeType(StrEnum):
    IMAGE = "image"
    VIDEO = "video"

class CampaignStatus(StrEnum):
    ACTIVE = "active"
    DRAFT = "draft"
    PAUSED = "paused"
    COMPLETED = "completed"

class CampaignCreative(BaseModel):
    url:str
    type:CreativeType

class CampaignTarget(BaseModel):
    countries:list[str]
    interests:list[str]
    devices:list[Devices]

class CampaignModel(BaseModel):
    advertiser_id:str
    name:str
    budget:float
    daily_budget:Optional[float] = None
    targeting:CampaignTarget
    creatives: list[CampaignCreative]
    start_date:datetime
    end_date:datetime

class CampaignCreate(CampaignModel):...

class CampaignCreateResponse(CampaignCreate):
    id:str
    status:CampaignStatus

class CampaignUpdateStatus(BaseModel):
    id:str
    status:CampaignStatus

class CampaignUpdatedResponse(BaseModel):
    id:str
    status:CampaignStatus