from typing import Optional

from pydantic import BaseModel,field_validator, model_validator
from datetime import datetime
from enum import StrEnum
from app.models.pydantic.common import Devices

class CreativeType(StrEnum):
    IMAGE = "image"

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

class CampaignCreate(CampaignModel):

    @field_validator("budget")
    @classmethod
    def validate_budget(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("budget must be greater than zero")
        return value

    @model_validator(mode="after")
    def validate_dates(self):
        if self.start_date >= self.end_date:
            raise ValueError("start_date must be earlier than end_date")
        return self

class CampaignCreateResponse(CampaignCreate):
    id:str
    status:CampaignStatus

class CampaignUpdateStatus(BaseModel):
    id:str
    status:CampaignStatus

class CampaignUpdatedResponse(BaseModel):
    id:str
    status:CampaignStatus